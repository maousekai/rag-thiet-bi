"""Thí nghiệm tùy chọn, chỉ trước khi khóa test và khi dev thực sự cần."""

import argparse
import gc
import json
import random
import re
from pathlib import Path

from .base import ROOT, chunks, plain, read, write_csv
from .index import BGE_REV, inputs
from .llm import LLM, decode


def eligible(metrics):
    dev = metrics.get("results", {}).get("D", {})
    hit = dev.get("symptom_hit3")
    return (
        metrics.get("split") == "dev" and isinstance(hit, (int, float)) and hit < 0.90
    )


def group_split(rows):
    groups = sorted({r["code"] for r in rows})
    random.Random(715).shuffle(groups)
    train = set(groups[: int(0.8 * len(groups))])
    return [r for r in rows if r["code"] in train], [
        r for r in rows if r["code"] not in train
    ]


def norm(text):
    return " ".join(re.findall(r"[a-z0-9]+", plain(text)))


def pairs(llm, docs):
    taken = {norm(x["question"]) for x in read("questions")}
    rows = []
    for d in docs:
        if d["kind"] != "code" or d["book"] != next(
            x["book"]
            for x in read("error_codes")
            if x["brand"] == d["brand"] and x["code"] == d["code"]
        ):
            continue
        prompt = (
            'Viết 8 câu hỏi ngắn bằng tiếng Việt như người dùng gặp tình huống này. Ghi hãng, có thể bỏ mã, không nêu biện pháp sửa. Chỉ JSON {"questions":[...]}. Nguồn: '
            + d["text"]
        )
        made = 0
        for _ in range(3):
            generated = decode(llm.generate(prompt, limit=520)).get("questions", [])
            if not isinstance(generated, list):
                continue
            for q in generated:
                if not isinstance(q, str) or len(norm(q)) < 12 or norm(q) in taken:
                    continue
                rows.append(
                    {
                        "code": d["code"],
                        "id": d["id"],
                        "anchor": q,
                        "positive": inputs(d),
                    }
                )
                taken.add(norm(q))
                made += 1
                if made == 10:
                    break
            if made >= 5:
                break
        if made < 5:
            raise ValueError(f"Thiếu câu không trùng cho {d['id']}")
    if len(rows) < 300:
        raise ValueError("Thiếu 300 cặp phân biệt")
    return rows


def run(metrics, out):
    if not eligible(metrics):
        return {
            "status": "NOT_RUN",
            "reason": "Hit@3 triệu chứng dev không dưới 0,90 hoặc chưa có phép đo hợp lệ.",
        }
    if (ROOT / "evaluation.lock").exists():
        raise RuntimeError("Đã khóa, không điều chỉnh mô hình")
    import torch

    if not torch.cuda.is_available():
        return {"status": "NOT_RUN", "reason": "Không có GPU"}
    from datasets import Dataset
    from sentence_transformers import (
        SentenceTransformer,
        SentenceTransformerTrainer,
        SentenceTransformerTrainingArguments,
    )
    from sentence_transformers.evaluation import InformationRetrievalEvaluator
    from sentence_transformers.losses import MultipleNegativesRankingLoss
    from sentence_transformers.training_args import BatchSamplers

    docs = chunks()
    gen = LLM()
    rows = pairs(gen, docs)
    del gen
    gc.collect()
    torch.cuda.empty_cache()
    train, valid = group_split(rows)
    out.mkdir(parents=True, exist_ok=True)
    write_csv(out / "train.csv", train)
    write_csv(out / "validation.csv", valid)
    queries = {str(i): x["anchor"] for i, x in enumerate(valid)}
    relevant = {str(i): {x["id"]} for i, x in enumerate(valid)}
    corpus = {d["id"]: inputs(d) for d in docs}
    evaluate = InformationRetrievalEvaluator(
        queries, corpus, relevant, ndcg_at_k=[10], batch_size=8, write_csv=False
    )
    model = SentenceTransformer("BAAI/bge-m3", revision=BGE_REV).float()
    model.max_seq_length = 256
    before = evaluate(model)
    args = SentenceTransformerTrainingArguments(
        output_dir=str(out / "training"),
        num_train_epochs=2,
        learning_rate=2e-5,
        per_device_train_batch_size=8,
        fp16=True,
        batch_sampler=BatchSamplers.NO_DUPLICATES,
        save_strategy="no",
        report_to=[],
        gradient_checkpointing=True,
        seed=715,
    )
    trainset = Dataset.from_list(
        [{k: r[k] for k in ("anchor", "positive")} for r in train]
    )
    SentenceTransformerTrainer(
        model=model,
        args=args,
        train_dataset=trainset,
        loss=MultipleNegativesRankingLoss(model),
    ).train()
    after = evaluate(model)
    k = evaluate.primary_metric
    better = after[k] > before[k]
    if better:
        model.save_pretrained(str(out / "selected"))
    return {
        "status": "DONE",
        "metric": k,
        "before": before[k],
        "after": after[k],
        "selected": "selected" if better else "BAAI/bge-m3",
        "train": len(train),
        "validation": len(valid),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("metrics", type=Path)
    p.add_argument("--out", type=Path, default=ROOT / "work/finetune")
    args = p.parse_args()
    status = run(json.loads(args.metrics.read_text("utf8")), args.out)
    print(json.dumps(status, ensure_ascii=False))
