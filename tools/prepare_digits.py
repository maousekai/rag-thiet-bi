"""Chuẩn bị hộp số LED/LCD từ các bản Kaggle được phép dùng cục bộ.

Chạy tại gốc dự án, với --download để lấy những ZIP còn thiếu. Khi có sẵn
các tệp, việc đối chiếu SHA-256 và đọc nhãn chạy hoàn toàn ngoại tuyến.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import math
import re
import urllib.request
import zipfile
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

API = "https://www.kaggle.com/api/v1/datasets"
COLUMNS = [
    "id",
    "source_id",
    "split",
    "file",
    "label",
    "x1",
    "y1",
    "x2",
    "y2",
    "sha256",
    "polarity",
]
NAMES = "0123456789"


@dataclass(frozen=True)
class Dataset:
    ref: str
    license: str
    archive: str
    sha: str
    names: tuple[str, ...]
    polarity: str
    width: int
    count: int


SETS = {
    "price": Dataset(
        "loclaurote/seven-segment-display-dataset-yolov5",
        "CC0: Public Domain",
        "yolo.zip",
        "a95114a554e9f321aee4818ff8af57bdcab8c355653a5a7c040aca20cef5c0e8",
        (*"0123456", "66", *"789"),
        "dark",
        416,
        1657,
    ),
    "quad": Dataset(
        "cramatsu/7-segment-display-yolov8",
        "MIT",
        "segment8.zip",
        "8c701163b7b0cb97113495960abcf959cb100fd0c56cd7a8d6af446180aca48a",
        tuple(NAMES),
        "bright",
        640,
        670,
    ),
    "pump": Dataset(
        "rdtanx/7-segment-display-yolov11",
        "MIT",
        "segment11.zip",
        "32d42a634660136fca2cb14364962b0c2101ab6449be50c11ea69dd35206eaca",
        (".", *NAMES),
        "dark",
        640,
        2308,
    ),
}


def verify(path: Path, expected: str) -> None:
    with path.open("rb") as raw:
        if hashlib.file_digest(raw, "sha256").hexdigest() != expected:
            raise ValueError(f"Sai mã băm {path.name}. Chưa giải nén.")


def download(dataset: Dataset, output: Path) -> None:
    """Chỉ lấy v1 công khai nếu thông tin giấy phép còn khớp."""
    with urllib.request.urlopen(f"{API}/view/{dataset.ref}", timeout=30) as response:
        meta = json.load(response)
    if (meta["ref"], meta["currentVersionNumber"], meta["licenseName"]) != (
        dataset.ref,
        1,
        dataset.license,
    ):
        raise ValueError(f"Đã đổi nguồn hoặc giấy phép {dataset.ref}")
    temp = output.with_suffix(".zip.part")
    url = f"{API}/download/{dataset.ref}?datasetVersionNumber=1"
    with urllib.request.urlopen(url, timeout=90) as response, temp.open("wb") as fh:
        while chunk := response.read(256 * 1024):
            if fh.tell() + len(chunk) > 120_000_000:
                raise ValueError("ZIP vượt giới hạn dung lượng")
            fh.write(chunk)
    verify(temp, dataset.sha)
    temp.replace(output)


def numbers(src: Dataset, raw: bytes) -> list[tuple[str, int, int, int, int]]:
    """Đổi tọa độ YOLO sang [x1, y1, x2, y2) theo pixel của tệp đã tải."""
    boxes = []
    for line in raw.decode("utf-8").splitlines():
        cls, *coords = line.split()
        if not cls.isdecimal() or int(cls) >= len(src.names):
            raise ValueError("Mã lớp YOLO chưa biết")
        x, y, w, h = (float(v) * src.width for v in coords)
        if not (
            0 <= x <= src.width
            and 0 <= y <= src.width
            and 0 < w <= src.width
            and 0 < h <= src.width
        ):
            raise ValueError("Tọa độ YOLO không hợp lệ")
        x1, y1 = max(0, math.floor(x - w / 2)), max(0, math.floor(y - h / 2))
        x2, y2 = (
            min(src.width, math.ceil(x + w / 2)),
            min(src.width, math.ceil(y + h / 2)),
        )
        boxes.append((src.names[int(cls)], x1, y1, x2, y2))
    return sorted(boxes, key=lambda box: box[1] + box[3])


def collect(key: str, root: Path, fetch: bool):
    ds = SETS[key]
    path = root / ds.archive
    if not path.exists() and fetch:
        download(ds, path)
    verify(path, ds.sha)
    stats = Counter()
    sources = set()
    kept = set()
    signatures = {}
    records = []
    with zipfile.ZipFile(path) as z:
        files = sorted(name for name in z.namelist() if name.endswith(".jpg"))
        if len(files) != ds.count or len(set(files)) != len(files):
            raise ValueError(f"Danh sách tệp thay đổi trong {key}")
        for index, member in enumerate(files):
            split, _, filename = member.split("/")[-3:]
            if split not in ("train", "valid", "test"):
                raise ValueError("Chưa rõ cách tách tập")
            stem = re.split(r"_(?:jpg|jpeg|png)\.rf\.", filename, flags=re.IGNORECASE)
            if len(stem) != 2:
                raise ValueError(f"Không xác định được ảnh gốc {member}")
            source_id = key + "_" + stem[0].casefold()
            sources.add(source_id)
            label_path = member.replace("/images/", "/labels/")[:-4] + ".txt"
            boxes = numbers(ds, z.read(label_path))
            stats["boxes_seen"] += len(boxes)
            # Chỉ giữ nhóm màn hình bơm. Nhóm công tơ có thể kèm mã thiết bị.
            if key == "pump" and not re.fullmatch(r"[a-f0-9]{40}", stem[0]):
                stats["outside_pump_series"] += 1
                continue
            if not boxes:
                stats["unlabelled"] += 1
                continue
            if key == "quad":
                # Chỉ tin bốn hộp đã được đối chiếu với tên ảnh do tác giả đặt.
                text = "".join(box[0] for box in boxes)
                if len(text) != 4 or stem[0].replace("_", "") != text:
                    stats["quad_mismatch"] += 1
                    continue
            data = z.read(member)
            sha = hashlib.sha256(data).hexdigest()
            if sha in signatures:
                if signatures[sha] != (source_id, split):
                    raise ValueError(
                        f"Cùng ảnh có nguồn hoặc tập khác nhau trong {key}"
                    )
                stats["duplicate"] += 1
                continue
            signatures[sha] = (source_id, split)
            with Image.open(io.BytesIO(data)) as picture:
                if picture.size != (ds.width, ds.width) or picture.format != "JPEG":
                    raise ValueError("Kích thước hoặc định dạng ảnh thay đổi")
                picture.load()
            file = Path("images") / key / f"{index:05}.jpg"
            target = root / file
            group = []
            for pos, (digit, x1, y1, x2, y2) in enumerate(boxes):
                if len(digit) != 1 or digit not in NAMES:
                    stats["non_digit"] += 1
                    continue
                if x2 - x1 < 5 or y2 - y1 < 10:
                    stats["tiny"] += 1
                    continue
                uid = f"{key}_{index:05}_{pos:02}"
                group.append(
                    [
                        uid,
                        source_id,
                        split,
                        file.as_posix(),
                        digit,
                        x1,
                        y1,
                        x2,
                        y2,
                        sha,
                        ds.polarity,
                    ]
                )
            if group:
                target.parent.mkdir(exist_ok=True, parents=True)
                if target.exists():
                    verify(target, sha)
                else:
                    target.write_bytes(data)
                kept.add(source_id)
                stats["files_kept"] += 1
                stats["digits_" + split] += len(group)
                records.extend(group)
    stats.update(
        {
            "files_seen": ds.count,
            "sources_seen": len(sources),
            "sources_kept": len(kept),
        }
    )
    return records, dict(stats)


def prepare(
    root: Path, keys: list[str], fetch: bool, filename: str = "digits.csv"
) -> None:
    root.mkdir(exist_ok=True, parents=True)
    seen = {}
    rows = []
    summary = {}
    for key in keys:
        records, counts = collect(key, root, fetch)
        for row in records:
            for tag in (row[1], row[9]):
                if seen.setdefault(tag, row[2]) != row[2]:
                    raise ValueError(f"Rò ảnh giữa hai tập của {key}")
        summary[key] = counts
        rows.extend(records)
    if len({r[0] for r in rows}) != len(rows):
        raise ValueError("Trùng ID hộp")
    dest = root / filename
    temp = dest.with_suffix(".tmp")
    with temp.open("w", encoding="utf-8", newline="") as fp:
        writer = csv.writer(fp, lineterminator="\n")
        writer.writerow(COLUMNS)
        writer.writerows(rows)
    temp.replace(dest)
    print(json.dumps(summary, indent=2))
    print(
        f"{len(rows)} hộp số. SHA-256 {hashlib.sha256(dest.read_bytes()).hexdigest()}"
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", default=Path("work/led-sources"), type=Path)
    cli.add_argument("--download", action="store_true")
    args = cli.parse_args()
    prepare(args.root, list(SETS), args.download)
