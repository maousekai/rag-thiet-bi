"""Tái tạo hoặc kiểm tra ảnh toàn cảnh thiết bị từ danh mục đã duyệt riêng từng ảnh."""

import argparse
import csv
import hashlib
import io
import re
import time
from collections import Counter
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath
from urllib.parse import urlsplit

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]


@dataclass(frozen=True)
class Source:
    name: str
    folder: str
    digest: str
    labels: frozenset[str]
    panels: bool = False

    @property
    def manifest(self):
        return ROOT / "docs" / self.name

    @property
    def root(self):
        return ROOT / "work" / "led-sources" / self.folder


APPLIANCES = Source(
    "appliances.csv",
    "appliances",
    "cdfe6208bd3688c0f338559ffad6447974b7ff694910858e1040846aa5e1a5f4",
    frozenset(("washer_front", "washer_top", "ac_wall", "ac_remote", "other")),
)
LICENSES = {
    "CC0": "https://creativecommons.org/publicdomain/zero/1.0",
    **{
        f"CC BY {v}": f"https://creativecommons.org/licenses/by/{v}"
        for v in ("2.0", "2.5", "3.0", "4.0")
    },
}
MAX_BYTES = 1_500_000


def require(ok, message):
    if not ok:
        raise ValueError(message)


def sha256(blob):
    return hashlib.sha256(blob).hexdigest()


def clean_jpeg(blob):
    """Bỏ APP1 đến APP13, APP15 và COM trước phần ảnh, giữ nguyên mã hóa JPEG."""
    require(blob[:2] == b"\xff\xd8", "Thiếu dấu mở JPEG")
    output = bytearray(blob[:2])
    pos = 2
    while pos + 4 <= len(blob):
        require(blob[pos] == 255, "Khối JPEG không hợp lệ")
        # Một số máy ảnh thêm nhiều byte FF ngay trước dấu phân cách.
        if blob[pos + 1] == 255:
            pos += 1
            continue
        tag = blob[pos + 1]
        if tag == 218:
            return bytes(output) + blob[pos:]
        size = int.from_bytes(blob[pos + 2 : pos + 4], "big")
        end = pos + 2 + size
        require(size >= 2 and end <= len(blob), "Độ dài khối JPEG không hợp lệ")
        if not (225 <= tag <= 237 or tag in (239, 254)):
            output += blob[pos:end]
        pos = end
    raise ValueError("Thiếu dữ liệu ảnh JPEG")


def phash(image):
    """Dùng 64 hệ số tần số thấp của biến đổi cosin rời rạc."""
    x = np.arange(32)
    kernel = np.cos(np.pi * (2 * x + 1) * x[:8, None] / 64)
    thumb = image.convert("L").resize((32, 32), Image.Resampling.LANCZOS)
    values = kernel @ np.array(thumb, dtype=float) @ kernel.T
    return np.packbits(values > np.median(values)).tobytes().hex()


def checked_path(path, base):
    """Kiểm tra cả đường dẫn khai báo và từng thành phần trước khi truy cập."""
    path = Path(path).absolute()
    require(
        path != base and path.is_relative_to(base) and ".." not in path.parts,
        f"Đường dẫn nằm ngoài {base}",
    )
    current = ROOT
    for part in path.relative_to(ROOT).parts:
        require(
            ":" not in part
            and not part.endswith((" ", "."))
            and not PureWindowsPath(part).is_reserved(),
            "Tên tệp không hợp lệ",
        )
        current /= part
        require(
            not current.is_symlink() and not current.is_junction(),
            f"Không dùng đường dẫn qua liên kết {current}",
        )
    require(path.resolve() == path, "Đường dẫn đã chuyển hướng")
    return path


def read_file(path):
    require(
        path.is_file() and path.stat().st_nlink == 1,
        f"Thiếu tệp thường hoặc có liên kết {path}",
    )
    with path.open("rb") as f:
        data = f.read(MAX_BYTES + 1)
    require(len(data) <= MAX_BYTES, f"Tệp quá lớn {path}")
    return data


def canonical(data):
    """Chấp nhận cùng nội dung CSV trên cả Windows và Linux."""
    return data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")


def load_catalog(source, path):
    # Phân tích chính các byte đã xác minh, không mở lại danh mục lần thứ hai.
    manifest = checked_path(path, ROOT / "docs")
    data = canonical(read_file(manifest))
    require(sha256(data) == source.digest, f"Danh mục khác bản đã duyệt {source.name}")
    rows = list(csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline="")))
    require(rows, "Danh mục rỗng")
    seen = {
        k: set()
        for k in (
            "file",
            "ref",
            "source_url",
            "download_url",
            "sha256",
            "download_sha256",
            "flickr_id",
        )
    }
    for line, row in enumerate(rows, 2):
        prefix = f"Dòng {line}"
        require(
            re.fullmatch(r"images/(wm|fl)[0-9]+\.jpg", row["file"]),
            prefix + " sai tên tệp",
        )
        require(row["label"] in source.labels, prefix + " sai nhãn")
        if source.panels:
            require(
                row["split"] == "dev" and row["subtype"].strip(),
                prefix + " sai nhóm phát triển",
            )
        require(
            re.fullmatch(r"[FM][0-9]+-[0-9]+", row["ref"]), prefix + " sai mã duyệt"
        )
        require(
            re.fullmatch("[0-9a-f]{16}", row["phash"]), prefix + " sai mã băm cảm nhận"
        )
        require(
            row["title"].strip() and row["attribution"].strip(),
            prefix + " thiếu ghi công",
        )
        require(row["license"] in LICENSES, prefix + " sai giấy phép")
        license_url = row["license_url"].removesuffix("/deed.en").rstrip("/")
        require(
            license_url == LICENSES[row["license"]], prefix + " sai liên kết giấy phép"
        )
        commons = row["file"].startswith("images/wm")
        provider = "Wikimedia Commons" if commons else "Flickr"
        require(row["provider"] == provider, prefix + " sai nguồn")
        host = "commons.wikimedia.org" if commons else "www.flickr.com"
        servers = (
            {"thumb.wikimedia.org", "upload.wikimedia.org"}
            if commons
            else {"live.staticflickr.com"}
        )
        page = urlsplit(row["source_url"])
        url = urlsplit(row["download_url"])
        require(
            page.scheme == "https" and page.netloc == host, prefix + " sai trang nguồn"
        )
        require(
            url.scheme == "https" and url.netloc in servers, prefix + " sai máy chủ ảnh"
        )
        if not commons:
            fid = Path(row["file"]).stem[2:]
            require(
                row["flickr_id"] == fid
                and page.path.strip("/").split("/")[-1] == fid
                and url.path.split("/")[-1].startswith(fid + "_"),
                prefix + " sai mã Flickr",
            )
        for key in ("sha256", "download_sha256"):
            require(re.fullmatch("[0-9a-f]{64}", row[key]), prefix + " sai SHA-256")
        for key, history in seen.items():
            if key == "flickr_id" and not row[key]:
                continue
            require(row[key] not in history, prefix + " trùng " + key)
            history.add(row[key])
    return data, rows


def catalog(manifest):
    return load_catalog(APPLIANCES, manifest)[1]


def verify(row, blob):
    name = row["file"]
    require(sha256(blob) == row["sha256"], name + " sai SHA-256 ảnh sạch")
    require(clean_jpeg(blob) == blob, name + " còn khối siêu dữ liệu")
    with Image.open(io.BytesIO(blob)) as im:
        require(
            im.format == "JPEG" and not im.getexif(),
            name + " sai loại ảnh hoặc còn EXIF",
        )
        require(
            im.size == (int(row["width"]), int(row["height"])), name + " sai kích thước"
        )
        im.load()
        require(phash(im) == row["phash"], name + " sai mã băm cảm nhận")


def prepare(row, raw):
    """Đối chiếu bản tải, bỏ siêu dữ liệu và cắt khi có khung đã duyệt."""
    name = row["file"]
    require(sha256(raw) == row["download_sha256"], name + " bản tải đã thay đổi")
    cleaned = clean_jpeg(raw)
    with (
        Image.open(io.BytesIO(raw)) as before,
        Image.open(io.BytesIO(cleaned)) as after,
    ):
        require(before.getexif().get(274, 1) == 1, name + " ảnh cần đổi hướng")
        require(
            before.tobytes() == after.tobytes(),
            name + " điểm ảnh đổi khi bỏ siêu dữ liệu",
        )
        if row.get("crop_xyxy"):
            x1, y1, x2, y2 = map(int, row["crop_xyxy"].split())
            require(
                0 <= x1 < x2 <= after.width and 0 <= y1 < y2 <= after.height,
                name + " khung cắt ngoài ảnh",
            )
            part = io.BytesIO()
            after.crop((x1, y1, x2, y2)).convert("RGB").save(
                part, format="JPEG", quality=96, subsampling=0, optimize=False
            )
            cleaned = part.getvalue()
    verify(row, cleaned)
    return cleaned


def acquire(row):
    """Không ghi bản gốc có thể chứa GPS ra đĩa. Dừng khi máy chủ từ chối."""
    import requests

    headers = {
        "User-Agent": "NhaMinh/1.0 (educational appliance classification, licensed images)"
    }
    with requests.get(
        row["download_url"],
        stream=True,
        allow_redirects=False,
        headers=headers,
        timeout=(10, 30),
    ) as response:
        if response.status_code != 200:
            delay = response.headers.get("Retry-After", "theo hướng dẫn máy chủ")
            raise RuntimeError(
                f"HTTP {response.status_code} cho {row['file']}. Thử lại sau {delay}."
            )
        require(
            response.headers.get("Content-Type", "").startswith("image/jpeg"),
            "Sai loại nội dung",
        )
        raw = bytearray()
        for block in response.iter_content(65536):
            raw += block
            require(len(raw) <= MAX_BYTES, "Ảnh vượt kích thước đã duyệt")
    return prepare(row, bytes(raw))


def options(source, description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument(
        "--manifest",
        type=Path,
        default=source.manifest,
        help=f"Danh mục đã duyệt dưới docs, mặc định docs/{source.name}",
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=source.root,
        help=f"Thư mục ảnh dưới work/led-sources, mặc định {source.folder}",
    )
    parser.add_argument(
        "--fetch",
        action="store_true",
        help="Tải đúng các ảnh còn thiếu và lưu danh mục cạnh thư mục images",
    )
    return parser


def image_path(root, name):
    require(re.fullmatch(r"images/(wm|fl)[0-9]+\.jpg", name), "Tên ảnh không hợp lệ")
    return checked_path(root / name, root / "images")


def process(source, root, data, rows, fetch=False):
    """Mặc định chỉ đọc. Chỉ tạo tệp còn thiếu khi người dùng chọn tải."""
    root = checked_path(root, ROOT / "work" / "led-sources")
    images = checked_path(root / "images", root)
    local_csv = checked_path(root / source.name, root)
    if local_csv.exists():
        require(
            canonical(read_file(local_csv)) == data, "Danh mục cục bộ khác bản đã duyệt"
        )
    declared = {Path(row["file"]).name for row in rows}
    if images.exists():
        require(
            images.is_dir() and all(p.name in declared for p in images.iterdir()),
            "Thư mục images có mục ngoài danh mục",
        )
    # Kiểm tra mọi đường dẫn trước khi cho phép tải hoặc ghi tệp.
    for row in rows:
        file = image_path(root, row["file"])
        if file.exists():
            verify(row, read_file(file))
        else:
            require(fetch, f"Thiếu ảnh {file.name}. Dùng --fetch nếu cần tải lại.")
    smallest = 64
    previous = {}
    for row in rows:
        value = int(row["phash"], 16)
        for name, other in previous.items():
            distance = (value ^ other).bit_count()
            smallest = min(smallest, distance)
            require(
                distance > 10,
                f"Cần xem lại hai ảnh {row['ref']}, {name}, khoảng cách {distance}",
            )
        previous[row["ref"]] = value
    if fetch:
        import truststore

        truststore.inject_into_ssl()
        last = {}
        for row in rows:
            file = image_path(root, row["file"])
            if file.exists():
                continue
            site = row["provider"]
            delay = 10 if site == "Wikimedia Commons" else 1.5
            if site in last:
                time.sleep(max(0, delay - (time.monotonic() - last[site])))
            photo = acquire(row)
            last[site] = time.monotonic()
            checked_path(images, root).mkdir(parents=True, exist_ok=True)
            file = image_path(root, row["file"])
            with file.open("xb") as out:
                out.write(photo)
            verify(row, read_file(image_path(root, row["file"])))
        if not local_csv.exists():
            with checked_path(local_csv, root).open("xb") as out:
                out.write(data)
    print(
        f"Đã kiểm tra {len(rows)} ảnh. Khoảng cách nhỏ nhất trong tập {smallest}.",
        dict(Counter(r["label"] for r in rows)),
    )


def main(argv=None):
    args = options(APPLIANCES, __doc__).parse_args(argv)
    data, rows = load_catalog(APPLIANCES, args.manifest)
    process(APPLIANCES, args.root, data, rows, args.fetch)


if __name__ == "__main__":
    main()
