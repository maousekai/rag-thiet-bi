"""Giữ các mã đọc rõ khi một phần khác của ảnh bị mờ."""

import re
from dataclasses import replace

from PIL import ImageOps

from .retrieve import parse_query, resolve
from .vision import RETAKE, Reading, assess, local_ocr


def on_screen(image, llm, selected, model, caption):
    if image is None:
        return Reading("retake", RETAKE)
    q = parse_query(caption, selected, model)
    if not q.books:
        return Reading(
            "conflict",
            "Loại máy, hãng hoặc model đang chọn chưa khớp. Hãy kiểm tra lại tem máy.",
        )
    pic = ImageOps.exif_transpose(image).convert("RGB")
    pic.thumbnail((1280, 1280))
    raw = llm.see(pic) if llm else local_ocr(pic)
    if not isinstance(raw, dict):
        return Reading("retake", RETAKE)
    scan = assess(raw, q.brand)
    if scan.status == "conflict" or raw.get("quality") == "other":
        return scan
    if q.model and scan.model and scan.model != q.model:
        return Reading(
            "conflict",
            "Model đã chọn khác với model trong ảnh. Kiểm tra lại tem hoặc bỏ chọn thiết bị rồi chụp lại.",
        )
    scan = replace(scan, model=scan.model or q.model)
    if scan.status == "blink":
        return replace(
            scan,
            message="Ảnh tĩnh không cho biết số lần nháy. Hãy xác nhận hãng và kiểm tra trực tiếp xem có đúng là đèn đang nháy hay không.",
        )
    tokens = raw.get("code") or []
    items = tokens if isinstance(tokens, list) else re.split("[;,/]", str(tokens))
    # Xử lý từng ô. Một ký tự không rõ không được xóa mã khác trong cùng ảnh.
    visible = []
    uncertain = []
    for token in items:
        obj = {"code": token, "brand": scan.brand, "model": scan.model}
        reading = assess(obj, scan.brand)
        if "?" in str(token):
            uncertain.extend(reading.options)
        else:
            visible.extend(reading.codes)
    all_codes = list(dict.fromkeys(visible + list(q.codes)))
    if len(all_codes) > 1 or (all_codes and any("?" in str(t) for t in items)):
        return replace(
            scan,
            status="uncertain"
            if uncertain
            else ("confirm" if scan.brand else "ask_brand"),
            codes=all_codes,
            options=list(dict.fromkeys(uncertain))[:3],
            message="Hãy đối chiếu tất cả mã trong ảnh và phần mô tả. Bổ sung mã bị mờ nếu đọc được. Nếu còn nghi ngờ, hãy chụp lại.",
        )
    if q.codes and not visible:
        return replace(
            scan,
            status="confirm" if scan.brand else "ask_brand",
            codes=all_codes,
            message="Ảnh chưa cho thấy mã rõ. Kiểm tra lại mã bạn nhập trong lời nhắn trước khi xác nhận.",
        )
    return scan


def compare_scans(first, second):
    """Không trộn hai mã khác nhau hoặc dùng ảnh mâu thuẫn làm căn cứ trả lời."""
    if first.status in {"conflict", "blink", "retake"}:
        return first, "rule"
    if second.status == "conflict" or any(
        a and b and a != b
        for a, b in ((first.model, second.model), (first.brand, second.brand))
    ):
        return Reading(
            "conflict",
            "Hai lần đọc chưa khớp hãng hoặc model. Hãy kiểm tra tem rồi chụp lại.",
        ), "rule"
    if first.codes and second.codes:
        if set(first.codes) != set(second.codes):
            return Reading(
                "conflict",
                f"AI đọc {', '.join(first.codes)} còn OCR đọc {', '.join(second.codes)}. Hãy kiểm tra lại toàn bộ mã trên máy, chụp rõ hơn hoặc gõ mã kèm hãng.",
            ), "rule"
        return replace(
            first, brand=first.brand or second.brand, model=first.model or second.model
        ), "photo_checked"
    return replace(
        first, message="Chưa đối chiếu được bằng OCR. " + first.message
    ), "rule"


def omitted_risk(reading, values, brand, docs):
    if not reading or len(reading.codes) < 2:
        return False
    original = reading.brand or brand
    risk = {
        d["code"]
        for d in docs
        if d["kind"] == "code" and d["brand"] == original and d["danger"]
    }
    observed = {resolve(code, original) for code in reading.codes}
    confirmed = {resolve(code, brand) for code in values}
    return bool((observed & risk) - (confirmed if original == brand else set()))
