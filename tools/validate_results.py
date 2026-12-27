"""Đối soát điểm từ câu trả lời đã lưu. Không gọi lại mô hình."""

import argparse
import csv
import json
from collections import Counter
from math import isclose
from pathlib import Path

from src.answer import Reply
from src.base import ROOT, chunks, read
from src.evaluate import THRESHOLDS, fingerprint, ratios, score


def load(path):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def checked(ok, what):
    if not ok:
        raise ValueError("Không khớp " + str(what))


def verify(folder, *, frozen=True):
    m = json.loads((folder / "metrics.json").read_text("utf8"))
    config = json.loads((folder / "run.json").read_text("utf8"))
    checked(all(m[k] == v for k, v in config.items()), "cấu hình")
    checked(m["thresholds"] == THRESHOLDS, "ngưỡng")
    checked(m["split"] in ("dev", "test"), "tập dữ liệu")
    if frozen:
        checked(m["sha256"] == fingerprint(), "mã băm dữ liệu và mô hình")
        if m["split"] == "test":
            checked(
                (ROOT / "evaluation.lock").read_text("utf8").strip() == m["sha256"],
                "bản khóa",
            )
    gold = {x["id"]: x for x in read("questions") if x["split"] == m["split"]}
    byid = {d["id"]: d for d in chunks()}
    rows = load(folder / "answers.csv")
    for row in rows:
        g = gold[row["id"]]
        checked(all(g[k] == row[k] for k in g), g["id"])
        hits = [byid[x] for x in row["top3"].split("|") if x]
        r = Reply(
            row["status"],
            row["answer"],
            row["pred_code"],
            int(row["pred_page"]),
            book=row["pred_book"],
            hits=hits,
        )
        for name, v in score(g, r).items():
            checked(int(row[name]) == v, (g["id"], row["variant"], name))
        checked(float(row["seconds"]) >= 0, g["id"] + " thời gian")
    checked(set(m["results"]) == set(m["variants"]), "cấu hình đã chạy")
    checked(not {r["variant"] for r in rows} - set(m["variants"]), "cấu hình lạ")
    for variant in m["variants"]:
        current = [x for x in rows if x["variant"] == variant]
        obj = m["results"][variant]
        if obj.get("status") == "NOT_RUN":
            checked(not current and obj.get("reason"), variant + " thiếu lý do")
            continue
        checked(
            Counter(r["id"] for r in current) == Counter(gold.keys()),
            variant + " số lần trả lời mỗi câu",
        )
        checked(ratios(current) == obj, variant + " điểm tổng hợp")
    images = []
    if m["images"]:
        images = load(folder / "image_answers.csv")
        source = {x["file"]: x for x in read("images")}
        checked(
            Counter(x["file"] for x in images) == Counter(source.keys()),
            "số lần đọc ảnh",
        )
        checked(m["n_images"] == len(images), "số ảnh")
        for row in images:
            checked(
                all(row[k] == v for k, v in source[row["file"]].items()), row["file"]
            )
            for goldkey, metric in [
                ("code", "ok"),
                ("model", "model_ok"),
                ("brand", "brand_ok"),
            ]:
                checked(
                    int(row[metric]) == int(row["read_" + goldkey] == row[goldkey]),
                    row["file"] + metric,
                )
        for col, metric in [
            ("ok", "image_accuracy"),
            ("model_ok", "model_accuracy"),
            ("brand_ok", "brand_accuracy"),
        ]:
            checked(
                isclose(sum(int(row[col]) for row in images) / len(images), m[metric]),
                metric,
            )
    d = m["results"].get("D", {})
    for key, limit in THRESHOLDS.items():
        observed = d.get(key, m.get(key))
        if observed is None:
            outcome = "NOT_RUN"
        else:
            outcome = (
                "PASS"
                if (observed <= limit if key == "wrong_brand" else observed >= limit)
                else "FAIL"
            )
        checked(m["checks"][key] == outcome, key)
    return m, rows, images


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path, nargs="?", default=ROOT / "results")
    m, rows, images = verify(p.parse_args().folder)
    print(
        f"Khớp {len(rows)} câu trả lời và {len(images)} ảnh · {m['split']} · {m['sha256']}"
    )
