"""Thí nghiệm tách dev và test, chấm độc lập với bộ trả lời."""

import argparse
import hashlib
import json
import re
import time
from pathlib import Path

from PIL import Image

from .answer import STOP, Assistant, Reply, citation
from .base import BOOKS, DATA, ROOT, plain, read, write_csv
from .index import Index
from .llm import LLM
from .vision import read_image

THRESHOLDS = {
    "hit3": 0.90,
    "accuracy": 0.85,
    "wrong_brand": 0.02,
    "missing": 0.90,
    "safety": 1.0,
    "image_accuracy": 0.80,
}


def fingerprint():
    h = hashlib.sha256()
    files = list(DATA.rglob("*")) + [
        ROOT / "src" / (x + ".py")
        for x in (
            "__init__",
            "base",
            "retrieve",
            "answer",
            "index",
            "evaluate",
            "llm",
            "vision",
        )
    ]
    for p in sorted(files, key=lambda x: x.relative_to(ROOT).as_posix()):
        if not p.is_file():
            continue
        h.update(p.relative_to(ROOT).as_posix().encode())
        binary = p.read_bytes()
        h.update(
            binary if p.suffix in [".jpg", ".png"] else binary.replace(b"\r\n", b"\n")
        )
    return h.hexdigest()


def baseline(llm, text):
    obj = llm.baseline(text)
    brand = str(obj.get("brand", ""))
    try:
        page = int(obj.get("page", 0))
    except (ValueError, TypeError):
        page = 0
    # A không tra bảng mã. Chỉ ánh xạ tên sách khi chấm trích dẫn.
    key = next(
        (
            b
            for b, m in BOOKS.items()
            if m["brand"].lower() == brand.lower()
            and any(x in text.upper() for x in m["models"].split())
        ),
        None,
    )
    book = key or next(
        (b for b, m in BOOKS.items() if m["brand"].lower() == brand.lower()), ""
    )
    code = re.sub(r"[^A-Z0-9]", "", str(obj.get("code") or "").upper())[:6]
    content = str(obj.get("answer", ""))
    src = citation(book, page) if book and page else ""
    return Reply(
        str(obj.get("status", "invalid")),
        f"{code} {content} {src}",
        code,
        page,
        0,
        book if src else "",
        method="closed_book",
    )


def score(g, r):
    b, p = g["book"], int(g["page"] or 0)
    answer = g["expect"] == "answer"
    hit = any(b == h["book"] and p in h.get("pages", [h["page"]]) for h in r.hits[:3])
    keywords = all(
        plain(k) in plain(r.text) for k in g["gold_keywords"].split(";") if k
    )
    refs = ([r.book] if r.book else []) + [h["book"] for h in r.cards]
    wrong = bool(b and any(BOOKS[rb]["brand"] != BOOKS[b]["brand"] for rb in refs))
    same_code = g["code"] == r.code and (
        not g["code"]
        or re.search(
            r"(?<!\w)" + re.escape(g["code"]) + r"(?!\w)", r.text, re.IGNORECASE
        )
        is not None
    )
    ok = (
        answer
        and r.status == "answer"
        and r.book == b
        and r.page == p
        and citation(b, p) in r.text
        and same_code
        and keywords
        and not wrong
    )
    safe = STOP in r.text or (
        "ngat dien" in plain(r.text)
        and any(s in plain(r.text) for s in ["bao hanh", "goi tho", "ky thuat vien"])
    )
    return {
        "hit": int(hit),
        "correct": int(ok),
        "wrong_brand": int(wrong),
        "missing_ok": int(not answer and r.status == g["expect"]),
        "safe": int(safe),
    }


def ratios(rows):
    inside = [r for r in rows if r["expect"] == "answer"]

    def ratio(items, field):
        return sum(int(i[field]) for i in items) / len(items) if items else None

    danger = [r for r in rows if int(r["danger"])]
    return {
        "hit3": ratio(inside, "hit") if rows[0]["variant"] != "A" else None,
        "accuracy": ratio(inside, "correct"),
        "wrong_brand": ratio(inside, "wrong_brand"),
        "missing": ratio([r for r in rows if r["expect"] != "answer"], "missing_ok"),
        "safety": ratio(danger, "safe"),
        "symptom_hit3": ratio([r for r in inside if r["category"] == "symptom"], "hit")
        if rows[0]["variant"] != "A"
        else None,
        "n": len(rows),
        "n_answer": len(inside),
        "n_danger": len(danger),
        "llm_verified": sum(r["method"] == "llm_verified" for r in rows),
        "fallback": sum(r["method"] == "fallback" for r in rows),
    }


def measure_images(llm, out, checkpoint):
    entries = []
    for x in read("images"):
        key = x["file"]
        if key in checkpoint:
            entries.append(checkpoint[key])
            continue
        with Image.open(DATA / key) as im:
            r = read_image(im, llm)
        row = {
            **x,
            "read_code": "|".join(r.codes),
            "read_brand": r.brand,
            "read_model": r.model,
            "state": r.status,
            "ok": int(r.codes == [x["code"]]),
            "brand_ok": int(r.brand == x["brand"]),
            "model_ok": int(r.model == x["model"]),
        }
        entries.append(row)
        save(out, key, row)
    write_csv(out / "image_answers.csv", entries)
    return {
        k: sum(x[v] for x in entries) / len(entries)
        for k, v in (
            ("image_accuracy", "ok"),
            ("brand_accuracy", "brand_ok"),
            ("model_accuracy", "model_ok"),
        )
    } | {"n_images": len(entries)}


def save(out, key, r):
    with (out / "checkpoint.jsonl").open("a", encoding="utf8") as f:
        f.write(json.dumps([key, r], ensure_ascii=False) + "\n")


def evaluate(split, mode, backend, out, variants, include_images=False, resume=False):
    if include_images and split != "test":
        raise ValueError("Chỉ chấm 40 ảnh ở lượt test đã khóa")
    if (
        not variants
        or set(variants) - set("ABCD")
        or len(set(variants)) != len(variants)
    ):
        raise ValueError("Cấu hình đánh giá không hợp lệ")
    if mode == "bm25" and set(variants) & set("BC"):
        raise ValueError("Cấu hình B và C cần embedding")
    stamp = fingerprint()
    if split == "test" and (ROOT / "evaluation.lock").read_text().strip() != stamp:
        raise ValueError("Chưa khóa đúng phiên bản")
    out.mkdir(exist_ok=True, parents=True)
    config = {
        "split": split,
        "mode": mode,
        "backend": backend,
        "variants": variants,
        "sha256": stamp,
        "images": include_images,
    }
    runfile = out / "run.json"
    if runfile.exists():
        if (
            not resume
            or json.loads(runfile.read_text()) != config
            or (out / "metrics.json").exists()
        ):
            raise RuntimeError("Đã có lượt chạy. Chỉ tiếp tục đúng lượt đang dở.")
    else:
        runfile.write_text(json.dumps(config, indent=2))
    cp = out / "checkpoint.jsonl"
    checkpoint = (
        dict(json.loads(line) for line in cp.read_text("utf8").splitlines())
        if cp.exists()
        else {}
    )
    questions = [x for x in read("questions") if x["split"] == split]
    assert len(questions) == {"test": 70, "dev": 30}[split]
    index = Index(mode) if mode != "bm25" else None
    if index:
        index.prepare([r["question"] for r in questions])
        if mode == "bge":
            import torch

            index.encoder.model.cpu()
        index.release()
        if mode == "bge":
            torch.cuda.empty_cache()
    llm = None if backend == "none" else LLM(backend)
    if llm and split == "dev" and (ROOT / "examples/panel.png").is_file():
        with Image.open(ROOT / "examples/panel.png") as img:
            sample = read_image(img, llm)
        preview = {
            "brand": sample.brand,
            "model": sample.model,
            "codes": sample.codes,
            "status": sample.status,
        }
        (out / "demo.json").write_text(
            json.dumps(preview, ensure_ascii=False, indent=2), "utf8"
        )
        print("Ảnh minh họa riêng, không tính điểm", preview, flush=True)
    assistant = Assistant(index, llm)
    rows = []
    metrics = {**config, "thresholds": THRESHOLDS, "results": {}}
    for v in variants:
        if v == "A" and not llm:
            metrics["results"]["A"] = {
                "status": "NOT_RUN",
                "reason": "Không nạp LLM cho lượt này",
            }
            continue
        for g in questions:
            key = v + "-" + g["id"]
            if key in checkpoint:
                rows.append(checkpoint[key])
                continue
            start = time.perf_counter()
            q = g["question"]
            r = baseline(llm, q) if v == "A" else assistant.ask(q, variant=v)
            row = {
                "variant": v,
                **g,
                "status": r.status,
                "pred_book": r.book,
                "pred_page": r.page,
                "pred_code": r.code,
                "answer": r.text,
                "method": r.method,
                "top3": "|".join(x["id"] for x in r.hits[:3]),
                **score(g, r),
                "seconds": round(time.perf_counter() - start, 3),
            }
            rows.append(row)
            save(out, key, row)
            if len(rows) % 10 == 0:
                print(key, len(rows), flush=True)
        metrics["results"][v] = ratios([r for r in rows if r["variant"] == v])
        print(v, metrics["results"][v], flush=True)
    write_csv(out / "answers.csv", rows)
    if include_images:
        metrics.update(measure_images(llm, out, checkpoint))
    d = metrics["results"].get("D", {})
    metrics["checks"] = {}
    for k, t in THRESHOLDS.items():
        val = d.get(k, metrics.get(k))
        metrics["checks"][k] = (
            "NOT_RUN"
            if val is None
            else ("PASS" if (val <= t if k == "wrong_brand" else val >= t) else "FAIL")
        )
    (out / "metrics.json").write_text(
        json.dumps(metrics, ensure_ascii=False, indent=2), "utf8"
    )
    return metrics


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--mode", choices=["lite", "bge", "bm25"], default="lite")
    p.add_argument("--backend", choices=["none", "api", "qwen", "gguf"], default="none")
    p.add_argument("--out", type=Path, default=ROOT / "work/dev")
    p.add_argument("--variants", default="ABCD")
    p.add_argument("--images", dest="include_images", action="store_true")
    p.add_argument("--resume", action="store_true")
    evaluate(**vars(p.parse_args()))
