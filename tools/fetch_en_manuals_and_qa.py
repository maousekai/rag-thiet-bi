"""Discover & download Amazon-QA mirror (HuggingFace) and remaining 10 EN OEM PDFs.

Uses only documented public endpoints (HuggingFace Hub API + official Samsung,
LG, and Electrolux support pages). Stops cleanly on any HTTP error or non-PDF.
"""

from __future__ import annotations

import argparse
import gzip
import hashlib
import json
import re
import zlib
from pathlib import Path
from typing import Any
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
PDF_DIR = ROOT / "work" / "pdfs"
RAW_DIR = ROOT / "work" / "raw"
HEADERS = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) NhaMinh-Sync/1.0"}


def fetch_bytes(url: str, *, max_bytes: int | None = None, timeout: int = 30) -> bytes:
    """Fetch full or bounded bytes from a public HTTP/HTTPS URL."""
    req = Request(url, headers=HEADERS)
    with urlopen(req, timeout=timeout) as resp:
        if max_bytes is None:
            return resp.read()
        chunks: list[bytes] = []
        total = 0
        while total < max_bytes:
            blk = resp.read(65536)
            if not blk:
                break
            total += len(blk)
            chunks.append(blk)
        return b"".join(chunks)


def probe_hf_amazon_qa() -> dict[str, Any]:
    """Inspect HuggingFace Hub file trees for Amazon-QA mirrors."""
    out: dict[str, Any] = {}
    for repo in ("embedding-data/Amazon-QA", "sentence-transformers/amazon-qa"):
        api = f"https://huggingface.co/api/datasets/{repo}/tree/main"
        try:
            items = json.loads(fetch_bytes(api, timeout=20).decode("utf-8"))
            out[repo] = [
                {"path": it.get("path"), "size": it.get("size")}
                for it in items
                if isinstance(it, dict)
            ]
        except Exception as exc:
            out[repo] = {"error": str(exc)}
    return out


def stream_filter_hf_amazon_qa(max_compressed_mb: int = 80) -> tuple[Path, int, int]:
    """Stream embedding-data/Amazon-QA and retain only 5-brand washer/AC Q&A pairs."""
    url = "https://huggingface.co/datasets/embedding-data/Amazon-QA/resolve/main/amazon-qa.jsonl.gz"
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    target = RAW_DIR / "amazon_qa_5brands.jsonl"
    brand_re = re.compile(r"\b(?:samsung|lg|electrolux|panasonic|daikin)\b", re.IGNORECASE)
    device_re = re.compile(
        r"\b(?:washing machine|front[\s-]?load|top[\s-]?load|washer|air conditioner|mini[\s-]?split|ac unit|a/c)\b",
        re.IGNORECASE,
    )
    noise_re = re.compile(
        r"\b(?:socks|mattress|pillow|sheet|shirt|toy|dog|cat|dress|jeans|blanket|towel|shoe|phone|galaxy|tv|television|soundbar|laptop|monitor|earbud|microwave|fridge|refrigerator|dishwasher|vacuum)\b",
        re.IGNORECASE,
    )
    decompressor = zlib.decompressobj(16 + zlib.MAX_WBITS)
    req = Request(url, headers=HEADERS)
    buf = ""
    total_scanned = 0
    matched: list[str] = []
    seen_q: set[str] = set()
    downloaded = 0
    limit_bytes = max_compressed_mb * 1_000_000

    with urlopen(req, timeout=180) as resp:
        while downloaded < limit_bytes:
            block = resp.read(131072)
            if not block:
                break
            downloaded += len(block)
            buf += decompressor.decompress(block).decode("utf-8", errors="ignore")
            parts = buf.split("\n")
            buf = parts.pop()
            for line in parts:
                if not line.strip():
                    continue
                total_scanned += 1
                if not (brand_re.search(line) and device_re.search(line)):
                    continue
                try:
                    obj = json.loads(line)
                except json.JSONDecodeError:
                    continue
                q = " ".join(str(obj.get("query", "")).split())
                if len(q) < 12 or noise_re.search(q) or q.lower() in seen_q:
                    continue
                if brand_re.search(q) and device_re.search(q):
                    seen_q.add(q.lower())
                    matched.append(
                        json.dumps(
                            {"question": q, "answers": obj.get("pos", [])[:2]},
                            ensure_ascii=False,
                        )
                    )
    target.write_text("\n".join(matched) + ("\n" if matched else ""), encoding="utf-8")
    return target, total_scanned, len(matched)


def probe_oem_pages() -> dict[str, list[str]]:
    """Query official Samsung, LG, and Electrolux support pages for direct EN PDF URLs."""
    pages = {
        "samsung_wa14": [
            "https://www.samsung.com/sg/support/model/WA14CG5886BVSP/",
            "https://www.samsung.com/my/support/model/WA14CG5886BVFQ/",
        ],
        "samsung_wa12": [
            "https://www.samsung.com/ph/support/model/WA12T5360BV/TC/",
            "https://www.samsung.com/sg/support/model/WA12T5360BV/SP/",
            "https://www.samsung.com/vn/support/model/WA12T5360BY/SV/",
        ],
        "lg_t25": [
            "https://www.lg.com/vn/support/product-support/lg-T2512VBTB",
            "https://www.lg.com/my/support/product-support/lg-T2512VBTB",
        ],
        "lg_t23": [
            "https://www.lg.com/vn/support/product-support/lg-T2313VSAB",
            "https://www.lg.com/my/support/product-support/lg-T2313VSAB",
        ],
        "lg_fv1410": [
            "https://www.lg.com/vn/support/product-support/lg-FV1410S4P",
            "https://www.lg.com/sg/support/product-support/lg-FV1410S4P",
        ],
        "lg_fv1409": [
            "https://www.lg.com/my/support/product-support/lg-FV1409S4W",
            "https://www.lg.com/sg/support/product-support/lg-FV1409S4W",
        ],
        "lg_fv1408": [
            "https://www.lg.com/vn/support/product-support/lg-FV1408G4W",
            "https://www.lg.com/sg/support/product-support/lg-FV1408G4W",
        ],
        "elux_8025": [
            "https://www.electrolux.com.sg/appliances/washing-machines/ewf8025dgwa/",
            "https://www.electrolux.com.my/appliances/washing-machines/ewf8025dgwa/",
        ],
        "elux_9023": [
            "https://www.electrolux.com.sg/appliances/washing-machines/ewf9023p5wc/",
            "https://www.electrolux.com.my/appliances/washing-machines/ewf9023p5wc/",
        ],
        "elux_1142": [
            "https://www.electrolux.com.sg/appliances/washing-machines/ewf1142r9sc/",
            "https://www.electrolux.com.my/appliances/washing-machines/ewf1142r9sc/",
        ],
    }
    pdf_re = re.compile(
        r"https?://[^\s\"'<>\\]+(?:\.pdf|gscs-b2c\.lge\.com/(?:open/)?downloadFile\?fileId=[A-Za-z0-9_-]+)",
        re.IGNORECASE,
    )
    found: dict[str, list[str]] = {}
    for key, urls in pages.items():
        hits: list[str] = []
        for url in urls:
            try:
                html = fetch_bytes(url, max_bytes=600_000, timeout=15).decode(
                    "utf-8", errors="ignore"
                )
                for m in pdf_re.findall(html):
                    if m not in hits:
                        hits.append(m)
            except Exception as exc:
                hits.append(f"ERR({url}): {type(exc).__name__}: {exc}")
        found[key] = hits
    return found


def download_verified_en_pdf(book: str, url: str) -> dict[str, Any]:
    """Download one EN PDF into work/pdfs/<book>_en.pdf and compute its SHA-256."""
    PDF_DIR.mkdir(parents=True, exist_ok=True)
    data = fetch_bytes(url, timeout=60)
    if not data.startswith(b"%PDF"):
        raise ValueError(f"Not a PDF response for {book}: {url}")
    sha = hashlib.sha256(data).hexdigest()
    target = PDF_DIR / f"{book}_en.pdf"
    target.write_bytes(data)
    return {"book": book, "url": url, "sha256": sha, "bytes": len(data), "file": str(target)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--action",
        choices=["probe-hf", "fetch-hf-qa", "probe-oem"],
        required=True,
    )
    args = parser.parse_args()
    if args.action == "probe-hf":
        print(json.dumps(probe_hf_amazon_qa(), indent=2))
        return 0
    if args.action == "fetch-hf-qa":
        p, scanned, kept = stream_filter_hf_amazon_qa()
        print(f"Scanned {scanned:,} Amazon-QA pairs -> kept {kept} 5-brand washer/AC questions in {p}")
        return 0
    print(json.dumps(probe_oem_pages(), indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
