"""Tạo ảnh huấn luyện đèn bảy đoạn. Không lấy tin nhắn hoặc ảnh của người sử dụng."""

import argparse
import csv
import hashlib
import json
import random
from collections import defaultdict
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
SIZE = (128, 64)
ALPHABET = "0123456789ABCDEFGHJLPRTU"
# Thứ tự các thanh từ trên, theo chiều kim đồng hồ và kết thúc ở giữa.
DIGITS = {
    "0": "abcdef",
    "1": "bc",
    "2": "abged",
    "3": "abgcd",
    "4": "fgbc",
    "5": "afgcd",
    "6": "afgecd",
    "7": "abc",
    "8": "abcdefg",
    "9": "abcdfg",
    "A": "abcefg",
    "B": "fgcde",
    "C": "afed",
    "D": "bgecd",
    "E": "afged",
    "F": "afge",
    "G": "afedc",
    "H": "fgbce",
    "J": "bcde",
    "L": "fed",
    "P": "abgef",
    "R": "eg",
    "T": "fgde",
    "U": "bcdef",
}
STROKES = [
    (0, 0, 1, 0),
    (1, 0, 1, 1),
    (1, 1, 1, 2),
    (0, 2, 1, 2),
    (0, 1, 0, 2),
    (0, 0, 0, 1),
    (0, 1, 1, 1),
]
# Bảng chữ số và chữ cái có hình trùng nhau trên đèn LED.
TRANSLATE = str.maketrans("IOS", "105")
UNIT = 40
MAX_GLYPHS = 12


def vocabulary():
    with (ROOT / "data/error_codes.csv").open(encoding="utf-8-sig") as f:
        codes = [r["code"].translate(TRANSLATE) for r in csv.DictReader(f)]
    return [v for v in codes if set(v) <= set(ALPHABET)]


def pattern(code, rng, dim):
    width = rng.uniform(0.36, 0.71) * UNIT * 2
    thick = rng.uniform(4.1, 11.2)
    pitch = width + thick + rng.uniform(3, 22)
    gap = rng.uniform(-0.1, 0.46)
    radius = round(thick / 2)
    slant = rng.uniform(-0.06, 0.21)
    width_px = int((len(code) - 1) * pitch + width + 48)
    screen = np.zeros((120, width_px), np.uint8)
    points = []
    for k, ch in enumerate(code):
        lit = DIGITS[ch]
        if ch == "9" and rng.random() < 0.3:
            lit = "abcfg"
        elif ch == "C" and rng.random() < 0.18:
            lit = "ged"
        elif ch == "1" and rng.random() < 0.20:
            lit = "fe"
        elif ch == "U" and rng.random() < 0.14:
            lit = "cde"
        cx = 24 + k * pitch
        colored = rng.uniform(0.8, 1.0)
        for j, (x0, y0, x1, y1) in enumerate(STROKES):
            active = "abcdefg"[j] in lit
            color = int(colored * 255 * rng.uniform(0.85, 1)) if active else dim
            if color == 0:
                continue

            def xy(px, py, cx=cx):
                return np.array(
                    [cx + px * width + (1 - py) * UNIT * slant, 20 + py * UNIT]
                )

            p, q = xy(x0, y0), xy(x1, y1)
            d = (q - p) / np.linalg.norm(q - p)
            t = np.array([-d[1], d[0]]) * radius
            p = p + d * thick * gap
            q = q - d * thick * gap
            delta = d * radius * rng.uniform(0.55, 1.25)
            polygon = np.array(
                [p, p + delta + t, q - delta + t, q, q - delta - t, p + delta - t]
            )
            cv2.fillConvexPoly(
                screen, np.rint(polygon).astype(np.int32), color, cv2.LINE_AA
            )
        center = cx + width / 2
        if ch == "1":
            center = cx if lit == "fe" else cx + width
        points.append([center, 60])
    return screen, np.asarray(points, dtype=np.float32), width + thick


def decor(panel, rng, n):
    """Các âm khó gồm nhãn in, biểu tượng, đèn báo, nút tròn và vạch chia."""
    h, w = panel.shape
    for _ in range(n):
        x, y = rng.randint(-14, w), rng.randint(-5, h + 6)
        color = rng.randint(0, 255)
        kind = rng.random()
        if kind < 0.42:
            cv2.putText(
                panel,
                rng.choice(
                    (
                        "START",
                        "12:24",
                        "Temp",
                        "20",
                        "Spin",
                        "1000",
                        "LG",
                        "45",
                        "1600",
                        "60 C",
                        "Mode",
                        "Eco",
                        "HOLD",
                        "Delay",
                        "WiFi",
                        "dry",
                        "min",
                        "kg",
                        "1234",
                        "00",
                        "1:00",
                        "1200",
                        "800",
                        "20 60",
                        "OFF",
                        "ECO",
                        "02:14",
                        "55",
                        "10:30",
                    )
                ),
                (x, y),
                rng.choice([0, 1, 2]),
                rng.uniform(0.24, 0.84),
                color,
                rng.choice([1, 1, 2]),
                cv2.LINE_AA,
            )
        elif kind < 0.62:
            cv2.circle(
                panel,
                (x, y),
                rng.randint(1, 12),
                color,
                rng.choice([-1, 1, 2]),
                cv2.LINE_AA,
            )
        elif kind < 0.89:
            cv2.rectangle(
                panel,
                (x, y),
                (x + rng.randint(2, 48), y + rng.randint(2, 26)),
                color,
                rng.choice([-1, 1, 2]),
                cv2.LINE_AA,
            )
        else:
            cv2.line(
                panel,
                (x, y),
                (x + rng.randint(-6, 24), y + rng.randint(-12, 12)),
                color,
                1,
                cv2.LINE_AA,
            )


def distort(patch, rng, ng):
    w, h = SIZE
    if rng.random() < 0.36:
        scale = rng.uniform(0.46, 0.94)
        small = cv2.resize(
            patch, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA
        )
        patch = cv2.resize(
            small, (w, h), interpolation=rng.choice([cv2.INTER_LINEAR, cv2.INTER_CUBIC])
        )
    if rng.random() < 0.6:
        patch = cv2.GaussianBlur(patch, (5, 5), rng.uniform(0.26, 1.13))
    if rng.random() < 0.5:
        patch = cv2.add(
            patch,
            ng.normal(0, rng.uniform(1, 10), patch.shape).astype(np.int16),
            dtype=cv2.CV_8U,
        )
    if rng.random() < 0.28:
        patch = cv2.imdecode(
            cv2.imencode(
                ".jpg", patch, [cv2.IMWRITE_JPEG_QUALITY, rng.randint(27, 86)]
            )[1],
            0,
        )
    return patch


def mock_screen(rng, ng, codes):
    w, h = SIZE
    bg = rng.randint(0, 116)
    patch = ng.integers(0, 36, (3, 6), np.uint8)
    patch = cv2.resize(patch, (w, h), interpolation=cv2.INTER_CUBIC)
    patch = cv2.add(patch, bg)
    decor(patch, rng, rng.randint(4, 19))
    boxes = []
    if rng.random() < 0.89:
        coin = rng.random()
        if coin < 0.53:
            code = rng.choice(codes)
        elif coin < 0.79:
            code = "".join(rng.choices(ALPHABET, k=rng.choice([1, 2, 2, 3, 4])))
        else:
            code = "".join(rng.choices("0123456789", k=rng.choice([2, 3, 4, 5])))
        screen, pts, span = pattern(
            code, rng, rng.choice([0, 0, 0, rng.randint(4, 60)])
        )
        height = rng.uniform(15, 35)
        scale = height / (2 * UNIT)
        cx, cy = rng.uniform(0.33, 0.67) * w, rng.uniform(0.3, 0.70) * h
        angle = rng.uniform(-19, 19) if rng.random() < 0.44 else rng.uniform(-6, 6)
        center = (screen.shape[1] / 2, screen.shape[0] / 2)
        mat = cv2.getRotationMatrix2D(center, angle, scale)
        mat[:, 2] += np.array([cx, cy]) - center
        pts = cv2.transform(pts[None], mat)[0]
        mask = cv2.warpAffine(screen, mat, (w, h), flags=cv2.INTER_LINEAR)
        corners = cv2.transform(
            np.array(
                [
                    [
                        [-15, -10],
                        [screen.shape[1] + 20, -10],
                        [screen.shape[1] + 20, 128],
                        [-15, 128],
                    ]
                ],
                np.float32,
            ),
            mat,
        )
        cv2.fillConvexPoly(
            patch, corners[0].astype(np.int32), rng.randint(0, 76), cv2.LINE_AA
        )
        if rng.random() < 0.41:
            x0 = rng.randint(0, w)
            cv2.line(
                patch,
                (x0, 0),
                (x0 - rng.randint(1, 48), h),
                rng.randint(22, 99),
                rng.randint(1, 14),
            )
        beam = rng.uniform(0.18, 1.22)
        if rng.random() < 0.46:
            glow = cv2.GaussianBlur(mask, (11, 11), rng.uniform(1.1, 3.9))
            mask = cv2.addWeighted(mask, 1, glow, rng.uniform(0.22, 1.2), 0)
        patch = cv2.addWeighted(patch, 1, mask, beam, 0)
        for ch, (x, y) in zip(code, pts):
            if 3 <= x < w - 3 and height * 0.33 < y < h - height * 0.33:
                boxes.append([ALPHABET.index(ch), x, y, height, span * scale])
    if rng.random() < 0.37:
        patch = 255 - patch
    return distort(patch, rng, ng), boxes


def real_images(path):
    if not path:
        return []
    files = defaultdict(list)
    with path.open(encoding="utf-8-sig") as f:
        for r in csv.DictReader(f):
            if r["split"] != "train":
                continue
            name = (path.parent / r["file"]).resolve()
            if not name.is_relative_to(path.parent.resolve()):
                raise ValueError("Ảnh ngoài thư mục đã chỉ định.")
            x, y, x1, y1 = [float(r[k]) for k in ("x1", "y1", "x2", "y2")]
            if (
                not files[name]
                and hashlib.sha256(name.read_bytes()).hexdigest() != r["sha256"]
            ):
                raise ValueError("Ảnh khác dữ liệu đã kiểm tra.")
            if min(x1 - x, y1 - y) > 1 and y1 - y >= 8:
                files[name].append(
                    [
                        ALPHABET.index(r["label"]),
                        (x + x1) / 2,
                        (y + y1) / 2,
                        y1 - y,
                        x1 - x,
                    ]
                )
    return [(name, np.array(b, np.float32)) for name, b in files.items() if b]


def real_sample(images, rng, ng, index):
    w, h = SIZE
    name, boxes = images[index % len(images)]
    im = cv2.imread(str(name), cv2.IMREAD_GRAYSCALE)
    _, x, y, height, _ = rng.choice(boxes)
    zoom = rng.uniform(15, 34) / height
    mat = cv2.getRotationMatrix2D((float(x), float(y)), rng.uniform(-6, 6), float(zoom))
    mat[:, 2] += np.array(
        [rng.uniform(0.3, 0.7) * w - x, rng.uniform(0.38, 0.62) * h - y]
    )
    patch = cv2.warpAffine(im, mat, (w, h), borderValue=int(im[0, 0]))
    if rng.random() < 0.67:
        patch = 255 - patch
    pos = cv2.transform(boxes[None, :, 1:3], mat)[0]
    output = []
    for (ch, _, _, ht, wd), (px, py) in zip(boxes, pos):
        if 3 <= px < w - 3 and 4 <= py < h - 4 and 11 <= ht * zoom <= 41:
            output.append([ch, px, py, ht * zoom, wd * zoom])
    return distort(patch, rng, ng), output


def make(folder, count, seed, source=None, ratio=0.18):
    folder.mkdir(exist_ok=True, parents=True)
    cv2.setNumThreads(1)
    rng = random.Random(seed)
    ng = np.random.default_rng(seed)
    codes = vocabulary()
    imgs = real_images(source)
    real = 0
    rng.shuffle(imgs)
    # Vùng cuối chỉ để theo dõi tiến trình, tách hoàn toàn khỏi ảnh thật.
    n_real = round((count - min(1000, round(count * 0.035))) * ratio) if imgs else 0
    x = np.lib.format.open_memmap(
        folder / "images.npy", mode="w+", dtype="uint8", shape=(count, SIZE[1], SIZE[0])
    )
    y = np.zeros((count, MAX_GLYPHS, 5), np.float32)
    for i in range(count):
        if imgs and i < n_real:
            pic, boxes = real_sample(imgs, rng, ng, real)
            real += 1
        else:
            pic, boxes = mock_screen(rng, ng, codes)
        x[i] = pic
        if boxes:
            y[i, : min(len(boxes), MAX_GLYPHS)] = boxes[:MAX_GLYPHS]
        if i % 5000 == 4999:
            print(f"{i + 1}/{count} vùng ảnh", flush=True)
    x.flush()
    np.save(folder / "boxes.npy", y)
    meta = {
        "seed": seed,
        "samples": count,
        "synthetic": count - real,
        "real_crops": real,
        "files_available": len(imgs),
        "files_drawn": min(len(imgs), real),
        "labels": int((y[:, :, 3] > 0).sum()),
        "alphabet": ALPHABET,
    }
    (folder / "samples.json").write_text(json.dumps(meta, indent=2), "utf8")
    print(meta)


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("--count", type=int, default=36000)
    p.add_argument("--seed", type=int, default=80417)
    p.add_argument("--source", type=Path)
    p.add_argument("--ratio", type=float, default=0.18)
    make(**vars(p.parse_args()))
