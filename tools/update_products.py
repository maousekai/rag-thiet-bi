"""Nhập dữ liệu sản phẩm đã rà soát, tách rõ tệp PDF đọc được với liên kết tham khảo."""

import argparse
import csv
import hashlib
import json
import re
from pathlib import Path
from urllib.parse import parse_qsl, urlsplit

SITES = {
    "dienmayquanghanh.com",
    "meta.vn",
    "www.daikinindia.com",
    "www.dienmayxanh.com",
    "www.samsung.com",
    "www.electrolux.vn",
    "www.lg.com",
    "www.daikin.com.vn",
    "www.appliancesdirect.co.uk",
    "www.courts.com.sg",
    "www.courts.com.my",
    "www.croma.com",
    "www.electrolux.com.sg",
    "www.electrolux.com.my",
    "www.panasonic.com",
    "www.daikin.com.au",
    "dienmaycholon.com",
    "www.dienmaycholon.com",
    "mediamart.vn",
}
MEDIA = {
    "images.samsung.com",
    "cdn.mediamart.vn",
    "cdn11.dienmaycholon.vn",
    "media.tatacroma.com",
}
PDF = {
    "manuals.daikinindia.com",
    "cdn2.fptshop.com.vn",
    "cdn.tgdd.vn",
    "downloadcenter.samsung.com",
    "org.downloadcenter.samsung.com",
    "gscs-b2c.lge.com",
    "electrolux.bynder.com",
}
PARAMS = {
    "org.downloadcenter.samsung.com": {
        "CDSite",
        "OriginYN",
        "ModelType",
        "ModelName",
        "CttFileID",
        "CDCttType",
        "VPath",
    },
    "gscs-b2c.lge.com": {"fileId"},
    "www.electrolux.vn": {"width", "height"},
    "www.courts.com.my": {"sw", "sh"},
    "media.tatacroma.com": {"updatedAt"},
}
URL_FIELDS = (
    "source_url",
    "store_url",
    "image_url",
    "manual_url",
    "evidence_url",
    "image_source",
)
DATA = Path(__file__).resolve().parents[1] / "src/library/devices.json"


def check_url(url, field):
    u = urlsplit(url)
    hosts = SITES | (
        MEDIA if field == "image_url" else PDF if field == "manual_url" else set()
    )
    if (
        u.scheme != "https"
        or u.netloc not in hosts
        or not u.path
        or u.fragment
        or re.search(r"[\s\\<>\"'\x00-\x1f]", url)
        or len(url) > 1024
        or any(
            key not in PARAMS.get(u.netloc, ())
            for key, _ in parse_qsl(u.query, keep_blank_values=True)
        )
    ):
        raise ValueError(f"Kiểm tra lại nguồn {field} trên {u.hostname}")


def validate(r):
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9./-]{4,30}", r["model"]) or not any(
        ch.isdigit() for ch in r["model"]
    ):
        raise ValueError("Mã máy không hợp lệ")
    if (
        r["scene"] not in ("washer_top", "washer_front", "ac")
        or not r["brand"]
        or not r["title"]
        or not r["source_url"]
    ):
        raise ValueError("Thiếu tên thiết bị hoặc nguồn")
    if any(
        re.search(r"[\x00-\x1f<>@]", r[key]) or len(r[key]) > 200
        for key in ("brand", "title")
    ):
        raise ValueError("Kiểm tra tên máy")
    if r.get("year") and not re.fullmatch(r"20\d{2}", r["year"]):
        raise ValueError("Năm không hợp lệ")
    for key in URL_FIELDS:
        if r.get(key):
            check_url(r[key], key)
    if any(r.get(k) for k in ("trouble", "pages", "pdf_sha256")) and not (
        r.get("manual_url")
        and re.fullmatch(r"[a-f0-9]{64}", r.get("pdf_sha256", ""))
        and 0 <= r.get("trouble", 0) <= r.get("pages", 0)
        and r.get("pages", 0) > 0
    ):
        raise ValueError("Thiếu bản PDF hoặc sai trang")
    if r.get("series") and (
        not r.get("manual_url") or not re.fullmatch(r"[A-Z0-9()*.-]{4,32}", r["series"])
    ):
        raise ValueError("Mã dòng trong tài liệu không hợp lệ")
    if (
        set(r)
        - set(URL_FIELDS)
        - {
            "series",
            "model",
            "brand",
            "scene",
            "title",
            "year",
            "trouble",
            "pages",
            "pdf_sha256",
        }
    ):
        raise ValueError("Có cột chưa khai báo")


def metadata(url, folder, chapters):
    # Tệp PDF gốc nằm ngoài kho. Không tải URL tùy ý từ tệp nhập.
    path = folder / (hashlib.sha256(url.encode()).hexdigest() + ".pdf")
    if not path.is_file():
        return {}
    import pymupdf

    if path.stat().st_size > 90_000_000:
        raise ValueError("Vui lòng kiểm tra lại kích thước PDF")
    content = path.read_bytes()
    if not content.startswith(b"%PDF-"):
        raise ValueError("Không phải tài liệu PDF hợp lệ")
    h = hashlib.sha256(content).hexdigest()
    with pymupdf.open(stream=content, filetype="pdf") as doc:
        if doc.needs_pass or not len(doc):
            raise ValueError("Không đọc được nội dung")
        doc.load_page(0)
        result = {"pdf_sha256": h, "pages": len(doc)}
        if h in chapters:
            result["trouble"] = chapters[h]
    return result


def collect(paths, folder, chapters):
    # Ưu tiên dòng đầu tiên, thường là trang hãng. Ghép đúng toàn bộ mã máy.
    products = {}
    for path in paths:
        with path.open(encoding="utf-8-sig", newline="") as f:
            for row in csv.DictReader(f):
                rec = {k: v.strip() for k, v in row.items() if v and v.strip()}
                validate(rec)
                code = rec["model"]
                if code not in products:
                    products[code] = rec
                    continue
                saved = products[code]
                if any(
                    saved[k].casefold() != rec[k].casefold() for k in ("brand", "scene")
                ):
                    raise ValueError(f"Cần kiểm tra lại loại thiết bị {code}")
                if saved["source_url"] != rec["source_url"]:
                    saved.setdefault("store_url", rec["source_url"])
                for field, source in (
                    ("manual_url", "evidence_url"),
                    ("image_url", "image_source"),
                ):
                    if not saved.get(field) and rec.get(field):
                        saved[field] = rec[field]
                        if source in rec:
                            saved[source] = rec[source]
                if rec.get("year"):
                    saved.setdefault("year", rec["year"])
    for r in products.values():
        if folder and r.get("manual_url"):
            r.update(metadata(r["manual_url"], folder, chapters))
        validate(r)
    return sorted(
        products.values(),
        key=lambda r: (-int(r.get("year", 0)), r["brand"], r["model"]),
    )


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("csv", nargs="*", type=Path)
    p.add_argument("--pdf", type=Path)
    p.add_argument("--chapters", type=Path)
    p.add_argument("--out", type=Path)
    args = p.parse_args()
    if args.csv:
        chapters = json.loads(args.chapters.read_text("utf8")) if args.chapters else {}
        records = collect(args.csv, args.pdf, chapters)
    else:
        records = json.loads(DATA.read_text("utf8"))
        for r in records:
            validate(r)
            if args.pdf and r.get("pdf_sha256"):
                proof = metadata(r["manual_url"], args.pdf, {})
                if (
                    not proof
                    or proof["pdf_sha256"] != r["pdf_sha256"]
                    or proof["pages"] != r["pages"]
                ):
                    raise ValueError(f"PDF khác bản đã kiểm tra {r['model']}")
    if not records or len({r["model"] for r in records}) != len(records):
        raise ValueError("Thiếu dữ liệu hoặc trùng mã máy")
    if args.out:
        data = ",\n".join(
            json.dumps(r, ensure_ascii=False, sort_keys=True) for r in records
        )
        args.out.write_text("[\n" + data + "\n]\n", encoding="utf8", newline="\n")
    print(
        len(records),
        "mã máy",
        sum("image_url" in r for r in records),
        "có ảnh",
        sum("manual_url" in r for r in records),
        "có liên kết hướng dẫn",
        sum("pages" in r for r in records),
        "đọc được PDF",
        len({r["pdf_sha256"] for r in records if r.get("pages")}),
        "PDF riêng",
        sum("trouble" in r for r in records),
        "đã xem trang xử lý sự cố",
    )


if __name__ == "__main__":
    main()
