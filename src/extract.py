"""Tái tạo kho dữ liệu từ đúng bản PDF và bảng mã đã soát ảnh."""

import argparse
import hashlib
import json
import re
from urllib.request import urlopen

import pdfplumber
import pymupdf

from .base import BOOKS, DATA, ROOT, entry, nfc, read


def download(book, folder):
    f = folder / book["file"]
    if not f.exists():
        with urlopen(book["url"], timeout=120) as response:
            content = response.read()
        if (
            not content.startswith(b"%PDF")
            or hashlib.sha256(content).hexdigest() != book["sha256"]
        ):
            raise ValueError(f"Nguồn thay đổi, cần thẩm định lại {f.name}")
        f.write_bytes(content)
    if hashlib.sha256(f.read_bytes()).hexdigest() != book["sha256"]:
        raise ValueError(f"Không khớp mã băm {f.name}")
    return f


def audit(path, b, dest):
    dest.mkdir(parents=True, exist_ok=True)
    with pdfplumber.open(path) as pdf:
        for n in map(int, BOOKS[b]["error_pages"].split()):
            p = pdf.pages[n - 1]
            parts = [p]
            if b == "panasonic":
                parts = [
                    p.crop((i * p.width / 2, 0, (i + 1) * p.width / 2, p.height))
                    for i in range(2)
                ]
            for i, part in enumerate(parts):
                content = {"text": part.extract_text(), "tables": part.extract_tables()}
                (dest / f"{b}-{n}-{i}.json").write_text(
                    nfc(json.dumps(content, ensure_ascii=False, indent=2)), "utf8"
                )
            for dpi in [200, 400]:
                p.to_image(resolution=dpi).save(dest / f"{b}-{n}-{dpi}.png")


def clean(s):
    lines = []
    for x in nfc(s).splitlines():
        x = " ".join(x.split())
        if not x or re.fullmatch(
            r"(?:www\.electrolux\.\w+|tiếng việt|\d{1,3}|•|English|Tiếng|Việt)(?:\s+(?:\d+|www\.electrolux\.\w+))?",
            x,
            re.IGNORECASE,
        ):
            continue
        if re.search(
            r"Untitled-|\.indd|[0-9]{4}-[0-9]{2}-[0-9]{2}|^Disconnect the main plug|^main socket\.|^Contact your local",
            x,
        ):
            continue
        lines.append(x)
    return " ".join(lines)


# Ranh giới mục theo mục lục và ảnh trang của từng ấn bản (trang trong PDF).
SECTIONS = {
    "samsung": {
        4: "An toàn",
        10: "Lắp đặt",
        20: "Chuẩn bị đồ giặt",
        28: "Vận hành",
        34: "SmartThings",
        36: "Bảo trì",
        43: "Xử lý sự cố",
        50: "Thông số kỹ thuật",
    },
    "lg": {
        3: "An toàn",
        8: "Lắp đặt",
        15: "Vận hành",
        27: "Chức năng thông minh",
        28: "Bảo trì",
        31: "Xử lý sự cố",
    },
    "panasonic": {
        2: "Hướng dẫn nhanh",
        4: "An toàn",
        12: "Sử dụng",
        15: "Vệ sinh",
        16: "Những vấn đề thường gặp",
        19: "Lưu ý",
    },
    "daikin": {
        38: "Giới thiệu",
        40: "Trước khi vận hành",
        49: "Vận hành",
        61: "Kết nối mạng",
        65: "Bảo quản",
        69: "Khắc phục sự cố",
    },
}
for key, starts in {
    "electrolux": [2, 3, 5, 6, 12, 18, 22, 25, 28, 29],
    "ewf8024d3wb": [38, 40, 43, 45, 53, 57, 60, 63, 67, 68],
    "ewf9024p5wb": [40, 42, 45, 47, 55, 59, 62, 67, 71, 72],
    "ewf1042r7sb": [42, 44, 47, 49, 58, 62, 65, 70, 74, 75, 81],
    "ewf1141r9sb": [50, 52, 55, 59, 67, 77, 80, 87, 91, 92, 98],
    "ewf9025bqwa": [35, 37, 40, 41, 47, 52, 55, 58, 62, 63],
}.items():
    names = [
        "Giới thiệu",
        "An toàn",
        "Mô tả sản phẩm",
        "Bảng điều khiển",
        "Sử dụng hằng ngày",
        "Gợi ý giặt và ký hiệu",
        "Bảo trì và vệ sinh",
        "Khắc phục sự cố",
        "Dữ liệu kỹ thuật",
        "Lắp đặt và môi trường",
        "Kết nối Wi-Fi",
    ]
    SECTIONS[key] = dict(zip(starts, names[: len(starts)], strict=True))


def sections(b, doc):
    # Giữ trang ở từng từ trước khi ghép các trang ngắn trong cùng mục.
    m = BOOKS[b]
    groups = []
    current = []
    heading = "Hướng dẫn"
    for n in range(int(m["first"]), int(m["last"]) + 1):
        page = doc[n - 1]
        if n in SECTIONS[b]:
            if len(current) >= 300:
                groups.append((heading, current))
                current = []
            heading = (heading + " / " if current else "") + SECTIONS[b][n]
        # Bảng mã được lưu riêng để không trộn cột hoặc lặp lại nội dung.
        if str(n) in m["error_pages"].split() and m["brand"] != "Electrolux":
            continue
        blocks = page.get_text("blocks", sort=False)
        text = clean("\n".join(x[4] for x in blocks if x[6] == 0))
        current.extend((n, w) for w in text.split())
    if len(current) < 300 and groups:
        prev, words = groups.pop()
        groups.append((prev + " / " + heading, words + current))
    elif current:
        groups.append((heading, current))
    count = 0
    for title, words in groups:
        size = len(words)
        count_parts = (size + 495) // 496
        for i in range(count_parts):
            a, z = i * size // count_parts, (i + 1) * size // count_parts
            # Cho phép chồng lấn phần cuối nếu đoạn chưa đến 300 từ.
            if z - a < 300:
                a = max(0, z - 300)
                z = min(size, a + 300)
            part = words[a:z]
            count += 1
            yield entry(
                b,
                part[0][0],
                "manual",
                " ".join(w for n, w in part),
                str(count),
                section=title,
                pages=sorted({n for n, w in part}),
                offsets={
                    str(n): next(i for i, (q, w) in enumerate(part) if q == n)
                    for n in sorted({n for n, w in part})
                },
            )


def cards():
    codes = {(r["brand"], r["code"]): r for r in read("error_codes")}
    for ref in read("sources"):
        b, code = ref["book"], ref["code"]
        r = codes[BOOKS[b]["brand"], code]
        if ref["verified"] != "1" or r["verified"] != "1":
            raise ValueError((b, code))
        props = {k: r[k] for k in ("aliases", "meaning", "action", "fix_level", "code")}
        props.update({k: int(r[k]) for k in ("danger", "water", "info")})
        yield entry(
            b,
            ref["page"],
            "code",
            f"{code} · {r['meaning']}. " + r["action"].replace("|", " "),
            code,
            other_pages=list(map(int, ref["other_pages"].split())),
            **props,
        )
    for i, r in enumerate(read("symptoms")):
        yield entry(
            r["book"],
            r["page"],
            "symptom",
            r["meaning"] + ". " + r["action"].replace("|", " "),
            str(i),
            meaning=r["meaning"],
            action=r["action"],
            code="",
            danger=0,
            water=0,
            info=int(r["info"]),
            fix_level="tu_sua",
            other_pages=[],
        )


def main():
    p = argparse.ArgumentParser()
    p.add_argument(
        "--audit", action="store_true", help="Lưu cả bảng gốc và ảnh 200/400 DPI"
    )
    args = p.parse_args()
    folder = ROOT / "work/pdf"
    folder.mkdir(parents=True, exist_ok=True)
    all_docs = list(cards())
    for b, m in BOOKS.items():
        path = download(m, folder)
        if args.audit:
            audit(path, b, ROOT / "work/audit")
        with pymupdf.open(path) as doc:
            all_docs.extend(sections(b, doc))
    if len({d["id"] for d in all_docs}) != len(all_docs):
        raise ValueError("ID trùng")
    (DATA / "chunks.jsonl").write_text(
        "".join(nfc(json.dumps(d, ensure_ascii=False)) + "\n" for d in all_docs),
        "utf-8",
        newline="\n",
    )
    print(len(all_docs), "đoạn")


if __name__ == "__main__":
    main()
