"""Huấn luyện đầu phân loại loại thiết bị trên đặc trưng CLIP, giữ ảnh gốc ngoài gói."""

import argparse
import csv
import hashlib
import json
from collections import Counter
from pathlib import Path

import numpy as np
from PIL import Image, ImageOps

from src.scene import encode, predict, scores, setup

LABELS = {
    "washer_front": "washer_front",
    "washer_top": "washer_top",
    "ac_wall": "ac",
    "ac_remote": "remote",
    "other": "other",
    "washer_panel": "washer_panel",
    "ac_panel": "ac_panel",
    "appliance_label": "tag",
}


def feats(manifest, folder):
    with manifest.open(encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    net, prompts = setup()
    cache = folder / "scene-cache"
    cache.mkdir(parents=True, exist_ok=True)
    x = []
    y = []
    keys = []
    baseline = []
    groups = []
    for r in rows:
        p = (manifest.parent / r["file"]).resolve()
        if not p.is_relative_to(manifest.parent.resolve()):
            raise ValueError("Tệp nằm ngoài thư mục nguồn.")
        key = hashlib.sha256(p.read_bytes()).hexdigest()
        if key != r["sha256"] or key in keys:
            raise ValueError("Sai mã băm hoặc trùng ảnh.")
        name = cache / (key + ".npy")
        if not name.is_file():
            with Image.open(p) as im:
                rgb = ImageOps.exif_transpose(im).convert("RGB")
                rgb.thumbnail((1280, 1280))
                data = np.stack((encode(net, rgb), encode(net, ImageOps.mirror(rgb))))
                np.save(name, data)
        x.append(np.load(name, allow_pickle=False))
        y.append(LABELS[r["label"]])
        keys.append(key)
        groups.append(r.get("related_appliance_ref") or r["ref"])
        baseline.append(predict(scores(x[-1][0], prompts)))
    return np.stack(x), np.array(y), keys, baseline, groups


def fit(features, y, classes):
    # Mỗi nguồn đóng góp tổng trọng số như nhau trong lớp của nó.
    x = features.reshape(-1, features.shape[-1]).astype(np.float64)
    labels = np.repeat(y, features.shape[1])
    onehot = (labels[:, None] == np.asarray(classes)[None]).astype(np.float64)
    weights = np.sqrt(len(x) / (len(classes) * np.maximum(1, onehot.sum(axis=0))))[
        np.argmax(onehot, axis=1), None
    ]
    mean = np.average(x, axis=0, weights=weights[:, 0] ** 2)
    a = (x - mean) * weights
    if len(a) > a.shape[1]:
        result = np.linalg.solve(
            a.T @ a + 0.22 * np.eye(a.shape[1]), a.T @ (onehot * weights)
        )
    else:
        result = a.T @ np.linalg.solve(
            a @ a.T + 0.22 * np.eye(len(a)), onehot * weights
        )
    return {
        "classes": np.asarray(classes),
        "mean": mean.astype("f"),
        "coef": result.astype("f"),
    }


def train(manifest, out, supplement=None):
    out.mkdir(parents=True, exist_ok=True)
    x, y, keys, zero, groups = feats(manifest, out)
    extra = [supplement] if isinstance(supplement, Path) else supplement or []
    for path in extra:
        tail = feats(path, out)
        x = np.concatenate((x, tail[0]))
        y = np.concatenate((y, tail[1]))
        keys += tail[2]
        zero += tail[3]
        groups += tail[4]
    if len(set(keys)) != len(keys):
        raise ValueError("Ảnh bị trùng giữa các danh mục.")
    classes = sorted(set(y.tolist()))
    predictions = []
    for i in range(len(y)):
        mask = np.array(groups) != groups[i]
        state = fit(x[mask], y[mask], classes)
        layer = (x[i, 0] - state["mean"]) @ state["coef"]
        similar = x[i, 0] @ x[mask, 0].T
        predictions.append(
            [
                str(y[i]),
                zero[i],
                classes[int(layer.argmax())],
                round(float(layer.max()), 4),
                round(float(similar.max()), 4),
            ]
        )
    full = fit(x, y, classes)
    np.savez_compressed(out / "appliance.npz", **full)
    stats = {
        "groups": len(set(groups)),
        "n": len(y),
        "classes": dict(Counter(y.tolist())),
        "text_only": sum(a == b for a, b, *_ in predictions),
        "loo": sum(a == c for a, _, c, *_ in predictions),
    }
    print(stats, flush=True)
    (out / "scene-fit.json").write_text(
        json.dumps(
            {"stats": stats, "sha256": keys, "predictions": predictions}, indent=2
        ),
        "utf8",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("manifest", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--supplement", type=Path, action="append")
    train(**vars(p.parse_args()))
