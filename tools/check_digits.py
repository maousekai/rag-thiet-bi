"""Đo định vị và nhận chữ số trên ảnh LCD độc lập, trước bộ lọc mã lỗi gia dụng."""

import argparse
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image

from src.led import MODEL, points


def check(csv_file, model, split, output):
    buckets = defaultdict(list)
    seen = {}
    with csv_file.open(encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            for key in (row["sha256"], row["source_id"]):
                if seen.setdefault(key, row["split"]) != row["split"]:
                    raise ValueError("Nguồn ảnh bị dùng chung.")
            if row["split"] == split:
                buckets[row["file"]].append(row)
    report = defaultdict(Counter)
    if not buckets:
        raise ValueError("Không có ảnh trong tập này.")
    for i, (name, rows) in enumerate(buckets.items(), 1):
        p = (csv_file.parent / name).resolve()
        if (
            not p.is_relative_to(csv_file.parent.resolve())
            or hashlib.sha256(p.read_bytes()).hexdigest() != rows[0]["sha256"]
        ):
            raise ValueError("Không khớp ảnh trong danh mục.")
        with Image.open(p) as rgb:
            predicted = points(rgb, model)
        taken = set()
        counts = report[
            rows[0]["source_id"].split(":")[0].split("_")[0].split("-")[0].split("/")[0]
        ]
        counts["images"] += 1
        for r in rows:
            x0, y0, x1, y1 = [float(r[k]) for k in ("x1", "y1", "x2", "y2")]
            x = (x0 + x1) / 2
            y = (y0 + y1) / 2
            height = y1 - y0
            candidates = [
                m
                for m in predicted
                if m not in taken
                and m.score >= 0.44
                and 0.55 * height <= m.h <= 1.65 * height
                and max(abs(m.x - x), abs(m.y - y)) <= 0.30 * height
            ]
            counts["labels"] += 1
            if candidates:
                m = max(candidates, key=lambda m: m.score)
                taken.add(m)
                counts["localized"] += 1
                counts["correct"] += int(m.char == r["label"])
        if i % 50 == 0:
            print(f"{i}/{len(buckets)}", flush=True)
    result = {
        "dataset": hashlib.sha256(csv_file.read_bytes()).hexdigest(),
        "model": hashlib.sha256(model.read_bytes()).hexdigest(),
        "split": split,
        "sources": dict(report),
        "total": sum(report.values(), Counter()),
    }
    output.write_text(json.dumps(result, indent=2), "utf8")
    print(result["total"])


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv_file", type=Path)
    p.add_argument("output", type=Path)
    p.add_argument("--model", type=Path, default=MODEL)
    p.add_argument("--split", choices=["valid", "test"], default="valid")
    check(**vars(p.parse_args()))
