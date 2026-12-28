"""Giữ các mã đọc rõ khi một phần khác của ảnh bị mờ."""

from dataclasses import replace

from PIL import ImageOps

from .base import MODELS
from .retrieve import ALL, CODES, parse_query, resolve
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
    # Dùng cùng cách tách mã với assess, kể cả khi ảnh mờ hoặc có nhiều ô.
    fields = raw.get("code")
    if isinstance(fields, list):
        fields = ",".join(map(str, fields))
    tokens = assess({"code": fields}).codes
    items = [c for c in tokens if not c.isdigit() or c in ALL]
    scan = assess({**raw, "code": items}, q.brand)
    if scan.status == "conflict" or raw.get("quality") == "other":
        return scan
    if q.device and scan.brand and not replace(q, brand=scan.brand).books:
        return Reading(
            "conflict",
            "Hãng đọc từ ảnh chưa khớp với loại máy bạn mô tả. Hãy kiểm tra lại tem máy.",
        )
    if q.model and scan.model and scan.model != q.model:
        return Reading(
            "conflict",
            "Model đọc từ ảnh chưa khớp với thiết bị bạn chọn. Hãy kiểm tra lại tem hoặc bỏ chọn thiết bị rồi chụp lại.",
        )
    # So sánh với thiết bị người dùng chọn trước khi loại model ngoài danh mục.
    if scan.model not in MODELS or (llm and raw.get("quality") == "uncertain"):
        scan = replace(scan, model=q.model)
    if llm and scan.status == "retake" and not scan.model:
        scan = replace(scan, brand=q.brand)
    if scan.status == "blink":
        return replace(
            scan,
            message="Ảnh tĩnh không cho biết số lần nháy. Hãy xác nhận hãng và kiểm tra trực tiếp xem có đúng là đèn đang nháy hay không.",
        )
    visible = [c for c in items if "?" not in c]
    if (
        len(items) != len(tokens)
        and not q.codes
        and not any(resolve(c, scan.brand) in ALL for c in visible)
    ):
        unclear = f"Chưa đọc rõ ký hiệu {', '.join(visible)}. " if visible else ""
        return Reading(
            "retake",
            unclear
            + "Số trên màn hình có thể là nhiệt độ hoặc thời gian. Hãy kiểm tra trên máy rồi chụp rõ mã lỗi hoặc nhập mã kèm hãng.",
            q.brand,
            q.model,
        )
    # Mã chỉ dùng để kiểm tra gợi ý của AI, không suy ra hãng khác từ mã.
    if (
        llm
        and not q.brand
        and scan.brand
        and visible
        and not any(resolve(code, scan.brand) in CODES[scan.brand] for code in visible)
    ):
        scan = assess({"code": visible})

    # Một ký tự mờ không được xóa mã khác trong cùng ảnh.
    uncertain = []
    for token in items:
        if "?" in token:
            uncertain.extend(assess({"code": token}, scan.brand).options)
    all_codes = list(dict.fromkeys(visible + list(q.codes)))
    if len(all_codes) > 1 or (all_codes and len(visible) != len(items)):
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
        # Đọc trùng mã không đủ để chọn hộ hãng khi đã yêu cầu xem tem.
        if first.status == "ask_brand":
            return first, "photo_checked"
        return replace(first, model=first.model or second.model), "photo_checked"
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
