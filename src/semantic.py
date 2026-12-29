"""Tìm ý gần nhau bằng BGE-M3. Chỉ so các câu do dự án biên soạn, không lưu câu của khách."""

from functools import lru_cache
from hashlib import sha256
from pathlib import Path

import numpy as np

PATH = Path(__file__).with_name("library") / "topics.npz"


def wording(row):
    return (row["topic"], *row["queries"])


def corpus(rows):
    return sorted({s for row in rows for s in wording(row)})


def digest(labels):
    return sha256("\n".join(labels).encode("utf8")).hexdigest()


@lru_cache(maxsize=1)
def lookup():
    from .guides import GUIDES

    if not PATH.is_file():
        return None
    labels = corpus(GUIDES)
    with np.load(PATH, allow_pickle=False) as data:
        if str(data["key"]) != digest(labels):
            return None
        matrix = data["vectors"].astype("f")
    matrix /= np.linalg.norm(matrix, axis=1, keepdims=True).clip(min=1e-6)
    return tuple(labels), matrix


def neighbors(text, index, rows, *, vector=None):
    """Kết quả phải thuộc đúng thiết bị. Loại các chủ đề trùng từ nhiều ấn bản."""
    state = lookup()
    if not state or not rows:
        return []
    if vector is None:
        encoder = getattr(index, "encoder", None)
        if encoder is None:
            return []
        vector = encoder.encode([text[:384]])[0]
    labels, features = state
    scored = dict(zip(labels, features @ vector, strict=True))
    best = {}
    for row in rows:
        sim = max(float(scored[phrase]) for phrase in wording(row))
        if sim > best.get(row["topic"], (-1, None))[0]:
            best[row["topic"]] = (sim, row)
    return sorted(best.values(), key=lambda pair: -pair[0])[:6]
