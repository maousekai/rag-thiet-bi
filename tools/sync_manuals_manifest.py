"""Generate or refresh datasets/manuals_manifest_en.csv from verified VI catalogs."""

from __future__ import annotations

import csv
import json
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]

# Books whose verified Vietnamese PDF already bundles an English section.
EMBEDDED_EN_NOTES: dict[str, str] = {
    "panasonic": "Bilingual PDF (VI p.2-19; EN section in second half, audit page images)",
    "daikin": "Bilingual PDF (EN section in first half; VI starts p.38, audit page images)",
    "ewf8024d3wb": "Bilingual PDF (EN section in first half; VI starts p.38, audit page images)",
    "ewf9024p5wb": "Bilingual PDF (EN section in first half; VI starts p.40, audit page images)",
    "ewf1042r7sb": "Bilingual PDF (EN section in first half; VI starts p.42, audit page images)",
    "ewf1141r9sb": "Bilingual PDF (EN section in first half; VI starts p.50, audit page images)",
    "ewf9025bqwa": "Bilingual PDF (EN section in first half; VI starts p.35, audit page images)",
    "ewf9025dqwb": "Bilingual PDF (EN section in first half; VI guides start p.43, audit page images)",
    "wa10cg5745bdsv": "Bilingual EN_VN PDF (96 pages, audit EN page range)",
    "ww90t3040wwsv": "Bilingual EN_VN PDF (112 pages, audit EN page range)",
    "ww90tp44dshsv": "Bilingual EN_VI PDF (144 pages, audit EN page range)",
    "ww90tp54dshsv": "Bilingual EN_VN PDF (140 pages, audit EN page range)",
    "ww10dg6u34lesv": "Bilingual EN_VN PDF (136 pages, audit EN page range)",
    "csru9akh8": "Bilingual PDF (24 pages; VI p.2-11, EN second half, audit page images)",
    "csu9bkh8": "Bilingual PDF (24 pages; VI p.2-11, EN second half, audit page images)",
    "csu18bkh8": "Bilingual PDF (24 pages; VI p.2-11, EN second half, audit page images)",
    "csxu9bkh8": "Bilingual PDF (24 pages; VI p.2-11, EN second half, audit page images)",
    "ftkb25zvmv": "Bilingual PDF (68 pages; EN first half, VI starts p.42, audit page images)",
    "fthf25xvmv": "Bilingual PDF (68 pages; EN first half, VI starts p.42, audit page images)",
}

# Verified separate official English PDFs for books whose VI PDF is monolingual.
SEPARATE_EN_PDFS: dict[str, dict[str, str]] = {
    "samsung": {
        "url": "https://downloadcenter.samsung.com/content/UM/202305/20230515215054025/DC68-04154K-00_IB_WA5000C_BEST_EN_230405.pdf",
        "sha256": "738b44e4da726c853fb750d3bac6568d3abc01f4e2526ee67466784f5842cacd",
        "notes": "Official Samsung EN PDF (52 pages; candidate EN p.1-50, error p.47-49, audit page images)",
    },
    "wa12t5360bysv": {
        "url": "https://downloadcenter.samsung.com/content/UM/202007/20200729194319740/WA5000T_BEST_DC68-04151B-00_EN_290420.pdf",
        "sha256": "83797e0e53ffbad93e45b1518533c304bd47134f03397d5033b2da1c8c1a2b59",
        "notes": "Official Samsung EN PDF (48 pages; candidate EN p.2-45, error p.42-44, audit page images)",
    },
    "ewf9023p5wc": {
        "url": "https://www.electrolux.vn/globalassets/appliances/washing-machines/ewf9023p5wc/ewf9023p5wc-um-en.pdf",
        "sha256": "5064ecdf6b3f4baddc420950c51affd97567c06d72d7eba9a38c5035b655e0e4",
        "notes": "Official Electrolux EN PDF (39 pages; candidate EN p.14-38, error p.34-35, audit page images)",
    },
}

MANIFEST_COLUMNS = [
    "book",
    "source_collection",
    "brand",
    "device_type",
    "form_factor",
    "models",
    "vi_pages_total",
    "vi_sha256",
    "en_status",
    "en_pdf_url",
    "en_sha256",
    "en_first_page",
    "en_last_page",
    "en_error_pages",
    "en_verified",
    "notes",
]


def map_device_type(raw_device: str) -> str:
    """Convert legacy Vietnamese device label to canonical device_type enum."""
    return "washing_machine" if raw_device == "máy giặt" else "air_conditioner"


def map_form_factor(brand: str, raw_device: str, raw_form: str = "") -> str:
    """Resolve canonical form_factor enum from catalog metadata."""
    if raw_device != "máy giặt":
        return "wall_split"
    if raw_form == "front" or (not raw_form and brand == "Electrolux"):
        return "front_load"
    return "top_load"


def build_manifest_row(
    entry: dict[str, Any],
    existing: dict[str, str] | None = None,
) -> dict[str, str]:
    """Create one standardized manifest row while preserving verified EN audits."""
    book = entry["book"]
    is_embedded = book in EMBEDDED_EN_NOTES
    separate = SEPARATE_EN_PDFS.get(book)
    if is_embedded:
        en_status = "embedded_in_vi_pdf"
        en_pdf_url = entry["url"]
        en_sha256 = entry["sha256"]
        default_note = EMBEDDED_EN_NOTES[book]
    elif separate:
        en_status = "verified_en_pdf"
        en_pdf_url = separate["url"]
        en_sha256 = separate["sha256"]
        default_note = separate["notes"]
    else:
        en_status = "needs_en_pdf"
        en_pdf_url = ""
        en_sha256 = ""
        default_note = (
            f"VI-only PDF; fetch official EN manual for {entry['brand']} "
            f"({entry['models'].split()[0]}) and verify SHA-256"
        )
    row = {
        "book": book,
        "source_collection": entry["source_collection"],
        "brand": entry["brand"],
        "device_type": map_device_type(entry["device"]),
        "form_factor": map_form_factor(
            entry["brand"], entry["device"], entry.get("form", "")
        ),
        "models": entry["models"],
        "vi_pages_total": str(entry["pages"]),
        "vi_sha256": entry["sha256"],
        "en_status": en_status,
        "en_pdf_url": en_pdf_url,
        "en_sha256": en_sha256,
        "en_first_page": "",
        "en_last_page": "",
        "en_error_pages": "",
        "en_verified": "0",
        "notes": default_note,
    }
    if existing and existing.get("en_verified") == "1":
        for field in (
            "en_status",
            "en_pdf_url",
            "en_sha256",
            "en_first_page",
            "en_last_page",
            "en_error_pages",
            "en_verified",
            "notes",
        ):
            row[field] = existing.get(field, row[field])
    return row


def load_source_entries(root: Path = ROOT) -> list[dict[str, Any]]:
    """Load all 29 verified books from data/manifest.csv and src/library/extra_manuals.json."""
    entries: list[dict[str, Any]] = []
    manifest_csv = root / "data" / "manifest.csv"
    with manifest_csv.open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            entries.append({**row, "source_collection": "core_v1", "form": ""})

    extra_json = root / "src" / "library" / "extra_manuals.json"
    extra_data = json.loads(extra_json.read_text(encoding="utf-8"))
    for book in extra_data["books"]:
        entries.append(
            {
                "book": book["book"],
                "brand": book["brand"],
                "device": book["device"],
                "models": " ".join(book["models"]),
                "url": book["url"],
                "pages": book["pages"],
                "sha256": book["sha256"],
                "form": book.get("form", ""),
                "source_collection": "extra_v2",
            }
        )
    return entries


def sync_manifest(root: Path = ROOT) -> Path:
    """Write datasets/manuals_manifest_en.csv with UTF-8 LF formatting."""
    output_path = root / "datasets" / "manuals_manifest_en.csv"
    existing_by_book: dict[str, dict[str, str]] = {}
    if output_path.is_file():
        with output_path.open(encoding="utf-8", newline="") as handle:
            existing_by_book = {r["book"]: r for r in csv.DictReader(handle)}

    rows = [
        build_manifest_row(entry, existing_by_book.get(entry["book"]))
        for entry in load_source_entries(root)
    ]
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=MANIFEST_COLUMNS, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    return output_path


def main() -> int:
    """CLI entrypoint to generate or refresh the bilingual manuals manifest."""
    path = sync_manifest(ROOT)
    with path.open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    embedded = sum(1 for r in rows if r["en_status"] == "embedded_in_vi_pdf")
    needs_en = sum(1 for r in rows if r["en_status"] == "needs_en_pdf")
    verified = sum(1 for r in rows if r["en_verified"] == "1")
    print(
        f"Synced {len(rows)} manuals -> {path.relative_to(ROOT)} "
        f"(embedded={embedded}, needs_en={needs_en}, verified_en={verified})"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
