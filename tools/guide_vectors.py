"""Tạo chỉ mục theo nghĩa cho phần hướng dẫn mới, độc lập với bảng điểm đã khóa."""

import argparse
from pathlib import Path

import numpy as np

from src.guides import GUIDES
from src.index import Encoder
from src.semantic import PATH, corpus, digest


def prepare(file):
    labels = corpus(GUIDES)
    model = Encoder("lite")
    batch = []
    for start in range(0, len(labels), 30):
        batch.append(model.encode(labels[start : start + 30]))
        print("Mã hóa", min(start + 30, len(labels)), "/", len(labels), flush=True)
    vectors = np.vstack(batch)
    q = np.rint(
        vectors * 127 / np.abs(vectors).max(axis=1, keepdims=True).clip(min=1e-6)
    ).astype(np.int8)
    np.savez_compressed(file, key=np.asarray(digest(labels)), vectors=q)
    print("Đã lưu", file.name, q.shape)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--file", type=Path, default=PATH)
    prepare(**vars(p.parse_args()))
