"""Validate standardized bilingual datasets (EN-VI) without touching evaluation.lock."""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
import unicodedata
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

VALID_BRANDS = frozenset({"Samsung", "LG", "Electrolux", "Panasonic", "Daikin"})
VALID_DEVICES = frozenset({"washing_machine", "air_conditioner"})
VALID_FORMS = frozenset({"front_load", "top_load", "wall_split", "unspecified"})
VALID_FIX_LEVELS = frozenset({"self_fix", "try_then_call", "call_technician"})
VALID_CARD_KINDS = frozenset({"code", "symptom", "guide"})
VALID_EN_STATUS = frozenset({"embedded_in_vi_pdf", "needs_en_pdf", "verified_en_pdf"})
VALID_SAFETY_LABELS = frozenset(
    {
        "emergency_gas",
        "emergency_fire_electric",
        "stop_water_leak",
        "stop_internal_work",
        "safe_normal",
    }
)
VALID_DIALOGUE_INTENTS = frozenset(
    {
        "next",
        "repeat",
        "why",
        "risk",
        "solved",
        "handoff",
        "source",
        "all",
        "device_identity",
        "greeting",
        "usage_guide",
        "new_issue",
    }
)
VALID_LANGS = frozenset({"vi", "en", "mixed"})
VALID_SPLITS = frozenset({"train", "dev", "eval_v3"})
VALID_EVAL_SLICES = frozenset({"vi", "en", "code_mixed", "cross_lingual"})
VALID_EVAL_CATEGORIES = frozenset(
    {"code", "symptom", "guide", "missing", "outside", "safety"}
)
VALID_EVAL_STATUSES = frozenset(
    {"answer", "guide", "ask_brand", "ask_model", "not_found", "emergency", "stop"}
)
SHA256_RE = re.compile(r"^[0-9a-f]{64}$")
LOCKED_CORE_MODULES = (
    "__init__",
    "base",
    "retrieve",
    "answer",
    "index",
    "evaluate",
    "llm",
    "vision",
)


def normalize_text(text: str) -> str:
    """Normalize text for duplicate and cross-split leakage detection."""
    folded = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    stripped = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+", stripped))


def compute_lock_fingerprint(root: Path = ROOT) -> str:
    """Replicate src.evaluate.fingerprint using only Python standard library."""
    digest = hashlib.sha256()
    data_dir = root / "data"
    files = list(data_dir.rglob("*")) + [
        root / "src" / f"{name}.py" for name in LOCKED_CORE_MODULES
    ]
    for path in sorted(files, key=lambda p: p.relative_to(root).as_posix()):
        if not path.is_file():
            continue
        digest.update(path.relative_to(root).as_posix().encode("utf-8"))
        raw = path.read_bytes()
        normalized = raw if path.suffix in {".jpg", ".png"} else raw.replace(b"\r\n", b"\n")
        digest.update(normalized)
    return digest.hexdigest()


def verify_evaluation_lock(root: Path = ROOT) -> list[str]:
    """Ensure evaluation.lock matches the current repository fingerprint."""
    lock_file = root / "evaluation.lock"
    if not lock_file.is_file():
        return ["Missing evaluation.lock file."]
    expected = lock_file.read_text(encoding="utf-8").strip()
    actual = compute_lock_fingerprint(root)
    if actual != expected:
        return [f"evaluation.lock mismatch: expected {expected[:12]}, got {actual[:12]}."]
    return []


def load_catalog_books(root: Path = ROOT) -> dict[str, dict[str, Any]]:
    """Load the 29 verified book entries across core v1 and extra v2 catalogs."""
    books: dict[str, dict[str, Any]] = {}
    with (root / "data" / "manifest.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            books[row["book"]] = {
                "brand": row["brand"],
                "sha256": row["sha256"],
                "pages": int(row["pages"]),
            }
    extra = json.loads(
        (root / "src" / "library" / "extra_manuals.json").read_text(encoding="utf-8")
    )
    for book in extra["books"]:
        books[book["book"]] = {
            "brand": book["brand"],
            "sha256": book["sha256"],
            "pages": int(book["pages"]),
        }
    return books


def load_jsonl(path: Path) -> tuple[list[dict[str, Any]], list[str]]:
    """Parse a UTF-8 JSONL file and report any syntax errors with line numbers."""
    if not path.is_file():
        return [], [f"Missing file: {path}"]
    records: list[dict[str, Any]] = []
    errors: list[str] = []
    for line_no, raw in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
        if not raw.strip():
            continue
        try:
            item = json.loads(raw)
        except json.JSONDecodeError as exc:
            errors.append(f"{path.name}:{line_no} invalid JSON ({exc.msg})")
            continue
        if not isinstance(item, dict):
            errors.append(f"{path.name}:{line_no} expected JSON object")
            continue
        records.append(item)
    return records, errors


def validate_schemas(datasets_dir: Path) -> list[str]:
    """Validate that all required JSON Schema files exist and parse cleanly."""
    required_files = (
        "canonical_manual.schema.json",
        "safety_sample.schema.json",
        "dialogue_act.schema.json",
        "eval_case.schema.json",
    )
    errors: list[str] = []
    schema_dir = datasets_dir / "schema"
    for filename in required_files:
        path = schema_dir / filename
        if not path.is_file():
            errors.append(f"Missing schema file: {path.name}")
            continue
        try:
            doc = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"Invalid JSON in schema {path.name}: {exc.msg}")
            continue
        if not isinstance(doc, dict) or "properties" not in doc or "required" not in doc:
            errors.append(f"Schema {path.name} missing 'properties' or 'required'.")
    return errors


def validate_glossary(glossary_path: Path) -> list[str]:
    """Validate datasets/glossary_en_vi.json structure, scope, and unique term IDs."""
    if not glossary_path.is_file():
        return [f"Missing glossary: {glossary_path.name}"]
    errors: list[str] = []
    data = json.loads(glossary_path.read_text(encoding="utf-8"))
    brands = set(data.get("scope", {}).get("brands", []))
    if brands != VALID_BRANDS:
        errors.append(f"glossary scope.brands mismatch: {sorted(brands)}")
    terms = data.get("terms", [])
    if not terms:
        return errors + ["glossary has no terms."]
    seen_ids: set[str] = set()
    for term in terms:
        tid = term.get("id", "")
        if not tid or tid in seen_ids:
            errors.append(f"Duplicate or empty glossary term id: {tid!r}")
        seen_ids.add(tid)
        if not term.get("en") or not term.get("vi"):
            errors.append(f"Glossary term {tid} must have non-empty 'en' and 'vi' lists.")
    return errors


def validate_manuals_manifest(
    manifest_path: Path,
    catalog_books: dict[str, dict[str, Any]],
) -> list[str]:
    """Validate datasets/manuals_manifest_en.csv against the 29 verified catalog books."""
    if not manifest_path.is_file():
        return [f"Missing manifest: {manifest_path.name}"]
    errors: list[str] = []
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))

    seen_books: set[str] = set()
    for idx, row in enumerate(rows, 2):
        book = row.get("book", "")
        if book in seen_books:
            errors.append(f"manuals_manifest_en.csv:{idx} duplicate book {book!r}")
        seen_books.add(book)
        if book not in catalog_books:
            errors.append(f"manuals_manifest_en.csv:{idx} unknown book {book!r}")
            continue
        ref = catalog_books[book]
        if row.get("brand") != ref["brand"] or row.get("brand") not in VALID_BRANDS:
            errors.append(f"manuals_manifest_en.csv:{idx} invalid brand for {book}")
        if row.get("vi_sha256") != ref["sha256"]:
            errors.append(f"manuals_manifest_en.csv:{idx} vi_sha256 mismatch for {book}")
        if row.get("device_type") not in VALID_DEVICES:
            errors.append(f"manuals_manifest_en.csv:{idx} invalid device_type for {book}")
        if row.get("form_factor") not in VALID_FORMS:
            errors.append(f"manuals_manifest_en.csv:{idx} invalid form_factor for {book}")
        if row.get("en_status") not in VALID_EN_STATUS:
            errors.append(f"manuals_manifest_en.csv:{idx} invalid en_status for {book}")
        en_sha = row.get("en_sha256", "")
        if en_sha and not SHA256_RE.match(en_sha):
            errors.append(f"manuals_manifest_en.csv:{idx} malformed en_sha256 for {book}")
        if row.get("en_verified") == "1":
            if not en_sha or not row.get("en_first_page") or not row.get("en_last_page"):
                errors.append(
                    f"manuals_manifest_en.csv:{idx} en_verified=1 requires en_sha256 and EN page bounds ({book})"
                )

    missing = sorted(set(catalog_books) - seen_books)
    if missing:
        errors.append(f"manuals_manifest_en.csv missing catalog books: {', '.join(missing)}")
    return errors


def _check_split_leakage(
    records: list[dict[str, Any]],
    text_field: str,
    dataset_name: str,
) -> list[str]:
    """Ensure normalized texts do not leak between train/dev and eval_v3."""
    errors: list[str] = []
    seen: dict[str, tuple[str, str]] = {}
    for row in records:
        norm = normalize_text(str(row.get(text_field, "")))
        split = str(row.get("split", ""))
        row_id = str(row.get("id", ""))
        if norm in seen:
            prev_split, prev_id = seen[norm]
            kind = "cross-split leakage" if prev_split != split else "duplicate text"
            errors.append(
                f"{dataset_name}: {kind} between {prev_id} ({prev_split}) and {row_id} ({split})"
            )
        else:
            seen[norm] = (split, row_id)
    return errors


def validate_safety_dataset(safety_path: Path) -> list[str]:
    """Validate datasets/safety_en_vi.jsonl schema compliance and split hygiene."""
    records, errors = load_jsonl(safety_path)
    seen_ids: set[str] = set()
    for row in records:
        rid = str(row.get("id", ""))
        if not re.fullmatch(r"SAFE-[0-9]{4}", rid) or rid in seen_ids:
            errors.append(f"safety_en_vi.jsonl invalid or duplicate id: {rid!r}")
        seen_ids.add(rid)
        if row.get("split") not in VALID_SPLITS:
            errors.append(f"{rid}: invalid split {row.get('split')!r}")
        if row.get("lang") not in VALID_LANGS:
            errors.append(f"{rid}: invalid lang {row.get('lang')!r}")
        if row.get("label") not in VALID_SAFETY_LABELS:
            errors.append(f"{rid}: invalid label {row.get('label')!r}")
        brand = row.get("brand", "")
        if brand and brand not in VALID_BRANDS:
            errors.append(f"{rid}: invalid brand {brand!r}")
        if not isinstance(row.get("is_adversarial"), bool):
            errors.append(f"{rid}: is_adversarial must be boolean")
        if len(str(row.get("text", "")).strip()) < 4:
            errors.append(f"{rid}: text too short")
        if not row.get("license"):
            errors.append(f"{rid}: missing license")
    errors.extend(_check_split_leakage(records, "text", "safety_en_vi.jsonl"))
    return errors


def validate_dialogue_dataset(dialogue_path: Path) -> list[str]:
    """Validate datasets/dialogue_acts.jsonl schema compliance and split hygiene."""
    records, errors = load_jsonl(dialogue_path)
    seen_ids: set[str] = set()
    for row in records:
        rid = str(row.get("id", ""))
        if not re.fullmatch(r"ACT-[0-9]{4}", rid) or rid in seen_ids:
            errors.append(f"dialogue_acts.jsonl invalid or duplicate id: {rid!r}")
        seen_ids.add(rid)
        if row.get("split") not in VALID_SPLITS:
            errors.append(f"{rid}: invalid split {row.get('split')!r}")
        if row.get("lang") not in VALID_LANGS:
            errors.append(f"{rid}: invalid lang {row.get('lang')!r}")
        if row.get("intent") not in VALID_DIALOGUE_INTENTS:
            errors.append(f"{rid}: invalid intent {row.get('intent')!r}")
        brand = row.get("brand", "")
        if brand and brand not in VALID_BRANDS:
            errors.append(f"{rid}: invalid brand {brand!r}")
        if not row.get("license"):
            errors.append(f"{rid}: missing license")
    errors.extend(_check_split_leakage(records, "text", "dialogue_acts.jsonl"))
    return errors


def validate_eval_v3(
    eval_path: Path,
    catalog_books: dict[str, dict[str, Any]],
    locked_questions_path: Path,
) -> list[str]:
    """Validate eval_v3 cases and enforce strict separation from locked v1 questions."""
    records, errors = load_jsonl(eval_path)
    locked_norms: set[str] = set()
    if locked_questions_path.is_file():
        with locked_questions_path.open(encoding="utf-8-sig", newline="") as handle:
            locked_norms = {
                normalize_text(r["question"]) for r in csv.DictReader(handle)
            }

    seen_ids: set[str] = set()
    seen_questions: set[str] = set()
    for row in records:
        rid = str(row.get("id", ""))
        if not re.fullmatch(r"EV3-[0-9]{4}", rid) or rid in seen_ids:
            errors.append(f"eval_v3 invalid or duplicate id: {rid!r}")
        seen_ids.add(rid)
        if row.get("slice") not in VALID_EVAL_SLICES:
            errors.append(f"{rid}: invalid slice {row.get('slice')!r}")
        if row.get("category") not in VALID_EVAL_CATEGORIES:
            errors.append(f"{rid}: invalid category {row.get('category')!r}")
        if row.get("expect_status") not in VALID_EVAL_STATUSES:
            errors.append(f"{rid}: invalid expect_status {row.get('expect_status')!r}")
        brand = row.get("brand", "")
        if brand and brand not in VALID_BRANDS:
            errors.append(f"{rid}: invalid brand {brand!r}")
        book = row.get("expect_book", "")
        if book and book not in catalog_books:
            errors.append(f"{rid}: unknown expect_book {book!r}")
        if not isinstance(row.get("danger"), bool):
            errors.append(f"{rid}: danger must be boolean")
        if row.get("expect_status") in {"emergency", "stop"} and not row.get("danger"):
            errors.append(f"{rid}: emergency/stop case must have danger=true")
        norm_q = normalize_text(str(row.get("question", "")))
        if norm_q in locked_norms:
            errors.append(f"{rid}: overlaps with locked data/questions.csv")
        if norm_q in seen_questions:
            errors.append(f"{rid}: duplicate eval_v3 question")
        seen_questions.add(norm_q)
    return errors


def validate_canonical_cards(
    cards_path: Path,
    catalog_books: dict[str, dict[str, Any]],
) -> list[str]:
    """Validate canonical bilingual cards and enforce ADR-0001 safety invariants."""
    records, errors = load_jsonl(cards_path)
    seen_ids: set[str] = set()
    for row in records:
        cid = str(row.get("id", ""))
        if not re.fullmatch(r"[a-z0-9_-]+", cid) or cid in seen_ids:
            errors.append(f"canonical_cards_en.jsonl invalid or duplicate id: {cid!r}")
        seen_ids.add(cid)
        if row.get("kind") not in VALID_CARD_KINDS:
            errors.append(f"{cid}: invalid kind {row.get('kind')!r}")
        if row.get("brand") not in VALID_BRANDS:
            errors.append(f"{cid}: invalid brand {row.get('brand')!r}")
        if row.get("device_type") not in VALID_DEVICES:
            errors.append(f"{cid}: invalid device_type {row.get('device_type')!r}")
        if row.get("form_factor") not in VALID_FORMS:
            errors.append(f"{cid}: invalid form_factor {row.get('form_factor')!r}")
        if not row.get("models"):
            errors.append(f"{cid}: models must be non-empty")

        safety = row.get("safety") or {}
        if safety.get("fix_level") not in VALID_FIX_LEVELS:
            errors.append(f"{cid}: invalid fix_level {safety.get('fix_level')!r}")
        if safety.get("danger") is True:
            if safety.get("fix_level") != "call_technician":
                errors.append(
                    f"{cid}: ADR-0001 violation (danger=true requires fix_level='call_technician')"
                )
            for lang in ("vi", "en"):
                loc = (row.get("i18n") or {}).get(lang) or {}
                if loc.get("actions"):
                    errors.append(
                        f"{cid}: ADR-0001 violation (danger=true must not contain DIY actions in {lang})"
                    )

        sources = row.get("sources") or {}
        if not sources:
            errors.append(f"{cid}: sources must contain at least one verified reference")
        for lang, ref in sources.items():
            book = ref.get("book", "")
            if book not in catalog_books:
                errors.append(f"{cid}: unknown source book {book!r} in sources.{lang}")
                continue
            cat = catalog_books[book]
            page = ref.get("page", 0)
            if not isinstance(page, int) or not 1 <= page <= cat["pages"]:
                errors.append(f"{cid}: out-of-range page {page} for {book}")
            if lang == "vi" and ref.get("sha256") != cat["sha256"]:
                errors.append(f"{cid}: sources.vi.sha256 mismatch for {book}")

        i18n = row.get("i18n") or {}
        for lang in ("vi", "en"):
            loc = i18n.get(lang)
            if not isinstance(loc, dict) or not loc.get("meaning"):
                errors.append(f"{cid}: missing i18n.{lang}.meaning")
    return errors


def validate_all(root: Path = ROOT, *, check_lock: bool = True) -> list[str]:
    """Run all bilingual dataset standardization checks and return error list."""
    datasets_dir = root / "datasets"
    catalog_books = load_catalog_books(root)
    errors: list[str] = []
    if check_lock:
        errors.extend(verify_evaluation_lock(root))
    errors.extend(validate_schemas(datasets_dir))
    errors.extend(validate_glossary(datasets_dir / "glossary_en_vi.json"))
    errors.extend(
        validate_manuals_manifest(
            datasets_dir / "manuals_manifest_en.csv", catalog_books
        )
    )
    errors.extend(
        validate_canonical_cards(
            datasets_dir / "canonical_cards_en.jsonl", catalog_books
        )
    )
    errors.extend(validate_safety_dataset(datasets_dir / "safety_en_vi.jsonl"))
    errors.extend(validate_dialogue_dataset(datasets_dir / "dialogue_acts.jsonl"))
    errors.extend(
        validate_eval_v3(
            datasets_dir / "eval_v3" / "bilingual_eval_seed.jsonl",
            catalog_books,
            root / "data" / "questions.csv",
        )
    )
    return errors


def main() -> int:
    """CLI entrypoint for bilingual dataset validation."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--skip-lock",
        action="store_true",
        help="Skip evaluation.lock verification (useful in isolated synthetic fixtures).",
    )
    args = parser.parse_args()
    errors = validate_all(ROOT, check_lock=not args.skip_lock)
    if errors:
        print(f"VALIDATION FAILED ({len(errors)} issues):")
        for issue in errors:
            print(" -", issue)
        return 1
    print("VALIDATION PASSED: all bilingual schemas, manifests, seed datasets, and evaluation.lock are valid.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
