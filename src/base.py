"""Đường dẫn, dữ liệu và chuẩn hóa dùng chung."""

import csv
import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"


def nfc(s):
    return unicodedata.normalize("NFC", s)


def plain(s):
    return "".join(
        c
        for c in unicodedata.normalize(
            "NFD", s.lower().replace("đ", "d").replace("Đ", "D")
        )
        if not unicodedata.combining(c)
    )


def tokens(s):
    return re.findall(r"[a-z0-9]+", plain(s))


def read(name):
    with (DATA / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def write_csv(path, rows):
    path.parent.mkdir(exist_ok=True, parents=True)
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=rows[0], lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def chunks():
    return [
        json.loads(x) for x in (DATA / "chunks.jsonl").read_text("utf8").splitlines()
    ]


BOOKS = {r["book"]: r for r in read("manifest")}
BRANDS = list(dict.fromkeys(b["brand"] for b in BOOKS.values()))
MODELS = {m: b for b, v in BOOKS.items() for m in v["models"].split()}


def entry(b, page, kind, text, key, **extra):
    m = BOOKS[b]
    return dict(
        id=f"{b}-{kind}-{key}",
        book=b,
        brand=m["brand"],
        device=m["device"],
        models=m["models"],
        page=int(page),
        kind=kind,
        text=nfc(f"{m['device']} {m['brand']} · {text}"),
        **extra,
    )
