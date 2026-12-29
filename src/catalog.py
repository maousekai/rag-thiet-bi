"""Ấn bản và hướng dẫn bổ sung cho web, tách khỏi bộ đo đã khóa."""

import json
import re
from dataclasses import replace
from pathlib import Path

from .answer import CALL, LEVELS, Reply
from .base import BOOKS as ORIGINAL
from .base import MODELS as ORIGINAL_MODELS
from .base import chunks
from .dialogue import stated
from .retrieve import CODES, resolve

LIBRARY = Path(__file__).with_name("library")
NEW = {
    b["book"]: b
    for b in json.loads((LIBRARY / "extra_manuals.json").read_text("utf8"))["books"]
}
EXTRA = {m: k for k, b in NEW.items() for m in b["models"]}
BOOKS = {
    **ORIGINAL,
    **{k: {**b, "models": " ".join(b["models"])} for k, b in NEW.items()},
}
MODELS = ORIGINAL_MODELS | EXTRA
FORMS = {
    k: b.get(
        "form",
        "front"
        if b["brand"] == "Electrolux"
        else "top"
        if b["device"] == "máy giặt"
        else "",
    )
    for k, b in BOOKS.items()
}
EXTENDED = {
    brand: {r["code"] for b in NEW.values() if b["brand"] == brand for r in b["codes"]}
    for brand in CODES
}
ALL_CODES = set.union(*CODES.values(), *EXTENDED.values())
ADDED = ALL_CODES - set.union(*CODES.values())
DEVICE = {b["brand"]: b["device"] for b in BOOKS.values()}


def clean_code(text):
    return text.lower().strip(" ?.!,")


def possible(code, brand):
    return resolve(code, brand) in CODES[brand] or code in EXTENDED[brand]


def read_request(text, brand="", model=""):
    """Giữ kiểm tra mâu thuẫn, kể cả khi câu mới có model ngoài bộ 10 sách đầu."""
    found = set()

    def alias(m):
        x = m.group(0).upper()
        candidate = x.split("/")[0]
        if candidate not in EXTRA and candidate.endswith("SV"):
            candidate = candidate[:-2]
        if candidate not in EXTRA:
            return m.group(0)
        if candidate != x and BOOKS[EXTRA[candidate]]["brand"] != "Samsung":
            return m.group(0)
        found.add(candidate)
        return " "

    query = re.sub(r"(?<!\w)[a-zA-Z0-9-]{5,26}(?:/[sS][vV])?(?!\w)", alias, text)
    if model in EXTRA:
        found.add(model)
        model = ""
    q = stated(query, brand, model)
    explicit = []
    for word in re.findall(r"(?<!\w)[a-zA-Z]{2,3}(?!\w)", query):
        value = word.upper()
        if value in ADDED and (
            word == value
            or value in {"DHE", "FF", "PF", "UC"}
            or word == "LoC"
            or word == "vS"
            or clean_code(query) == word.lower()
        ):
            explicit.append(value)
    if explicit:
        q = replace(q, codes=tuple(dict.fromkeys([*q.codes, *explicit])))
    if not found:
        return q
    m = next(iter(found))
    book = NEW[EXTRA[m]]
    conflict = (
        q.conflict
        or len(found) != 1
        or bool(q.model)
        or (q.brand and q.brand != book["brand"])
        or (q.device and q.device != book["device"])
    )
    raw = stated(query, book["brand"])
    return replace(
        q,
        text=text,
        brand=book["brand"],
        model=m,
        device=book["device"],
        codes=tuple(dict.fromkeys([*raw.codes, *explicit])),
        conflict=bool(conflict or raw.conflict),
    )


def refine(device):
    if device.model in MODELS:
        b = MODELS[device.model]
        return replace(
            device, brand=BOOKS[b]["brand"], kind=BOOKS[b]["device"], form=FORMS[b]
        )
    if device.brand and not device.kind:
        return replace(device, kind=DEVICE[device.brand])
    return device


def device_line(d):
    form = (
        {"front": "cửa trước", "top": "cửa trên"}.get(d.form, "") if not d.model else ""
    )
    return " ".join(x for x in [d.kind or "máy", form, d.brand, d.model] if x)


CODE_BOOK = {}
for _doc in chunks():
    if _doc["kind"] == "code":
        CODE_BOOK[_doc["book"], _doc["code"]] = _doc
for _slug, _book in NEW.items():
    for _row in _book["codes"]:
        if _row["verified"] != 1:
            raise ValueError("Mã mở rộng chưa kiểm chứng.")
        CODE_BOOK[_slug, _row["code"]] = {
            **_row,
            "id": _slug + "-code-" + _row["code"],
            "book": _slug,
            "brand": _book["brand"],
            "device": _book["device"],
            "kind": "code",
            "models": " ".join(_book["models"]),
        }


def editions(device):
    if device.model:
        return [MODELS[device.model]] if device.model in MODELS else []
    return [
        slug
        for slug, b in BOOKS.items()
        if b["brand"] == device.brand
        and (not device.form or FORMS[slug] == device.form)
    ]


def ask_edition(device, code, rows):
    hint = (
        "Tạm dừng thao tác, đừng chạy thử hoặc tự sửa. "
        if any(d["danger"] for d in rows)
        else ""
    )
    examples = list(dict.fromkeys(BOOKS[r["book"]]["models"].split()[0] for r in rows))
    detail = "Ví dụ " + " hoặc ".join(examples[:2]) + "." if examples else ""
    return Reply(
        "ask_model",
        f"{hint}Cùng mã {code} nhưng các dòng {device.brand} có hướng xử lý khác nhau. Bạn gửi mã model trên tem máy để mình tra đúng dòng nhé. {detail} Có thể che số sê-ri rồi chụp tem.",
        code=code,
    )


def handover(cards, model):
    return " · ".join(
        filter(
            None,
            [
                cards[0]["brand"],
                model or "chưa rõ model",
                ", ".join(c["code"] for c in cards),
            ],
        )
    )


def code_reply(cards, device, missing=(), symptom=False):
    cards = sorted(cards, key=lambda d: -bool(d["danger"]))
    first = cards[0]
    example = first["models"].split()[0]
    caution = any(c["danger"] for c in cards)
    stop = caution or bool(missing) or any(c["fix_level"] == "goi_tho" for c in cards)
    lines = []
    if symptom:
        lines.append("Đây là khả năng cần đối chiếu. Bạn chưa xác nhận mã trên máy.")
    if not device.model:
        lines.append(
            f"Mình đang tham khảo dòng {example}. Hãy kiểm tra đúng dòng trước khi làm theo."
        )
    for d in cards:
        lines.append(d["code"] + " · " + d["meaning"])
    if missing:
        lines.append(
            "Mình chưa có nguồn cho mã "
            + ", ".join(missing)
            + ". Tạm dừng các bước tự xử lý và liên hệ hãng."
        )
    if first["brand"] == "Panasonic":
        lines.append(
            "Một số mã có thể không áp dụng cho từng model. Hãy đối chiếu với đại lý."
        )
    if caution:
        lines.extend(
            [
                "Tránh chạm vào máy. Ngắt điện chỉ khi có thể tiếp cận thiết bị ngắt nguồn an toàn. Hãy gọi thợ hoặc trung tâm bảo hành."
            ]
        )
        if any(c["water"] for c in cards):
            lines.append("Khóa vòi cấp nước nếu có thể làm từ vị trí an toàn.")
    elif stop:
        lines.append("Bạn hãy liên hệ trung tâm bảo hành.")
    steps = (
        ()
        if stop
        else tuple(
            (d["code"] + " · " if len(cards) > 1 else "") + s
            for d in cards
            for s in d["action"].split("|")
            if s
        )
    )
    done = len(steps) if len(cards) > 1 else min(1, len(steps))
    if steps:
        lines.append("Thông báo" if first["info"] else LEVELS[first["fix_level"]])
        lines.extend(f"{i}. {step}" for i, step in enumerate(steps[:done], 1))
        if done == len(steps) and not first["info"]:
            lines.append(CALL)
    return Reply(
        "answer",
        "\n".join(lines),
        first["code"],
        first["page"],
        int(caution),
        first["book"],
        device.model,
        "goi_tho" if stop else first["fix_level"],
        cards=cards,
        steps=steps,
        completed=done,
        method="edition",
    )


def codes_for(device, codes, *, symptom=False):
    """Chỉ để lõi cũ xử lý khi tất cả nguồn đều thuộc phạm vi cũ và đúng dòng."""
    if not codes or not device.brand:
        return None
    books = editions(device)
    if not device.model and device.brand == "Electrolux" and list(codes) == ["LOC"]:
        return Reply(
            "ask_model",
            "LoC có thể là thông báo khóa trẻ em. Tổ hợp phím tùy dòng máy. Bạn gửi giúp mình tên model trên tem để mình chỉ đúng phím nhé.",
            code="LOC",
        )
    found = []
    missing = []
    pending = None
    extended = False
    for raw in dict.fromkeys(codes):
        code = raw if raw in EXTENDED[device.brand] else resolve(raw, device.brand)
        rows = [CODE_BOOK[b, code] for b in books if (b, code) in CODE_BOOK]
        if not rows:
            missing.append(raw)
            continue
        if (
            not device.model
            and len(rows) > 1
            and (
                len({bool(d["danger"]) for d in rows}) > 1
                or (device.brand, code)
                in {
                    ("Samsung", "LC"),
                    ("LG", "AE"),
                    ("Panasonic", "H31"),
                    ("Panasonic", "H51"),
                    ("Panasonic", "H50"),
                }
            )
        ):
            pending = ask_edition(device, code, rows)
            continue
        found.append(rows[0])
        extended |= rows[0]["book"] in NEW
    if pending and not any(d["danger"] for d in found):
        return pending
    if not found:
        if device.model in EXTRA or device.form:
            return Reply(
                "not_found",
                f"Mình chưa tìm thấy mã {', '.join(missing)} trong hướng dẫn của {device_line(device)}. Bạn kiểm tra lại ký tự, gửi ảnh màn hình hoặc hỏi hãng giúp mình nhé.",
            )
        return None
    if pending:
        missing.append(pending.code)
    if not extended and not pending and not device.form:
        return None
    if (
        not extended
        and not pending
        and all(
            r["book"]
            == next(
                (
                    b
                    for b, v in ORIGINAL.items()
                    if v["brand"] == device.brand and (b, r["code"]) in CODE_BOOK
                ),
                None,
            )
            for r in found
        )
    ):
        return None
    if len({r["book"] for r in found}) > 1 and not any(r["danger"] for r in found):
        return ask_edition(device, ", ".join(codes), found)
    return code_reply(found, device, missing, symptom)


def continue_card(reply, solved):
    if solved:
        return replace(
            reply,
            status="solved",
            text="Tốt rồi, máy đã hết báo. Nếu mã xuất hiện lại, hãy liên hệ trung tâm bảo hành nhé.",
        )
    if reply.completed < len(reply.steps):
        count = reply.completed + 1
        message = f"Bước tiếp theo · {reply.code}\n{count}. {reply.steps[count - 1]}"
        if count == len(reply.steps) and not reply.cards[0]["info"]:
            message += "\n" + CALL
        return replace(reply, completed=count, text=message)
    return replace(
        reply,
        status="handoff",
        text="Bạn đã xem hết các bước có thể thử. Hãy dừng và báo trung tâm bảo hành.\n"
        + handover(reply.cards, reply.model)
        + "\nCác bước đã hướng dẫn, bạn nói rõ phần nào đã thử nhé.\n"
        + " ".join(reply.steps),
    )
