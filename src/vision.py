"""Đọc độc lập từng ảnh. Kết quả chỉ là gợi ý chờ xác nhận."""

import re
from dataclasses import dataclass, field
from difflib import SequenceMatcher
from functools import lru_cache

from PIL import ImageOps

from .answer import Reply, citation
from .base import BOOKS, BRANDS, MODELS
from .retrieve import ALL, CODES

RETAKE = "Hãy chụp lại chính diện và gần hơn, tránh chói, lấy rõ màn hình hoặc tem máy."


@dataclass
class Reading:
    status: str
    message: str
    brand: str = ""
    model: str = ""
    codes: list = field(default_factory=list)
    options: list = field(default_factory=list)


def blink(brand):
    msg = "Đèn nào đang nháy, nháy mấy lần mỗi đợt? Không suy đoán mã từ ảnh tĩnh."
    if brand == "Panasonic":
        msg += (
            " Nếu máy ngừng và đèn TIMER nháy, trên điều khiển giữ CHECK 5 giây. Dùng phím mũi tên TIMER đến khi nghe loạt bíp và ghi mã. Giữ CHECK 5 giây để thoát, tắt máy và báo trạm bảo hành. "
            + citation("panasonic", 18)
        )
    if brand == "Daikin":
        msg += (
            " Trên điều khiển giữ CANCEL khoảng 5 giây để 00 nhấp nháy, nhấn CANCEL nhiều lần đến tiếng bíp dài. Ghi mã để báo kỹ thuật viên. "
            + citation("daikin", 73)
        )
    return msg


def assess(obj, brand=""):
    model = str(obj.get("model") or "").strip().upper()
    model = model if re.fullmatch(r"[A-Z0-9-]{4,24}", model) else ""
    detected = next(
        (b for b in BRANDS if b.lower() == str(obj.get("brand", "")).lower()), ""
    )
    model_brand = BOOKS[MODELS[model]]["brand"] if model in MODELS else ""
    if len({b for b in (brand, detected, model_brand) if b}) > 1 or (
        brand and brand not in BRANDS
    ):
        return Reading(
            "conflict",
            "Hãng đã chọn không khớp với ảnh hoặc tem. Kiểm tra lại rồi đọc lại ảnh.",
        )
    brand = brand or detected or model_brand
    quality = obj.get("quality", "clear")
    if quality == "other":
        return Reading("retake", RETAKE)
    if quality == "blink":
        return Reading("blink", blink(brand), brand, model)
    raw = obj.get("code") or []
    seq = raw if isinstance(raw, list) else re.split(r"[,;/]+", str(raw))
    codes = list(
        dict.fromkeys(
            re.sub(r"\s", "", str(x).upper())
            for x in seq
            if re.fullmatch(r"[A-Za-z0-9? ]{2,6}", str(x))
            and 2 <= len(str(x).replace(" ", "")) <= 3
        )
    )
    if not codes:
        return Reading("retake", RETAKE, brand, model)
    if not brand:
        return Reading(
            "ask_brand",
            "Chọn hãng từ danh sách hoặc chụp thêm tem máy.",
            brand,
            model,
            codes,
        )
    if quality == "uncertain" or any("?" in c for c in codes):
        hint = codes[0].strip("?")
        near = sorted(
            ((SequenceMatcher(None, hint, c).ratio(), c) for c in CODES[brand]),
            reverse=True,
        )
        options = [c for v, c in near[:3] if v >= 0.4]
        if len(options) < 2:
            return Reading("retake", RETAKE, brand, model)
        return Reading(
            "uncertain",
            "Ảnh chưa rõ. Hãy đối chiếu trực tiếp với màn hình rồi chọn mã hoặc chụp lại.",
            brand,
            model,
            [],
            options,
        )
    return Reading(
        "confirm",
        "Kiểm tra hãng, model và mọi mã trước khi xác nhận.",
        brand,
        model,
        codes,
    )


def confirm(reading, assistant, accepted, brand="", codes=None, model=None, **kwargs):
    if (
        not accepted
        or not reading
        or reading.status not in {"confirm", "ask_brand", "uncertain"}
    ):
        return Reply("pending", "Cần xác nhận mã trên máy.")
    brand = brand or reading.brand
    if not brand:
        return Reply("ask_brand", "Vui lòng chọn hãng.")
    codes = reading.codes if codes is None else codes
    if not codes or any(not re.fullmatch(r"[A-Za-z0-9]{2,3}", x) for x in codes):
        return Reply("pending", RETAKE)
    return assistant.ask(
        " ".join("mã " + c for c in codes),
        brand,
        reading.model if model is None else model,
        **kwargs,
    )


@lru_cache(maxsize=1)
def _engine():
    from rapidocr_onnxruntime import RapidOCR

    return RapidOCR(intra_op_num_threads=3, inter_op_num_threads=1)


def local_ocr(image):
    import numpy as np

    result, _ = _engine()(
        np.array(image.convert("RGB"))[:, :, ::-1].copy(), use_cls=False
    )
    fields = [
        (re.sub("[^A-Z0-9-]", "", s.upper()), float(score))
        for _, s, score in result or []
    ]
    brand = next((b for b in BRANDS if any(b.upper() in s for s, _ in fields)), "")
    model = next((m for s, _ in fields for m in MODELS if m in s), "")
    codes = [
        (s, score)
        for s, score in fields
        if (
            s in ALL
            or (
                re.fullmatch(r"[A-Z0-9]{2,3}", s)
                and any(x.isdigit() for x in s)
                and not s.isdigit()
            )
        )
        and s not in ("ON", "OFF", "LG")
        and not re.fullmatch("[O0]{3}", s)
    ]
    if not codes and (brand or model):
        # Đọc lại từng vùng màn hình có nền tối nếu lần đầu chỉ thấy tem.
        import cv2

        array = np.asarray(image)
        gray = cv2.cvtColor(array, cv2.COLOR_RGB2GRAY)
        mask = (gray < 62).astype("uint8") * 255
        cnts, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
        for cnt in sorted(cnts, key=cv2.contourArea, reverse=True)[:3]:
            x, y, w, h = cv2.boundingRect(cnt)
            if w < h or w * h < gray.size * 0.04:
                continue
            crop = array[y : y + h, x : x + w]
            res, _ = _engine()(crop[:, :, ::-1].copy(), use_cls=False)
            for _, token, score in res or []:
                val = token.replace(" ", "").upper()
                if val in ALL:
                    codes.append((val, float(score)))
            if codes:
                break
    return {
        "brand": brand,
        "model": model,
        "code": [s for s, _ in codes],
        "quality": "uncertain" if any(c < 0.72 for _, c in codes) else "clear",
    }


def read_image(image, llm=None, brand=""):
    if image is None:
        return Reading("retake", RETAKE)
    image = ImageOps.exif_transpose(image).convert("RGB")
    image.thumbnail((1280, 1280))
    return assess(llm.see(image) if llm else local_ocr(image), brand)
