"""Audit English sections of bilingual OEM PDFs listed in datasets/manuals_manifest_en.csv.

Strictly honors project audit discipline (AGENTS.md):
- Keeps downloaded PDFs and rendered 200 DPI page PNGs in `work/` (outside Git).
- Verifies exact SHA-256 before scanning any PDF.
- Reports candidate `en_first_page`, `en_last_page`, and `en_error_pages` into
  `work/audit-en/audit_summary.json` for visual human verification.
- NEVER auto-marks `en_verified=1` in `datasets/manuals_manifest_en.csv`.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

from tools.validate_bilingual import ROOT, load_catalog_books

VI_ACCENT_RE = re.compile(
    r"[ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]",
    re.IGNORECASE,
)
EN_MANUAL_WORDS_RE = re.compile(
    r"\b(?:the|and|for|with|check|water|power|door|error|troubleshooting|"
    r"warning|caution|safety|operation|cleaning|maintenance|installation|"
    r"washing|machine|conditioner|remote|control|button|timer|filter)\b",
    re.IGNORECASE,
)
EN_TROUBLESHOOT_HEADING_RE = re.compile(
    r"\b(?:troubleshooting|error codes?|information codes?|self[\s-]?diagnosis|"
    r"fault diagnosis|check code|problem\s+possible cause)\b",
    re.IGNORECASE,
)


def score_page_language(text: str) -> str:
    """Classify a single PDF page text as 'en', 'vi', 'mixed', or 'empty'."""
    words = re.findall(r"[A-Za-zÀ-ỹ]+", text or "")
    if len(words) < 8:
        return "empty"
    vi_chars = len(VI_ACCENT_RE.findall(text))
    en_hits = len(EN_MANUAL_WORDS_RE.findall(text))
    vi_ratio = vi_chars / max(1, len(text))
    en_ratio = en_hits / max(1, len(words))
    if vi_ratio >= 0.025 and en_ratio < 0.14:
        return "vi"
    if en_ratio >= 0.12 and vi_ratio < 0.015:
        return "en"
    if vi_ratio >= 0.015 and en_ratio >= 0.12:
        return "mixed"
    return "en" if vi_chars < 4 and en_hits >= 3 else "vi"


def detect_en_page_range(page_texts: list[str]) -> tuple[int, int] | None:
    """Find the longest contiguous English section (1-indexed inclusive PDF pages).

    Tolerates isolated diagram/empty pages inside the English section so cover
    diagrams or illustration spreads do not split the English manual in half.
    """
    labels = [score_page_language(txt) for txt in page_texts]
    best_start = best_end = 0
    cur_start = cur_end = 0
    gap = 0
    for idx, label in enumerate(labels, 1):
        if label in {"en", "mixed"}:
            if cur_start == 0:
                cur_start = idx
            cur_end = idx
            gap = 0
        elif label == "empty" and cur_start > 0 and gap < 2:
            gap += 1
        else:
            if cur_start and (cur_end - cur_start) >= (best_end - best_start):
                best_start, best_end = cur_start, cur_end
            cur_start = cur_end = gap = 0
    if cur_start and (cur_end - cur_start) >= (best_end - best_start):
        best_start, best_end = cur_start, cur_end
    if best_start == 0 or (best_end - best_start + 1) < 2:
        return None
    return best_start, best_end


EN_IMAGE_CODE_TABLE_RE = re.compile(
    r"\(\s*error code\s*:|\b(?:possible failures|alarm code|possible cause|error code table|self[\s-]?diagnosis|how to retrieve error codes)\b",
    re.IGNORECASE,
)


def detect_en_error_pages(
    page_texts: list[str],
    en_range: tuple[int, int],
    known_codes: set[str],
) -> list[int]:
    """Identify candidate English troubleshooting/error-code pages (1-indexed)."""
    start, end = en_range
    candidates: list[int] = []
    for page_no in range(start, end + 1):
        txt = page_texts[page_no - 1]
        tokens = set(re.findall(r"(?<!\w)[A-Z0-9]{2,4}(?!\w)", txt.upper()))
        code_hits = len(tokens & known_codes)
        has_heading = bool(EN_TROUBLESHOOT_HEADING_RE.search(txt))
        has_image_table = bool(EN_IMAGE_CODE_TABLE_RE.search(txt))
        if code_hits >= 3 or (has_heading and (code_hits >= 1 or has_image_table)):
            candidates.append(page_no)
    return candidates


def load_manifest_rows(root: Path = ROOT) -> list[dict[str, str]]:
    """Read datasets/manuals_manifest_en.csv rows."""
    manifest_path = root / "datasets" / "manuals_manifest_en.csv"
    with manifest_path.open(encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle))


def load_book_codes(root: Path = ROOT) -> dict[str, set[str]]:
    """Collect verified error codes per book across core v1 and extra v2 catalogs."""
    codes_by_book: dict[str, set[str]] = {}
    with (root / "data" / "sources.csv").open(encoding="utf-8-sig", newline="") as handle:
        for row in csv.DictReader(handle):
            codes_by_book.setdefault(row["book"], set()).add(row["code"])
    extra = json.loads(
        (root / "src" / "library" / "extra_manuals.json").read_text(encoding="utf-8")
    )
    for book in extra["books"]:
        codes_by_book[book["book"]] = {c["code"] for c in book["codes"]}
    return codes_by_book


def fetch_verified_pdf(
    book: str,
    url: str,
    expected_sha256: str,
    pdf_dir: Path,
) -> Path:
    """Download an OEM PDF into work/pdfs/ and verify its exact SHA-256 digest."""
    pdf_dir.mkdir(parents=True, exist_ok=True)
    target = pdf_dir / f"{book}.pdf"
    if not target.is_file():
        req = Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NhaMinh-Audit/1.0"
            },
        )
        with urlopen(req, timeout=120) as response:
            content = response.read()
        if not content.startswith(b"%PDF"):
            raise ValueError(f"URL for {book} did not return a PDF document.")
        actual = hashlib.sha256(content).hexdigest()
        if actual != expected_sha256:
            raise ValueError(
                f"SHA-256 mismatch for {book}: expected {expected_sha256[:12]}, got {actual[:12]}."
            )
        target.write_bytes(content)
    actual_disk = hashlib.sha256(target.read_bytes()).hexdigest()
    if actual_disk != expected_sha256:
        raise ValueError(f"Local PDF SHA-256 mismatch for {target.name}.")
    return target


def audit_pdf_book(
    row: dict[str, str],
    known_codes: set[str],
    work_dir: Path,
    *,
    render_png: bool = True,
) -> dict[str, Any]:
    """Scan a verified PDF, detect EN bounds/error pages, and render audit PNGs."""
    try:
        import pymupdf  # type: ignore[import-not-found]
    except ImportError as exc:
        raise RuntimeError(
            "pymupdf is required to scan PDF files. Install requirements-test.txt first."
        ) from exc

    book = row["book"]
    pdf_path = fetch_verified_pdf(
        book, row["en_pdf_url"], row["en_sha256"], work_dir / "pdfs"
    )
    doc = pymupdf.open(pdf_path)
    try:
        page_texts = [page.get_text("text") for page in doc]
        en_range = detect_en_page_range(page_texts)
        error_pages = (
            detect_en_error_pages(page_texts, en_range, known_codes)
            if en_range
            else []
        )
        rendered: list[str] = []
        if render_png and error_pages:
            out_dir = work_dir / "audit-en" / book
            out_dir.mkdir(parents=True, exist_ok=True)
            for page_no in error_pages:
                pix = doc[page_no - 1].get_pixmap(dpi=200)
                png_path = out_dir / f"{book}-en-p{page_no}.png"
                pix.save(str(png_path))
                rendered.append(str(png_path))
    finally:
        doc.close()

    return {
        "book": book,
        "brand": row["brand"],
        "total_pages": len(page_texts),
        "en_first_page_candidate": en_range[0] if en_range else None,
        "en_last_page_candidate": en_range[1] if en_range else None,
        "en_error_pages_candidate": error_pages,
        "rendered_pngs": rendered,
        "en_verified": 0,
    }


def main() -> int:
    """CLI entrypoint to list status or audit embedded-EN OEM PDFs."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--list", action="store_true", help="List EN audit status of all 29 books.")
    parser.add_argument("--book", help="Audit a single book slug from manuals_manifest_en.csv.")
    parser.add_argument("--all-embedded", action="store_true", help="Audit all 20 embedded-EN PDFs.")
    parser.add_argument("--download-only", action="store_true", help="Only download and SHA-256 verify PDFs into work/pdfs/.")
    parser.add_argument("--no-png", action="store_true", help="Skip rendering 200 DPI audit PNGs.")
    args = parser.parse_args()

    rows = load_manifest_rows(ROOT)
    _ = load_catalog_books(ROOT)
    if args.list or (not args.book and not args.all_embedded):
        embedded = [r for r in rows if r["en_status"] == "embedded_in_vi_pdf"]
        needs = [r for r in rows if r["en_status"] == "needs_en_pdf"]
        verified = [r for r in rows if r["en_verified"] == "1"]
        print(
            f"Manuals EN Audit Status: total={len(rows)} "
            f"embedded_en={len(embedded)} needs_en_pdf={len(needs)} verified_en={len(verified)}"
        )
        print("Embedded EN books:", ", ".join(r["book"] for r in embedded))
        print("Needs EN PDF:", ", ".join(r["book"] for r in needs))
        return 0

    codes_by_book = load_book_codes(ROOT)
    targets = (
        [r for r in rows if r["en_status"] == "embedded_in_vi_pdf"]
        if args.all_embedded
        else [r for r in rows if r["book"] == args.book]
    )
    if not targets:
        print(f"No matching manifest row found for book={args.book!r}.")
        return 1

    work_dir = ROOT / "work"
    if args.download_only:
        downloaded = 0
        for row in targets:
            if not row["en_pdf_url"] or not row["en_sha256"]:
                continue
            try:
                path = fetch_verified_pdf(
                    row["book"], row["en_pdf_url"], row["en_sha256"], work_dir / "pdfs"
                )
                print(f"Verified PDF: {path.name}")
                downloaded += 1
            except Exception as exc:
                print(f"FAILED {row['book']}: {exc}")
        print(f"Downloaded & verified {downloaded}/{len(targets)} PDFs.")
        return 0 if downloaded else 1

    summary: list[dict[str, Any]] = []
    for row in targets:
        if not row["en_pdf_url"] or not row["en_sha256"]:
            print(f"Skipping {row['book']}: missing en_pdf_url or en_sha256.")
            continue
        if not (work_dir / "pdfs" / f"{row['book']}.pdf").is_file():
            print(f"Skipping {row['book']}: PDF not yet downloaded into work/pdfs/.")
            continue
        result = audit_pdf_book(
            row,
            codes_by_book.get(row["book"], set()),
            work_dir,
            render_png=not args.no_png,
        )
        summary.append(result)
        print(
            f"Audited {result['book']}: EN pages {result['en_first_page_candidate']}-"
            f"{result['en_last_page_candidate']} | error pages {result['en_error_pages_candidate']}"
        )

    out_json = work_dir / "audit-en" / "audit_summary.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Saved audit candidates (en_verified remains 0) -> {out_json}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
