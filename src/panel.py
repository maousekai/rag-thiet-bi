"""Giữ các mã đọc rõ khi một phần khác của ảnh bị mờ."""

from dataclasses import replace

from PIL import ImageOps

from .catalog import ALL_CODES as ALL
from .catalog import BOOKS, CODE_BOOK, DEVICE, MODELS, possible, read_request
from .eyes import APPLIANCE, enrich, evidence
from .led import focused
from .products import PRODUCTS
from .retrieve import resolve
from .scene import SCENES
from .vision import RETAKE, Reading, assess, local_ocr


def on_screen(image, llm, selected, model, caption, *, enhanced=False):
    if image is None:
        return Reading("retake", RETAKE)
    q = read_request(caption, selected, model)
    if q.conflict or (q.device and q.brand and DEVICE[q.brand] != q.device):
        return Reading(
            "conflict",
            "Loại máy, hãng hoặc model đang chọn chưa khớp. Hãy kiểm tra lại tem máy.",
        )
    pic = ImageOps.exif_transpose(image).convert("RGB")
    scene, raw, region, glyphs = evidence(pic, llm) if enhanced else ("", None, [], [])
    trusted = raw is not None
    if not trusted:
        if region:
            pic = focused(pic, region)
            if 0 < max(pic.size) < 300:
                factor = min(4, round(400 / max(pic.size)))
                pic = pic.resize((pic.width * factor, pic.height * factor))
        pic.thumbnail((1280, 1280))
        raw = llm.see(pic) if llm else local_ocr(pic)
    if scene == "other":
        return enrich(Reading("retake", RETAKE), "other", [], [])
    visual = APPLIANCE.get(scene, "")
    stated = q.device or DEVICE.get(q.brand, "")
    if (visual and stated and visual != stated) or (trusted and raw.get("conflict")):
        return Reading(
            "conflict",
            "Ảnh và thông tin thiết bị chưa khớp. Bạn kiểm tra lại hãng và loại máy, rồi chụp riêng một thiết bị nhé.",
        )
    if trusted and raw.get("product") in PRODUCTS:
        product = PRODUCTS[raw["product"]]
        expected = product["scene"]
        if (
            (
                visual
                and (
                    visual != APPLIANCE[expected]
                    or scene in ("washer_top", "washer_front")
                    and expected != scene
                )
            )
            or (q.brand and q.brand != product["brand"])
            or (stated and stated != APPLIANCE[expected])
            or (raw.get("brand") and raw["brand"] != product["brand"])
            or q.model
        ):
            return Reading(
                "conflict",
                "Mã máy trên tem chưa khớp với thông tin khác. Hãy kiểm tra lại thiết bị.",
            )
        photo = enrich(Reading("retake", RETAKE), scene, [], [])
        return replace(
            photo,
            product=product["model"],
            unsupported=True,
            name=SCENES[expected].capitalize(),
            device=APPLIANCE[expected],
            message=f"Mình đọc được mã {product['model']}. Bạn đối chiếu trên tem trước khi mở tài liệu nhé.",
        )
    if (
        visual
        and trusted
        and not q.brand
        and not q.model
        and not raw.get("model")
        and raw.get("brand") in DEVICE
        and DEVICE[raw["brand"]] != visual
    ):
        photo = enrich(Reading("retake", RETAKE), scene, [], [])
        name = raw["brand"]
        return replace(
            photo,
            unsupported=True,
            message=photo.message.split(".")[0]
            + f". Mình thấy chữ {name} nhưng hiện chưa có tài liệu cho {visual} {name}. Bạn kiểm tra lại tên hãng và model trên tem nhé.",
        )
    scan = interpret(raw, q, llm and not trusted)
    if visual and scan.brand and DEVICE[scan.brand] != visual:
        return Reading(
            "conflict",
            "Tên hãng trên ảnh chưa khớp với loại máy nhận được. Hãy kiểm tra tem thiết bị.",
        )
    if enhanced:
        supplied = (
            q.codes
            if q.codes
            and (
                not isinstance(raw, dict) or not set(q.codes) <= set(assess(raw).codes)
            )
            else ()
        )
        photo = enrich(scan, scene, region, glyphs, typed=supplied)
        if trusted and scan.status == "retake":
            if raw.get("extended"):
                full = raw["extended"]
                return replace(
                    photo,
                    message=f"Mình thấy dòng mã {full}. Tài liệu hiện có chưa đủ để giải thích toàn bộ mã kèm phần sau dấu gạch ngang. Bạn giữ nguyên cả dãy khi báo cho hãng nhé.",
                )
            if raw.get("numeric"):
                return replace(
                    photo,
                    message="Mình thấy một dãy số. Đây có thể là thời gian hoặc nhiệt độ. Bạn có thể khoanh vùng mã đang sáng hoặc kể hiện tượng của máy nhé.",
                )
        return photo
    return scan


def interpret(raw, q, llm):
    if not isinstance(raw, dict):
        return Reading("retake", RETAKE)
    model = str(raw.get("model") or "").upper().strip()
    if model.endswith("/SV") and model[:-3] in MODELS:
        model = model[:-3]
        raw = {**raw, "model": model}
    if model in MODELS:
        model_brand = BOOKS[MODELS[model]]["brand"]
        if (
            raw.get("brand")
            and str(raw["brand"]).lower() in {b.lower() for b in DEVICE}
            and str(raw["brand"]).lower() != model_brand.lower()
        ):
            return Reading(
                "conflict",
                "Model và tên hãng đọc được chưa khớp. Hãy đối chiếu trên tem máy.",
            )
        raw = {**raw, "brand": model_brand}
    # Dùng cùng cách tách mã với assess, kể cả khi ảnh mờ hoặc có nhiều ô.
    fields = raw.get("code")
    if isinstance(fields, list):
        fields = ",".join(map(str, fields))
    tokens = assess({"code": fields}).codes
    items = [c for c in tokens if not c.isdigit() or c in ALL]
    scan = assess({**raw, "code": items}, q.brand)
    if scan.status == "conflict" or raw.get("quality") == "other":
        return scan
    if q.device and scan.brand and DEVICE[scan.brand] != q.device:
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
    if (
        q.model
        or scan.model not in MODELS
        or (llm and raw.get("quality") == "uncertain")
    ):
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
        and not any(possible(code, scan.brand) for code in visible)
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
            if (
                getattr(first, "glyphs", [])
                and len(first.codes) == len(second.codes) == 1
            ):
                a, b = first.codes[0], second.codes[0]
                if a.translate(str.maketrans("IO", "10")) == b.translate(
                    str.maketrans("IO", "10")
                ):
                    note = f"Hai lần đọc cho “{a}” và “{b}”. Chữ I và số 1 hoặc chữ O và số 0 có cùng nét trên màn hình bảy đoạn. Hãy kiểm tra lại ký tự và hãng trước khi xác nhận."
                    return replace(first, message=note), "same_segments"
                note = f"Một lần đọc thấy “{a}”, lần kia thấy “{b}”. Bạn chọn đúng mã đang thấy trên máy, hoặc khoanh lại vùng hiển thị nếu chưa rõ nhé."
                return replace(
                    first,
                    status="uncertain",
                    codes=[],
                    options=[a, b],
                    alternatives=True,
                    message=note,
                ), "review"
            return Reading(
                "conflict",
                f"Lần đầu thấy {', '.join(first.codes)}, lần đối chiếu thấy {', '.join(second.codes)}. Hãy kiểm tra lại toàn bộ mã trên máy, chụp rõ hơn hoặc gõ mã kèm hãng.",
            ), "rule"
        # Đọc trùng mã không đủ để chọn hộ hãng khi đã yêu cầu xem tem.
        if first.status == "ask_brand":
            return first, "photo_checked"
        return replace(first, model=first.model or second.model), "photo_checked"
    return replace(
        first, message="Lần đọc thứ hai chưa đủ rõ. " + first.message
    ), "rule"


def omitted_risk(reading, values, brand, docs):
    if not reading:
        return False
    shown = (
        reading.options if getattr(reading, "alternatives", False) else reading.codes
    )
    if not shown or not values or not brand:
        return False
    original = reading.brand or brand
    book = MODELS.get(reading.model)
    risk = {
        d["code"]
        for d in CODE_BOOK.values()
        if d["danger"]
        and (not original or d["brand"] == original)
        and (not book or d["book"] == book)
    }
    observed = {resolve(code, original) for code in shown}
    confirmed = {resolve(code, brand) for code in values}
    return bool((observed & risk) - (confirmed if original == brand else set()))
