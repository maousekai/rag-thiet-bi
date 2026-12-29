"""Download public bilingual raw datasets into work/raw/ (kept strictly outside Git)."""

from __future__ import annotations

import argparse
from pathlib import Path
from urllib.request import Request, urlopen

ROOT = Path(__file__).resolve().parents[1]
RAW_DIR = ROOT / "work" / "raw"

SOURCES: dict[str, tuple[str, str]] = {
    "myfixit": (
        "https://raw.githubusercontent.com/rub-ksv/MyFixit-Dataset/master/jsons/Appliance.json",
        "myfixit_appliance.jsonl",
    ),
    "cpsc-washer": (
        "https://www.saferproducts.gov/RestWebServices/Recall?format=json&ProductName=washing%20machine",
        "cpsc_recalls_washer.json",
    ),
    "cpsc-ac": (
        "https://www.saferproducts.gov/RestWebServices/Recall?format=json&ProductName=air%20conditioner",
        "cpsc_recalls_ac.json",
    ),
    "amazon-reviews-sample": (
        "https://huggingface.co/datasets/McAuley-Lab/Amazon-Reviews-2023/resolve/main/raw/review_categories/Appliances.jsonl",
        "amazon_appliances_sample.jsonl",
    ),
}


def download_source(name: str, out_dir: Path = RAW_DIR, *, sample_bytes: int = 5_000_000) -> Path:
    """Download one named public dataset (or streaming JSONL prefix sample) into work/raw/."""
    url, filename = SOURCES[name]
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / filename
    req = Request(url, headers={"User-Agent": "NhaMinh-DatasetSync/1.0"})
    if name == "amazon-reviews-sample":
        chunks: list[bytes] = []
        downloaded = 0
        with urlopen(req, timeout=120) as resp:
            while downloaded < sample_bytes:
                block = resp.read(65536)
                if not block:
                    break
                downloaded += len(block)
                chunks.append(block)
        text = b"".join(chunks).decode("utf-8", errors="ignore")
        lines = text.splitlines()[:-1]
        target.write_text("\n".join(lines) + "\n", encoding="utf-8")
        return target
    with urlopen(req, timeout=120) as resp:
        data = resp.read()
    target.write_bytes(data)
    return target


def main() -> int:
    """CLI entrypoint to fetch one or all public raw sources."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--source",
        choices=[*SOURCES.keys(), "all"],
        required=True,
    )
    args = parser.parse_args()
    targets = list(SOURCES) if args.source == "all" else [args.source]
    failed = 0
    for name in targets:
        try:
            path = download_source(name)
            print(f"Downloaded {name} -> {path.relative_to(ROOT)} ({path.stat().st_size:,} bytes)")
        except Exception as exc:
            print(f"FAILED {name}: {exc}")
            failed += 1
    return 1 if failed == len(targets) else 0


if __name__ == "__main__":
    raise SystemExit(main())
