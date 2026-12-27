"""Mã hóa BGE-M3, lưu theo nội dung tài liệu vào Chroma cosine."""

import argparse
import hashlib
import os
from pathlib import Path
from threading import Lock

import numpy as np

from .base import DATA, ROOT, chunks

BGE_REV = "5617a9f61b028005a4858fdac845db406aefb181"
LITE_REV = "4de13258303883538bd53b696b452bf8099f0858"
CACHE = ROOT / "work"
os.environ.setdefault("ANONYMIZED_TELEMETRY", "False")


def inputs(doc):
    return f"{doc['text']} · {doc['models']}"


class Encoder:
    def __init__(self, mode):
        self.mode = mode
        if mode == "lite":
            import onnxruntime as ort
            from tokenizers import Tokenizer

            folder = CACHE / "lite"
            self.tok = Tokenizer.from_file(str(folder / "tokenizer.json"))
            self.tok.enable_truncation(max_length=768)
            self.tok.enable_padding(pad_id=1, pad_token="<pad>")
            cfg = ort.SessionOptions()
            cfg.intra_op_num_threads = 4
            cfg.enable_cpu_mem_arena = False
            self.model = ort.InferenceSession(
                str(folder / "sentence_transformers_quantized.onnx"),
                cfg,
                providers=["CPUExecutionProvider"],
            )
        elif mode == "bge":
            import torch
            from sentence_transformers import SentenceTransformer

            torch.set_num_threads(4)
            folder = Path(os.getenv("BGE_PATH", CACHE / "bge"))
            self.model = (
                SentenceTransformer(str(folder))
                if (folder / "modules.json").exists()
                else SentenceTransformer("BAAI/bge-m3", revision=BGE_REV)
            )
            self.model.max_seq_length = 768
            if torch.cuda.is_available():
                self.model.half()
        else:
            raise ValueError(mode)

    def encode(self, texts):
        if self.mode == "bge":
            v = self.model.encode(
                texts, batch_size=4, normalize_embeddings=True, show_progress_bar=False
            )
        else:
            v = []
            for start in range(0, len(texts), 3):
                seq = self.tok.encode_batch(texts[start : start + 3])
                feed = {
                    "input_ids": np.array([t.ids for t in seq], np.int64),
                    "attention_mask": np.array(
                        [t.attention_mask for t in seq], np.int64
                    ),
                }
                v.extend(self.model.run(["sentence_embedding"], feed)[0])
        v = np.asarray(v, dtype=np.float32)
        if not np.isfinite(v).all() or (np.linalg.norm(v, axis=1) < 1e-6).any():
            raise ValueError("Vector không hợp lệ")
        return v / np.linalg.norm(v, axis=1, keepdims=True)


class OnDemandLite:
    """Nhả ONNX sau từng lần tìm triệu chứng trên máy phải giữ cả Qwen."""

    def __init__(self):
        self.lock = Lock()

    def encode(self, texts):
        with self.lock:
            return Encoder("lite").encode(texts)


class Index:
    def __init__(self, mode="bge", folder=None):
        import chromadb

        self.docs = chunks()
        self.encoder = Encoder(mode)
        signature = hashlib.sha256(
            (DATA / "chunks.jsonl").read_bytes()
            + str(os.getenv("BGE_PATH", "")).encode()
        ).hexdigest()[:16]
        self.client = chromadb.PersistentClient(path=str(folder or CACHE / "chroma"))
        self.collection = self.client.get_or_create_collection(
            name=f"manual-{mode}-{signature}",
            embedding_function=None,
            configuration={"hnsw": {"space": "cosine", "ef_search": 256}},
        )
        if self.collection.count() != len(self.docs):
            for i in range(0, len(self.docs), 36):
                batch = self.docs[i : i + 36]
                vectors = self.encoder.encode([inputs(d) for d in batch])
                self.collection.upsert(
                    ids=[d["id"] for d in batch],
                    embeddings=vectors,
                    documents=[d["text"] for d in batch],
                    metadatas=[
                        {k: d[k] for k in ("book", "brand", "device", "page", "kind")}
                        for d in batch
                    ],
                )
                print(f"Chỉ mục {i + len(batch)}/{len(self.docs)}", flush=True)
        self.vectors = {}

    def prepare(self, texts):
        todo = list(dict.fromkeys(x for x in texts if x not in self.vectors))
        if todo:
            self.vectors.update(zip(todo, self.encoder.encode(todo), strict=True))

    def on_demand_lite(self):
        self.release()
        self.encoder = OnDemandLite()

    def release(self):
        """Giữ vector câu hỏi đã tính trước, trả RAM ngay trước khi nạp Qwen."""
        import gc

        self.encoder = None
        gc.collect()

    def search(self, text, books=None, k=40):
        if books == []:
            return []
        query = self.vectors.get(text)
        if query is None:
            if self.encoder is None:
                raise ValueError("Câu hỏi chưa được mã hóa trước")
            query = self.encoder.encode([text])[0]
        where = {"book": {"$in": list(books)}} if books else None
        out = self.collection.query(
            query_embeddings=[query.tolist()],
            n_results=min(k, len(self.docs)),
            where=where,
            include=["distances"],
        )
        return list(zip(out["ids"][0], [1 - d for d in out["distances"][0]]))


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--mode", choices=["lite", "bge"], default="bge")
    db = Index(p.parse_args().mode)
    print(db.search("Máy giặt Samsung không có nước cấp vào", ["samsung"], 3))
