"""Đọc ô hiển thị bảy đoạn cục bộ. Không suy đoán hãng từ hình dạng mã."""

from dataclasses import dataclass, replace
from functools import lru_cache
from math import exp, log
from threading import Lock

import cv2
import numpy as np

from .scene import SCENE_FOLDER

SYMBOLS = "0123456789ABCDEFGHJLPRTU"
MODEL = SCENE_FOLDER / "segments.onnx"
GUARD = Lock()


@dataclass(frozen=True)
class Mark:
    char: str
    x: float
    y: float
    h: float
    width: float
    score: float
    scale: int
    confidence: float


@dataclass(frozen=True)
class Screen:
    text: str
    score: float
    marks: tuple
    votes: int


@lru_cache(maxsize=2)
def session(file):
    import onnxruntime as ort

    config = ort.SessionOptions()
    config.intra_op_num_threads = 3
    config.inter_op_num_threads = 1
    config.add_session_config_entry("session.intra_op.allow_spinning", "0")
    config.enable_cpu_mem_arena = False
    return ort.InferenceSession(
        str(file), sess_options=config, providers=["CPUExecutionProvider"]
    )


def locate(engine, pic, scale, level):
    small = cv2.resize(
        pic,
        None,
        fx=scale,
        fy=scale,
        interpolation=cv2.INTER_AREA if scale < 1 else cv2.INTER_LINEAR,
    )
    tensor = small.astype(np.float32) / 128.0 - 1.0
    scores = engine.run(None, {"image": tensor[None, None]})[0][0]
    heat = scores[0]
    y, x = np.nonzero(
        (heat >= -0.65) & (cv2.dilate(heat, np.ones((3, 3), np.uint8)) == heat)
    )
    if not len(y):
        return []
    indices = np.argsort(heat[y, x])[::-1][:80]
    result = []
    for i in indices:
        j, k = y[i], x[i]
        out = scores[:, j, k]
        logits = out[5:]
        label = int(np.argmax(logits))
        probability = float(1.0 / np.exp(logits - logits[label]).sum())
        obj = 1.0 / (1.0 + exp(-float(out[0])))
        height = float(out[3]) * 24
        if height < 11 or height > 43 or probability < 0.32:
            continue
        result.append(
            Mark(
                SYMBOLS[label],
                float((k + 0.5 + out[1]) * 4 / scale),
                float((j + 0.5 + out[2]) * 4 / scale),
                height / scale,
                float(out[4]) * 24 / scale,
                obj * probability,
                level,
                probability,
            )
        )
    return result


def points(image, file=MODEL):
    arr = np.asarray(image.convert("RGB"))
    if min(arr.shape[:2]) < 16:
        return []
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    # Một chữ số đỏ hoặc xanh lam thuần màu thường rất tối khi chuyển sang mức xám.
    gray = cv2.addWeighted(gray, 0.44, np.max(arr, axis=2), 0.56, 0)
    longest = max(gray.shape)
    out = []
    with GUARD:
        runtime = session(file)
        for i, side in enumerate((54, 84, 138, 232, 370, 570, 850, 1240, 1680)):
            factor = side / longest
            if factor > 3.1 and out:
                break
            if factor > 4.4 or min(gray.shape) * factor < 24:
                continue
            out.extend(locate(runtime, gray, factor, i))
        if longest < 100:
            out.extend(locate(runtime, gray, 1, 0))
    return out


def near(a, b):
    h = (a.h + b.h) * 0.5
    return (
        abs(a.x - b.x) < 0.31 * h
        and abs(a.y - b.y) < 0.32 * h
        and max(a.h, b.h) < 1.86 * min(a.h, b.h)
    )


def baseline(a, b):
    h = (a.h + b.h) * 0.5
    dx = b.x - a.x
    return (
        0.41 * h < dx < 1.48 * h
        and abs(b.y - a.y) < 0.19 * h + 0.34 * dx
        and max(a.h, b.h) < 1.46 * min(a.h, b.h)
    )


def lines(marks):
    ordered = sorted(marks, key=lambda v: -v.score)[:240]
    buckets = []
    for mark in ordered:
        if mark.score < 0.28:
            continue
        found = next((group for group in buckets if near(group[0], mark)), None)
        if found is not None:
            found.append(mark)
        else:
            buckets.append([mark])
    glyphs = []
    for group in buckets:
        best = max(
            group,
            key=lambda a: (
                a.score + 0.24 * sum(b.score for b in group if b.char == a.char)
            ),
        )
        if best.char == "1":
            shape = next(
                (
                    g
                    for g in group
                    if g.char != "1" and g.score > max(0.7, best.score - 0.055)
                ),
                None,
            )
            if shape:
                best = shape
        votes = sum(1 for x in group if x.char == best.char and x.score > 0.4)
        glyphs.append((best, votes))
    # Không đếm một cạnh của chữ E, U hoặc b thành chữ số 1 riêng.
    glyphs = [
        (m, n)
        for m, n in glyphs
        if m.char != "1"
        or not any(
            other.char != "1"
            and other.score > 0.65
            and abs(m.x - other.x) < 0.46 * other.h
            and abs(m.y - other.y) < 0.23 * other.h
            and 0.67 * other.h < m.h < 1.5 * other.h
            for other, _ in glyphs
        )
    ]
    glyphs.sort(key=lambda pair: pair[0].x)
    options = []
    for i, (start, count) in enumerate(glyphs):
        if any(baseline(prev, start) and prev.score > 0.43 for prev, _ in glyphs[:i]):
            continue
        word = [start]
        votes = count
        for mark, hits in glyphs[i + 1 :]:
            if baseline(word[-1], mark):
                word.append(mark)
                votes += hits
        if not 2 <= len(word) <= 3:
            continue
        value = "".join(m.char for m in word)
        score = exp(sum(log(max(1e-6, m.score)) for m in word) / len(word))
        score *= min(1.07, 0.9 + 0.08 * votes / len(word))
        options.append(Screen(value, score, tuple(word), votes))
    return sorted(options, key=lambda s: -s.score)


def contrast(pic, mark):
    h = mark.h
    x, y = mark.x, mark.y
    area = pic[
        max(0, round(y - 0.56 * h)) : round(y + 0.56 * h),
        max(0, round(x - 0.40 * h)) : round(x + 0.40 * h),
    ]
    if not area.size:
        return 0, 0, 0, 0
    if max(area.shape[:2]) > 72:
        area = cv2.resize(area, (44, 60), interpolation=cv2.INTER_AREA)
    light = area.max(axis=-1)
    saturation = light - area.min(axis=-1)
    low, middle, high = np.percentile(light, [8, 50, 93])
    color = float(np.percentile(saturation, 90))
    return float(high - low), float(high - middle), float(high), color


def separate_letter(rgb, marks):
    """Một số LCD đặt chữ cái nhỏ ở hàng riêng. Đòi bằng chứng thị giác cho cả ba ký tự."""
    from .catalog import ALL_CODES

    big = max(rgb.shape[:2])
    digits = []
    for m in marks:
        if not m.char.isdigit() or m.score < 0.5 or not big * 0.023 < m.h < big * 0.32:
            continue
        span, rise, _, _ = contrast(rgb, m)
        if span > 20 and rise < 0.58 * span:
            digits.append(m)
    for group in lines(digits)[:3]:
        if len(group.text) != 2 or not group.text.isdigit() or group.score < 0.58:
            continue
        left, right = group.marks
        height = max(left.h, right.h)
        x0 = max(0, round(left.x - 1.2 * height))
        y0 = max(0, round(left.y - 1.85 * height))
        part = rgb[
            y0 : round(left.y + 1.85 * height), x0 : round(right.x + 1.15 * height)
        ]
        if min(part.shape[:2]) < 20:
            continue
        gray = cv2.cvtColor(part, cv2.COLOR_RGB2GRAY)
        variants = (
            cv2.equalizeHist(gray),
            cv2.addWeighted(
                gray, 4, cv2.GaussianBlur(gray, (0, 0), 0.22 * height), -4, 133
            ),
        )
        letters = []
        with GUARD:
            engine = session(MODEL)
            for j, g in enumerate(variants):
                for scale in (0.70, 1.0, 1.35, 1.75, 2.0, 2.5):
                    if max(g.shape) * scale > 700:
                        continue
                    for m in locate(engine, g, scale, j):
                        if (
                            m.char.isdigit()
                            or m.score < 0.49
                            or not 0.29 * height < m.h < 0.76 * height
                        ):
                            continue
                        x, y = m.x + x0, m.y + y0
                        if not (
                            left.x - 0.4 * height < x < right.x + 0.4 * height
                            and 0.69 * height < abs(y - left.y) < 1.55 * height
                        ):
                            continue
                        letters.append((replace(m, x=x, y=y), j, scale))
        for m, _, _ in sorted(letters, key=lambda item: -item[0].score):
            same = [
                (variant, f)
                for a, variant, f in letters
                if a.char == m.char and near(m, a)
            ]
            code = m.char + group.text
            if (
                code in ALL_CODES
                and m.score >= 0.66
                and len({v for v, _ in same}) == 2
                and len({s for _, s in same}) >= 2
                and len(same) >= 3
            ):
                return Screen(
                    code,
                    min(group.score, m.score),
                    (m, *group.marks),
                    group.votes + len(same),
                )
    return None


def read_marks(pic, marks, scene):
    """Tách phân đoạn thật sự sáng khỏi bóng của ô đã tắt, nhãn nhiệt độ và số vòng vắt."""
    from .catalog import ALL_CODES

    rgb = np.asarray(pic.convert("RGB"))
    longest = max(pic.size)
    pools = {"color": [], "white": [], "dark": [], "bloom": []}
    remote = scene in {"ac", "remote"}
    for mark in marks:
        if mark.score < 0.54 or mark.h < max(8.0, longest * 0.012):
            continue
        span, rise, peak, color = contrast(rgb, mark)
        if mark.char == "1":
            x, y = round(mark.x), round(mark.y)
            half = max(1, round(0.08 * mark.h))
            height = round(0.44 * mark.h)
            center = rgb[max(0, y - height) : y + height, max(0, x - half) : x + half]
            if center.size and np.percentile(center.max(2), 70) < peak - 0.63 * span:
                continue
        if mark.score > 0.675 and color > 53 and peak > 85 and span > 46 and rise > 13:
            pools["color"].append(mark)
        if span > 95 and rise > 47 and peak >= 145:
            pools["white"].append(mark)
        if (
            scene == "panel"
            and peak >= 242
            and span > 34
            and 12 < rise < 0.75 * span
            and color < 55
            and mark.h > longest * 0.032
        ):
            pools["bloom"].append(mark)
        if (
            span > 16
            and (remote or mark.h > longest * 0.073)
            and rise < (0.66 if remote else 0.46) * span
        ):
            pools["dark"].append(mark)
    detected = []
    for kind, active in pools.items():
        for s in lines(active):
            size = min(m.h for m in s.marks) / longest
            mean = sum(m.h for m in s.marks) / len(s.marks)
            if s.text.isdigit() and (s.text != "00" or not remote or kind != "dark"):
                continue
            if s.text[:2].isdigit() and len(s.text) == 3:
                continue
            if s.text in {"0FF", "FF", "EC0", "00L"} and remote:
                continue
            if kind != "color" and size < (
                0.025 if scene.startswith("washer") or kind == "white" else 0.017
            ):
                continue
            if kind == "dark" and not remote and size < 0.069:
                continue
            if max(m.h for m in s.marks) > mean * 1.25:
                continue
            if any(
                abs(a.y - b.y) > 0.4 * mean or b.x - a.x > 1.46 * mean
                for a, b in zip(s.marks, s.marks[1:])
            ):
                continue
            if s.votes < len(s.text) or min(m.score for m in s.marks) < 0.52:
                continue
            # 1/I và 0/O dùng cùng các nét. Chỉ đặt tên ký hiệu khi không có cách đọc thứ hai.
            text = s.text
            vocab = [
                v for v in ALL_CODES if v.translate(str.maketrans("IO", "10")) == text
            ]
            if text not in ALL_CODES and len(vocab) == 1:
                text = vocab[0]
            supported = text in ALL_CODES
            if not supported and (
                (not any(c.isdigit() for c in text) and text != "ERR") or s.score < 0.90
            ):
                continue
            if not supported and size <= 0.04:
                if kind != "color":
                    continue
                # Một dòng chữ in nhỏ dễ lẫn với mã ngoài từ điển. Chỉ giữ
                # ký hiệu nhỏ khi nhiều kích thước cùng thấy đèn màu tương phản cao.
                if size < 0.029 and (
                    s.votes < 2 * len(s.text)
                    or s.score < 0.94
                    or any(contrast(rgb, m)[1] < 64 for m in s.marks)
                ):
                    continue
            if size < 0.021 and (s.score < 0.86 or s.votes <= len(s.text)):
                continue
            if kind == "dark" and text == "00" and (s.votes < 4 or s.score < 0.72):
                continue
            required = {
                "color": 0.75,
                "white": 0.79,
                "dark": 0.74 if remote else 0.85,
                "bloom": 0.89,
            }[kind]
            if (
                scene.startswith("washer")
                and size < 0.05
                and (s.score < 0.87 or s.votes <= len(s.text))
            ):
                continue
            if kind == "bloom" and s.votes < 2 * len(s.text):
                continue
            if s.score < required:
                continue
            weight = (
                s.score
                + (0.14 if kind == "color" else 0)
                + min(0.07, size)
                + (0.04 if supported else 0)
            )
            detected.append((weight, Screen(text, s.score, s.marks, s.votes)))
    # Các cách xử lý màu có thể cho cùng dãy ký hiệu.
    found = []
    for _, s in sorted(detected, key=lambda v: -v[0]):
        if s.text in [f.text for f in found] or any(
            near(a, b) for f in found for a in f.marks for b in s.marks
        ):
            continue
        found.append(s)
    if remote and not found and (stacked := separate_letter(rgb, marks)):
        return [stacked]
    return found[:3]


def display_signals(pic, scene):
    """Định vị màn hình. Trả riêng dấu hiệu số thuần và vùng chỉ còn vài nét sáng."""
    if not MODEL.is_file() or min(pic.size) < 18 or scene == "tag":
        return [], False, []
    marks = points(pic)
    lights = read_marks(pic, marks, scene)
    if lights:
        return lights, False, box(lights[0], pic)
    if scene != "panel":
        return [], False, []
    rgb = np.asarray(pic.convert("RGB"))
    bright = []
    for m in marks:
        if m.h < max(9, 0.015 * max(pic.size)) or m.score < 0.72:
            continue
        span, rise, peak, color = contrast(rgb, m)
        if span > 63 and peak > 177 and (rise > 60 or (rise > 19 and color > 71)):
            bright.append(m)
    for group in lines(bright):
        if (
            group.text.isdigit()
            and group.votes > len(group.text)
            and group.score > 0.90
        ):
            return [], True, box(group, pic)
    # Khi đèn bị lóa, hai bên còn thấy rõ nhưng có thể mất ký tự ở giữa.
    for a in sorted(bright, key=lambda m: -m.score):
        for b in bright:
            h = 0.5 * (a.h + b.h)
            if (
                1.43 * h < b.x - a.x < 2.52 * h
                and abs(a.y - b.y) < 0.28 * h
                and max(a.h, b.h) < min(a.h, b.h) * 1.42
            ):
                return [], False, box(Screen("", 0, (a, b), 0), pic)
    return [], False, []


def focused(pic, bounds):
    coords = tuple(
        round(v * n / 1000) for v, n in zip(bounds, pic.size * 2, strict=True)
    )
    return pic.crop(coords)


def box(screen, im):
    h = max(m.h for m in screen.marks)
    x1 = min(m.x for m in screen.marks) - 0.86 * h
    y1 = min(m.y for m in screen.marks) - 0.96 * h
    x2 = max(m.x for m in screen.marks) + 0.86 * h
    y2 = max(m.y for m in screen.marks) + 0.96 * h
    return [
        round(min(1.0, max(0.0, v / d)) * 1000)
        for v, d in zip((x1, y1, x2, y2), im.size * 2)
    ]
