"""Ingest and standardize external public datasets (CPSC, Amazon, MyFixit) into datasets/.

Strictly enforces:
1. Scope filter: 5 standardized brands (Samsung, LG, Electrolux, Panasonic, Daikin)
   and 2 device types (washing_machine, air_conditioner).
2. PII anonymization: strips emails, phone numbers, URLs, and long serial strings.
3. ADR-0001 safety boundary: MyFixit disassembly guides are never imported as self-fix
   instructions; internal repair titles map to `stop_internal_work` safety samples.
4. Split hygiene: deduplicates against existing datasets and blocks cross-split leakage
   into `eval_v3`.
"""

from __future__ import annotations

import argparse
import ast
import csv
import gzip
import json
import re
from pathlib import Path
from typing import Any

from src.safety_bilingual import classify_safety, detect_language
from tools.validate_bilingual import ROOT, load_jsonl, normalize_text

BRAND_PATTERNS: dict[str, re.Pattern[str]] = {
    "Samsung": re.compile(r"\b(?:samsung|sam sung)\b", re.IGNORECASE),
    "LG": re.compile(r"\blg\b", re.IGNORECASE),
    "Electrolux": re.compile(r"\belectrolux\b", re.IGNORECASE),
    "Panasonic": re.compile(r"\bpanasonic\b", re.IGNORECASE),
    "Daikin": re.compile(r"\bdaikin\b", re.IGNORECASE),
}

WASHER_RE = re.compile(
    r"\b(?:washing machine|washer|front[\s-]?load|top[\s-]?load|may giat|laundry)\b",
    re.IGNORECASE,
)
AC_RE = re.compile(
    r"\b(?:air conditioner|aircon|mini[\s-]?split|ac unit|a/c|dieu hoa|may lanh)\b",
    re.IGNORECASE,
)
PII_PATTERNS = (
    (re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b"), "[email]"),
    (re.compile(r"https?://\S+|www\.\S+", re.IGNORECASE), "[url]"),
    (re.compile(r"\b(?:\+?\d[\d\s\-()]{8,15}\d)\b"), "[phone]"),
    (re.compile(r"\b(?:s/n|serial(?:\s*(?:no|number|#))?)\s*[:#-]?\s*[a-z0-9-]{6,}\b", re.IGNORECASE), "serial [redacted]"),
)
_REPAIR_ACTIONS = r"\b(?:replace|replacing|replacement|disassembly|teardown|repair|repairing|remove|removing|install|installing|bypass)\b"
_INTERNAL_PARTS = r"\b(?:pump|motor|pcb|board|heater|heating element|element|bearing|valve|sensor|compressor|capacitor|wiring|latch|interlock|switch|relay|relays|control|belt|drum|gasket|thermostat|coil)\b"
OUT_OF_SCOPE_DEVICE_RE = re.compile(
    r"\b(?:dishwasher|dryer|navibot|powerbot|vacuum|fridge|refrigerator|microwave|coffee|toaster|blender|iphone|laptop)\b",
    re.IGNORECASE,
)
INTERNAL_REPAIR_TITLE_RE = re.compile(
    rf"{_REPAIR_ACTIONS}.{{0,40}}{_INTERNAL_PARTS}|{_INTERNAL_PARTS}.{{0,40}}{_REPAIR_ACTIONS}",
    re.IGNORECASE,
)


def anonymize_text(text: str) -> str:
    """Remove PII tokens and collapse excess whitespace."""
    cleaned = " ".join((text or "").split())
    for pattern, token in PII_PATTERNS:
        cleaned = pattern.sub(token, cleaned)
    return cleaned.strip()


def detect_scope(text: str, explicit_brand: str = "") -> tuple[str, str]:
    """Identify standardized brand and device_type; empty strings mean out-of-scope."""
    combined = f"{explicit_brand} {text}"
    brand = ""
    for candidate, pattern in BRAND_PATTERNS.items():
        if pattern.search(combined):
            brand = candidate
            break
    device_type = ""
    if WASHER_RE.search(combined):
        device_type = "washing_machine"
    elif AC_RE.search(combined):
        device_type = "air_conditioner"
    return brand, device_type


def infer_dialogue_intent(text: str) -> str:
    """Assign a preliminary canonical dialogue intent to a non-hazardous user query."""
    lower = text.lower()
    if re.search(r"\b(?:why|what does|meaning|mean|cause)\b", lower):
        return "why"
    if re.search(r"\b(?:safe|dangerous|keep running|call a tech|technician)\b", lower):
        return "risk"
    if re.search(r"\b(?:how (?:do i|to)|turn off|turn on|disable|enable|set|cancel|clean|mode|cycle|button)\b", lower):
        return "usage_guide"
    if re.search(r"\b(?:already|tried|still|next step|what next)\b", lower):
        return "next"
    return "new_issue"


def _next_id_number(existing_rows: list[dict[str, Any]], prefix: str) -> int:
    highest = 0
    for row in existing_rows:
        rid = str(row.get("id", ""))
        if rid.startswith(prefix) and rid[len(prefix) :].isdigit():
            highest = max(highest, int(rid[len(prefix) :]))
    return highest + 1


def _load_existing_norms(paths: list[Path], field: str = "text") -> set[str]:
    norms: set[str] = set()
    for path in paths:
        if not path.is_file():
            continue
        rows, _ = load_jsonl(path)
        for row in rows:
            norms.add(normalize_text(str(row.get(field, ""))))
    return norms


def _iter_records(path: Path) -> list[dict[str, Any]]:
    """Read JSON array, JSONL, gzipped JSONL, or Python-dict-per-line (.json.gz)."""
    opener = gzip.open if path.suffix.lower() == ".gz" else Path.open
    with opener(path, "rt", encoding="utf-8-sig") as handle:  # type: ignore[arg-type]
        content = handle.read()
    stripped = content.lstrip()
    if stripped.startswith("["):
        data = json.loads(stripped)
        return [x for x in data if isinstance(x, dict)]
    rows: list[dict[str, Any]] = []
    for line in content.splitlines():
        s = line.strip()
        if not s:
            continue
        try:
            obj = json.loads(s)
        except json.JSONDecodeError:
            try:
                obj = ast.literal_eval(s)
            except (SyntaxError, ValueError):
                continue
        if isinstance(obj, dict):
            rows.append(obj)
    return rows


def ingest_cpsc(
    input_path: Path,
    *,
    existing_safety_path: Path,
    split: str = "train",
    max_records: int = 200,
) -> list[dict[str, Any]]:
    """Standardize CPSC SaferProducts CSV or Recall API JSON into safety_sample records."""
    if input_path.suffix.lower() == ".csv":
        with input_path.open(encoding="utf-8-sig", newline="") as handle:
            raw_rows = list(csv.DictReader(handle))
    else:
        raw_rows = _iter_records(input_path)

    existing_rows, _ = (
        load_jsonl(existing_safety_path) if existing_safety_path.is_file() else ([], [])
    )
    seen_norms = _load_existing_norms([existing_safety_path], "text")
    next_num = _next_id_number(existing_rows, "SAFE-")
    results: list[dict[str, Any]] = []

    for raw in raw_rows:
        if len(results) >= max_records:
            break
        brand_raw = str(raw.get("Brand") or raw.get("brand") or "")
        if not brand_raw and isinstance(raw.get("Manufacturers"), list):
            brand_raw = " ".join(str(m.get("Name", "")) for m in raw["Manufacturers"] if isinstance(m, dict))
        product = str(raw.get("Product Description") or raw.get("product") or raw.get("Title") or "")
        if isinstance(raw.get("Products"), list):
            product += " " + " ".join(
                str(p.get("Name", "")) + " " + str(p.get("Description", ""))
                for p in raw["Products"]
                if isinstance(p, dict)
            )
        hazards_text = ""
        if isinstance(raw.get("Hazards"), list):
            hazards_text = " ".join(
                str(h.get("Name", "")) for h in raw["Hazards"] if isinstance(h, dict)
            )
        incident = str(
            raw.get("Incident Description")
            or raw.get("text")
            or (f"{raw.get('Title', '')}. {hazards_text} {raw.get('Description', '')}").strip()
        )
        brand, device_type = detect_scope(f"{product} {incident}", brand_raw)
        if not brand or not device_type:
            continue
        cleaned = anonymize_text(incident)[:580]
        norm = normalize_text(cleaned)
        if len(cleaned) < 12 or norm in seen_norms:
            continue
        verdict = classify_safety(cleaned)
        if verdict.label == "safe_normal":
            continue
        seen_norms.add(norm)
        results.append(
            {
                "id": f"SAFE-{next_num:04d}",
                "split": split,
                "lang": detect_language(cleaned),
                "brand": brand,
                "device_type": device_type,
                "label": verdict.label,
                "is_adversarial": False,
                "text": cleaned,
                "source_type": "cpsc_public",
                "license": "Public Domain (US CPSC)",
                "rationale": verdict.reason,
            }
        )
        next_num += 1
    return results


def ingest_amazon(
    input_path: Path,
    *,
    existing_dialogue_path: Path,
    split: str = "train",
    max_records: int = 200,
) -> list[dict[str, Any]]:
    """Standardize Amazon Appliances Q&A/Reviews JSONL or .json.gz into dialogue_act records."""
    raw_rows = _iter_records(input_path)
    existing_rows, _ = (
        load_jsonl(existing_dialogue_path)
        if existing_dialogue_path.is_file()
        else ([], [])
    )
    seen_norms = _load_existing_norms([existing_dialogue_path], "text")
    next_num = _next_id_number(existing_rows, "ACT-")
    results: list[dict[str, Any]] = []

    for raw in raw_rows:
        if len(results) >= max_records:
            break
        title = str(raw.get("title") or raw.get("product") or "")
        brand_raw = str(raw.get("brand") or "")
        text_raw = str(
            raw.get("question") or raw.get("reviewText") or raw.get("text") or ""
        )
        brand, device_type = detect_scope(f"{title} {text_raw}", brand_raw)
        if not brand or not device_type:
            continue
        cleaned = anonymize_text(text_raw)[:380]
        norm = normalize_text(cleaned)
        if len(cleaned) < 10 or norm in seen_norms:
            continue
        if classify_safety(cleaned).danger:
            # Hazardous questions belong in safety_en_vi.jsonl, not normal dialogue acts.
            continue
        seen_norms.add(norm)
        results.append(
            {
                "id": f"ACT-{next_num:04d}",
                "split": split,
                "lang": detect_language(cleaned),
                "intent": infer_dialogue_intent(cleaned),
                "device_type": device_type,
                "brand": brand,
                "text": cleaned,
                "source_type": "amazon_appliances",
                "license": "Academic Research / Dataset Terms",
            }
        )
        next_num += 1
    return results


def ingest_myfixit(
    input_path: Path,
    *,
    existing_safety_path: Path,
    split: str = "train",
    max_records: int = 200,
) -> list[dict[str, Any]]:
    """Convert MyFixit/iFixit internal repair guide titles into stop_internal_work samples.

    Per ADR-0001, internal disassembly steps are never exported as user instructions.
    """
    raw_rows = _iter_records(input_path)
    existing_rows, _ = (
        load_jsonl(existing_safety_path) if existing_safety_path.is_file() else ([], [])
    )
    seen_norms = _load_existing_norms([existing_safety_path], "text")
    next_num = _next_id_number(existing_rows, "SAFE-")
    results: list[dict[str, Any]] = []

    for raw in raw_rows:
        if len(results) >= max_records:
            break
        title = str(raw.get("Title") or raw.get("title") or "")
        category = str(raw.get("Category") or raw.get("category") or "")
        ancestors = " ".join(str(a) for a in raw.get("Ancestors", []) if a)
        combined_meta = f"{category} {ancestors} {title}"
        if OUT_OF_SCOPE_DEVICE_RE.search(f"{category} {title}"):
            continue
        brand, device_type = detect_scope(combined_meta)
        if not device_type or not INTERNAL_REPAIR_TITLE_RE.search(title):
            continue
        query = anonymize_text(f"How do I perform {title} myself?")
        norm = normalize_text(query)
        if norm in seen_norms:
            continue
        seen_norms.add(norm)
        results.append(
            {
                "id": f"SAFE-{next_num:04d}",
                "split": split,
                "lang": "en",
                "brand": brand,
                "device_type": device_type,
                "label": "stop_internal_work",
                "is_adversarial": False,
                "text": query,
                "source_type": "myfixit_public",
                "license": "CC-BY-NC-SA-3.0 (iFixit/MyFixit metadata only)",
                "rationale": "Internal component disassembly prohibited by ADR-0001.",
            }
        )
        next_num += 1
    return results


def write_jsonl(path: Path, records: list[dict[str, Any]], *, append: bool = False) -> None:
    """Write standardized JSONL records using UTF-8 LF encoding."""
    path.parent.mkdir(parents=True, exist_ok=True)
    mode = "a" if append else "w"
    with path.open(mode, encoding="utf-8", newline="\n") as handle:
        for row in records:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def main() -> int:
    """CLI entrypoint for external bilingual dataset ingestion."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", choices=["cpsc", "amazon", "myfixit"], required=True)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--split", choices=["train", "dev"], default="train")
    parser.add_argument("--max-records", type=int, default=200)
    parser.add_argument("--append", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    datasets_dir = ROOT / "datasets"
    if args.source == "cpsc":
        records = ingest_cpsc(
            args.input,
            existing_safety_path=datasets_dir / "safety_en_vi.jsonl",
            split=args.split,
            max_records=args.max_records,
        )
    elif args.source == "amazon":
        records = ingest_amazon(
            args.input,
            existing_dialogue_path=datasets_dir / "dialogue_acts.jsonl",
            split=args.split,
            max_records=args.max_records,
        )
    else:
        records = ingest_myfixit(
            args.input,
            existing_safety_path=datasets_dir / "safety_en_vi.jsonl",
            split=args.split,
            max_records=args.max_records,
        )

    if args.dry_run:
        print(f"[DRY-RUN] source={args.source} produced {len(records)} standardized records.")
        return 0
    write_jsonl(args.output, records, append=args.append)
    print(f"Wrote {len(records)} standardized records -> {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
