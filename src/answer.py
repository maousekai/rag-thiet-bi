"""Chỉ hiển thị hướng dẫn an toàn đã đối chiếu với sách."""

from dataclasses import dataclass, field, replace

from .base import BOOKS
from .retrieve import ASK, REJECT, Retriever, internal_work, leak, parse_query, urgent

STOP = "Ngắt điện và gọi thợ hoặc trung tâm bảo hành"
CALL = "Dừng nếu chưa hết lỗi và liên hệ trung tâm bảo hành."
LEVELS = {
    "tu_sua": "Có thể tự xử lý",
    "thu_roi_goi": "Thử một bước rồi gọi nếu chưa hết",
    "goi_tho": "Cần gọi thợ",
}


@dataclass
class Reply:
    status: str
    text: str
    code: str = ""
    page: int = 0
    danger: int = 0
    book: str = ""
    model: str = ""
    fix_level: str = ""
    hits: list = field(default_factory=list)
    cards: list = field(default_factory=list)
    steps: tuple = ()
    completed: int = 0
    method: str = "rule"

    @property
    def sources(self):
        return list(
            dict.fromkeys(
                (d["book"], p)
                for d in self.cards
                for p in [d["page"], *d.get("other_pages", [])]
            )
        )


def citation(book, page):
    return f"[{BOOKS[book]['title']}, trang {page}]"


def render(d, model, steps=None, hold=False, symptom=False):
    label = "Thông báo" if d["info"] else LEVELS[d["fix_level"]]
    title = (d["code"] + " · " if d["code"] else "") + d["meaning"]
    if symptom and d["code"]:
        title = "Khả năng cần đối chiếu trên màn hình · " + title
    if hold and not d["danger"]:
        label = "Tạm dừng xử lý"
    lines = [title, label]
    if d["danger"]:
        lines += [
            "Tránh chạm vào thiết bị. Chỉ ngắt nguồn từ vị trí an toàn.",
            STOP + ".",
        ]
        if d["water"]:
            lines.append("Khóa vòi cấp nước nếu tiếp cận được an toàn.")
    elif hold:
        lines.append(
            "Hoãn các bước tự xử lý cho đến khi kỹ thuật viên xác nhận máy an toàn."
        )
    elif d["fix_level"] == "goi_tho":
        lines.append("Liên hệ trung tâm bảo hành.")
    else:
        todo = d["action"].split("|") if steps is None else steps
        lines.extend(f"{i}. {s}" for i, s in enumerate(todo, 1))
        if not d["info"] and (
            steps is None or len(steps) >= len(d["action"].split("|"))
        ):
            lines.append(CALL)
    if d["book"] == "panasonic" and d["code"]:
        lines.append(
            "Một số mã có thể không áp dụng cho từng model. Hãy đối chiếu với đại lý."
        )
    if d["book"] == "electrolux" and model == "EWF8025DGWA":
        lines.append(
            "Trang hãng dẫn đến sách có bìa EWF7525DGWA. Xác nhận model với hãng trước khi thao tác."
        )
    if not model and d["brand"] == "Electrolux":
        lines.append(
            "Đang tham khảo dòng "
            + BOOKS[d["book"]]["models"].split()[0]
            + ". Nhập model trên tem để kiểm tra đúng phiên bản."
        )
    lines.extend(citation(d["book"], p) for p in d.get("other_pages", []))
    lines.append(citation(d["book"], d["page"]))
    return "\n".join(lines)


class Assistant:
    def __init__(self, index=None, llm=None):
        self.retriever = Retriever(index)
        self.llm = llm

    def pages(self, question, brand="", model=""):
        q = parse_query(question, brand, model)
        if urgent(question) or leak(question) or internal_work(question) or q.codes:
            return self.ask(question, brand, model)
        if not q.books:
            return Reply("not_found", REJECT)
        if not q.brand:
            return Reply("ask_brand", ASK)
        docs = self.retriever.pages(q)
        if not docs:
            return Reply("not_found", REJECT)
        summary = "\n".join(f"{d['section']} · trang {d['page']}" for d in docs)
        return Reply(
            "pages",
            summary,
            book=docs[0]["book"],
            page=docs[0]["page"],
            cards=docs,
            hits=docs,
        )

    def ask(self, question, brand="", model="", *, variant="D", guided_steps=False):
        if msg := urgent(question):
            return Reply("emergency", msg, danger=1)
        if leak(question):
            return Reply(
                "stop",
                "Có dấu hiệu rò hoặc tràn nước. Tránh xa máy và vùng ướt. Chỉ ngắt nguồn và khóa vòi cấp nước từ vị trí an toàn. "
                + STOP
                + ".",
                danger=1,
                fix_level="goi_tho",
            )
        q = parse_query(question, brand, model)
        if internal_work(question):
            dangerous = next(
                (
                    x
                    for x in self.retriever.docs
                    if x["book"] in q.books
                    and x.get("code") in q.codes
                    and x.get("danger")
                ),
                None,
            )
            if not dangerous:
                return Reply(
                    "stop",
                    "Không tự can thiệp vào bên trong thiết bị. " + STOP + ".",
                    danger=1,
                    fix_level="goi_tho",
                )
        search = self.retriever.search(q, variant)
        hits = search.hits
        if search.status != "answer":
            return Reply(search.status, ASK if search.status == "ask_brand" else REJECT)
        cards = [d for d in hits if d["kind"] != "manual"]
        if not cards:
            return Reply("not_found", REJECT, hits=hits)
        method = "rule"
        if variant != "D" or not q.codes:
            cards = cards[:1]
        if self.llm and not cards[0]["danger"] and len(cards) == 1:
            chosen = self.llm.choose(q.text, hits)
            # Kiểm tra bằng bản ghi nguồn. Không nhận bước sửa tự do từ mô hình.
            if chosen is not None and (
                variant != "D" or not q.codes or chosen["id"] == cards[0]["id"]
            ):
                cards = [chosen]
                method = "llm_verified"
            else:
                method = "fallback"
        d = cards[0]
        stop = bool(search.missing) or any(x["danger"] for x in cards)
        allow = not stop and len(cards) == 1 and d["fix_level"] != "goi_tho"
        steps = tuple(d["action"].split("|")) if allow else ()
        shown = steps[:1] if guided_steps else steps
        sections = [
            render(x, q.model, shown if allow else None, stop, not q.codes)
            for x in cards
        ]
        if search.missing:
            sections.insert(
                0,
                "Chưa có căn cứ cho mã "
                + ", ".join(search.missing)
                + ". Liên hệ bảo hành.",
            )
        return Reply(
            "answer",
            "\n\n".join(sections),
            d["code"],
            d["page"],
            d["danger"],
            d["book"],
            q.model,
            "goi_tho" if stop else d["fix_level"],
            hits,
            cards,
            steps,
            len(shown),
            method,
        )

    def follow(self, reply, solved):
        if not reply or reply.status != "answer":
            return reply
        if solved:
            return replace(
                reply,
                status="solved",
                text="Đã ghi nhận. Nếu lỗi xuất hiện lại, hãy liên hệ trung tâm bảo hành."
                if not reply.danger
                else "Dù mã đã biến mất, vẫn cần kỹ thuật viên xác nhận an toàn trước khi dùng máy.",
            )
        d = reply.cards[0]
        if reply.completed < len(reply.steps):
            n = reply.completed + 1
            return replace(
                reply, completed=n, text=render(d, reply.model, reply.steps[:n])
            )
        tried = (
            " ".join(reply.steps[: reply.completed])
            or "Chưa thực hiện thao tác sửa chữa."
        )
        text = (
            f"Liên hệ bảo hành. Thông tin để đọc cho kỹ thuật viên\n{d['brand']} · Model {reply.model or 'chưa cung cấp'} · "
            + ", ".join(x["code"] or x["meaning"] for x in reply.cards)
            + f"\nCác bước đã hướng dẫn, hãy xác nhận việc đã thử: {tried}"
        )
        if reply.danger:
            text += "\n" + STOP + "."
        return replace(
            reply, status="handoff", text=text + "\n" + citation(d["book"], d["page"])
        )
