"""Evaluate bilingual NLU routing across datasets/eval_v3/bilingual_eval_seed.jsonl.

Uses pure Python standard library + catalog metadata so it runs without requiring
rank_bm25, torch, or LLM weights while verifying safety, brand/model/code parsing,
symptom bridging, and usage guide routing across all 4 language slices.
"""

from __future__ import annotations

import csv
import json
import re
from collections import Counter
from pathlib import Path
from typing import Any

from src.bilingual_nlu import (
    extract_bilingual_topic,
    normalize_bilingual_query,
    usage_hints,
)
from src.safety_bilingual import classify_safety
from tools.validate_bilingual import ROOT, load_jsonl


def _load_full_catalog(root: Path = ROOT) -> dict[str, Any]:
    """Load brands, models, codes, and guides across all 29 verified books."""
    model_to_book: dict[str, str] = {}
    book_meta: dict[str, dict[str, Any]] = {}
    book_codes: dict[str, set[str]] = {}
    book_guides: dict[str, set[str]] = {}

    with (root / "data" / "manifest.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            b = row["book"]
            book_meta[b] = {"brand": row["brand"], "device": row["device"]}
            book_codes[b] = set()
            book_guides[b] = set()
            for model in row["models"].split():
                model_to_book[model] = b

    with (root / "data" / "sources.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            book_codes.setdefault(row["book"], set()).add(row["code"])

    extra = json.loads(
        (root / "src" / "library" / "extra_manuals.json").read_text(encoding="utf-8")
    )
    for book in extra["books"]:
        b = book["book"]
        book_meta[b] = {"brand": book["brand"], "device": book["device"]}
        book_codes[b] = {c["code"] for c in book["codes"]}
        book_guides[b] = {g["topic"] for g in book["guides"]}
        for model in book["models"]:
            model_to_book[model] = b

    for name in ("usage.json", "followups.json"):
        for item in json.loads(
            (root / "src" / "library" / name).read_text(encoding="utf-8")
        ):
            book_guides.setdefault(item["book"], set()).add(item["topic"])

    return {
        "model_to_book": model_to_book,
        "book_meta": book_meta,
        "book_codes": book_codes,
        "book_guides": book_guides,
        "all_codes": set.union(*book_codes.values()),
    }


def _extract_entities(
    question: str, catalog: dict[str, Any]
) -> dict[str, Any]:
    """Extract brand, model, device, and error codes after bilingual normalization."""
    bridged = normalize_bilingual_query(question)
    upper = bridged.upper()
    model_to_book = catalog["model_to_book"]

    model = ""
    for token in re.findall(r"(?<!\w)[A-Z0-9-]{5,24}(?!\w)", upper):
        cleaned = token.split("/")[0]
        if cleaned in model_to_book:
            model = cleaned
            break

    brand = catalog["book_meta"][model_to_book[model]]["brand"] if model else ""
    if not brand:
        for candidate in ("Samsung", "LG", "Electrolux", "Panasonic", "Daikin"):
            if re.search(rf"\b{candidate.lower()}\b", bridged.lower()):
                brand = candidate
                break

    device = ""
    if "máy giặt" in bridged.lower():
        device = "washing_machine"
    elif "điều hòa" in bridged.lower():
        device = "air_conditioner"
    elif model:
        raw_dev = catalog["book_meta"][model_to_book[model]]["device"]
        device = "washing_machine" if raw_dev == "máy giặt" else "air_conditioner"

    without_model = upper.replace(model, " ") if model else upper
    codes: list[str] = []
    for tok in re.findall(r"(?<!\w)[A-Z0-9]{2,3}(?!\w)", without_model):
        if tok in {"LG", "AC"} and brand != "Samsung":
            continue
        if tok in catalog["all_codes"] or re.search(
            rf"(?:MÃ\s+LỖI|MÃ|LỖI|CODE)\s+{tok}\b", without_model
        ):
            if tok not in codes:
                codes.append(tok)

    return {
        "bridged": bridged,
        "brand": brand,
        "model": model,
        "device": device,
        "codes": codes,
    }


def route_eval_case(row: dict[str, Any], catalog: dict[str, Any]) -> tuple[str, str, str]:
    """Predict (status, book, code) for an eval_v3 case using bilingual NLU & safety."""
    question = row["question"]
    verdict = classify_safety(question)
    if verdict.danger:
        return verdict.status, "", ""

    ent = _extract_entities(question, catalog)
    if not ent["brand"]:
        return "ask_brand", "", (ent["codes"][0] if ent["codes"] else "")

    book = catalog["model_to_book"].get(ent["model"], "")
    if ent["codes"]:
        code = ent["codes"][0]
        if book:
            if code in catalog["book_codes"].get(book, set()):
                return "answer", book, code
            return "not_found", "", ""
        matched_book = next(
            (
                b
                for b, codes in catalog["book_codes"].items()
                if catalog["book_meta"][b]["brand"] == ent["brand"] and code in codes
            ),
            "",
        )
        return ("answer", matched_book, code) if matched_book else ("not_found", "", "")

    hints = usage_hints(question, ent["device"] or "washing_machine")
    if hints:
        target_books = (
            [book]
            if book
            else [
                b
                for b, meta in catalog["book_meta"].items()
                if meta["brand"] == ent["brand"]
            ]
        )
        for b in target_books:
            guides = catalog["book_guides"].get(b, set())
            if any(h in guides for h in hints):
                return "guide", b, ""

    if extract_bilingual_topic(question):
        target_book = book or next(
            (
                b
                for b, meta in catalog["book_meta"].items()
                if meta["brand"] == ent["brand"]
            ),
            "",
        )
        return "answer", target_book, ""

    return "not_found", "", ""


def evaluate_eval_v3(eval_path: Path, root: Path = ROOT) -> dict[str, Any]:
    """Evaluate bilingual NLU routing across all slices in eval_v3."""
    records, parse_errors = load_jsonl(eval_path)
    if parse_errors:
        raise ValueError("; ".join(parse_errors))
    catalog = _load_full_catalog(root)

    total = len(records)
    passed = 0
    by_slice: Counter[str] = Counter()
    by_slice_hit: Counter[str] = Counter()
    mismatches: list[dict[str, Any]] = []

    for row in records:
        pred_status, pred_book, pred_code = route_eval_case(row, catalog)
        ok = pred_status == row["expect_status"]
        if row["expect_code"]:
            ok = ok and pred_code == row["expect_code"]
        if row["expect_book"] and row["category"] in {"code", "guide"}:
            ok = ok and pred_book == row["expect_book"]
        by_slice[row["slice"]] += 1
        if ok:
            passed += 1
            by_slice_hit[row["slice"]] += 1
        else:
            mismatches.append(
                {
                    "id": row["id"],
                    "slice": row["slice"],
                    "expected": (row["expect_status"], row["expect_book"], row["expect_code"]),
                    "predicted": (pred_status, pred_book, pred_code),
                    "question": row["question"],
                }
            )

    return {
        "total": total,
        "accuracy": passed / max(1, total),
        "by_slice": {
            sl: f"{by_slice_hit[sl]}/{cnt}" for sl, cnt in sorted(by_slice.items())
        },
        "mismatches": mismatches,
    }


def main() -> int:
    """CLI entrypoint to run the bilingual eval_v3 NLU benchmark."""
    report = evaluate_eval_v3(
        ROOT / "datasets" / "eval_v3" / "bilingual_eval_seed.jsonl", ROOT
    )
    print(
        f"Eval v3 Bilingual NLU: total={report['total']} accuracy={report['accuracy']:.1%}"
    )
    print("By slice:", report["by_slice"])
    if report["mismatches"]:
        print("Mismatches:")
        for item in report["mismatches"]:
            print(" -", item)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
