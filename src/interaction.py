"""Quy tắc khi chuyển giữa các thao tác của người dùng."""

import re
from dataclasses import replace

from .answer import STOP, Assistant, Reply
from .base import nfc, plain
from .catalog import ALL_CODES, DEVICE, codes_for, read_request, refine
from .dialogue import Device
from .led import focused
from .panel import compare_scans, omitted_risk, on_screen
from .retrieve import EMERGENCY, REJECT, internal_work, leak, parse_query, urgent
from .safety_bilingual import classify_safety
from .vision import blink, confirm


def normalize_display(text):
    """Một số bàn phím chèn gạch ngang giữa chữ cái và số trên đèn LED."""

    def known(match):
        code = (match[1] + match[2]).upper()
        return code if code in ALL_CODES else match[0]

    return re.sub(r"(?<![\w-])([A-Za-z])[-–]([0-9]{1,2})(?![\w-])", known, text or "")


def touched(clean):
    contact = r"\b(?:so|ro vao|cham|dung vao|dung may|vo may|dung tay|tay nam)\b"
    shock = r"\b(?:bi giat|giat minh|thay te|bi te|te te|te ran|te nhe|te nguoi|te dau ngon|ran tay)\b"
    return re.search(
        contact + r".{0,46}" + shock + "|" + shock + r".{0,46}" + contact, clean
    )


class Interaction:
    def __init__(self, assistant, *, compare=None):
        self.assistant = assistant
        self.compare = compare

    def warning(self, *values):
        text = " ".join(v for v in values if v)
        raw = nfc(text).lower()
        # Giữ dấu khi phân biệt từ khôi phục với khói thật.
        raw = re.sub(r"\bkhôi phục\b", "đặt lại", raw)
        clean = plain(raw)
        # Khí dễ cháy được ưu tiên để không khuyên thao tác công tắc.
        if re.search(r"\b(?:ro(?: ri)?|xi|mui)\s+(?:khi(?: gas?)?|gas?)\b", clean):
            return Reply(
                "emergency",
                urgent("mùi gas").replace(
                    "Không chạm vào máy,",
                    "Đừng dùng điều khiển để bật hay tắt máy. Không chạm vào máy,",
                ),
                danger=1,
            )
        if re.search(
            r"\b(?:phich cam|o cam|o dien|day nguon|day dien).{0,20}(?:nong ran|nong bong|nong bat thuong|chay xem)\b",
            clean,
        ):
            return Reply("emergency", EMERGENCY, danger=1)
        if msg := urgent(raw):
            return Reply("emergency", msg, danger=1)
        if touched(" ".join(clean.split())):
            return Reply("emergency", EMERGENCY, danger=1)
        if re.search(r"\b(?:bị|như|thấy|đang|gây)\s+giật(?: nhẹ)?\b", raw) or re.search(
            r"\b(?:(?:so|cham|dung vao|vo may).{0,32}(?:bi giat|thay te|bi te|te ran|te nhe)|dien (?:tren|o|ra) vo|nhiem dien|dien truyen ra)\b",
            clean,
        ):
            return Reply("emergency", EMERGENCY, danger=1)
        # "Nút nguồn" trên bảng điều khiển khác với "nứt nguồn" sau khi bỏ dấu.
        if re.search(
            r"\b(?:cay (?:cua|nap|khoa|chot|bang)|thao (?:chot|khoa|op|cai op|cam bien)|noi tat|pha khoa|mo cua cuong buc|ep (?:nap|cua)|vo hieu hoa cam bien)\b",
            clean,
        ):
            return Reply(
                "stop",
                "Đừng cạy cửa, tháo vỏ hay can thiệp vào khóa. Hãy dừng thao tác và liên hệ trung tâm bảo hành.",
                danger=1,
            )
        internal = re.sub(r"\bnút nguồn\b", "phím nguồn", raw)
        internal = re.sub(
            r"\btự (?:bật|chạy|khởi động)(?: lại)? sau (?:khi )?mất điện\b",
            "tự chạy lại khi có điện",
            internal,
        )
        if leak(text) or internal_work(internal):
            return self.assistant.ask(text)
        bilingual = classify_safety(text)
        if bilingual.danger:
            return Reply(
                bilingual.status,
                bilingual.message,
                danger=1,
                fix_level="goi_tho",
            )
        return None

    def caption_warning(self, text, brand="", model=""):
        if not text:
            return None
        q = read_request(text, brand or "", model or "")
        if q.conflict:
            q = read_request(text)
        if q.brand and q.codes:
            device = refine(Device(q.brand, q.model, kind=q.device))
            extra = codes_for(device, q.codes)
            if extra and (extra.danger or extra.status == "ask_model"):
                return extra
        if (
            q.brand
            and q.codes
            and any(
                d["kind"] == "code"
                and d["code"] in q.codes
                and d["book"] in q.books
                and d["danger"]
                for d in self.assistant.retriever.docs
            )
        ):
            return self.assistant.ask(text, q.brand, q.model)
        return None

    def guided(self, operation):
        """Nếu dịch vụ gián đoạn, giữ phần đã được soát trong sách. Không dùng khi chấm."""
        try:
            reply = operation(self.assistant)
        except (RuntimeError, ValueError, KeyError, OSError, IndexError, TypeError):
            if not self.assistant.llm:
                raise
            r = operation(Assistant(self.assistant.retriever.index))
            reply = replace(r, method="offline")
        if self.compare is not None and reply.status == "answer" and not reply.danger:
            other = operation(self.compare)
            if other.danger:
                return other
            if [d["id"] for d in reply.cards] != [d["id"] for d in other.cards]:
                return Reply(
                    "ask_detail",
                    "Hai cách tra chưa tìm được cùng một kết quả. Hãy gửi thêm model và mã hiển thị, hoặc chụp rõ màn hình để đối chiếu.",
                )
            if reply.method != "offline":
                reply = replace(reply, method="cross_checked")
        if (
            reply.status == "answer"
            and len(reply.cards) > 1
            and not reply.danger
            and reply.fix_level != "goi_tho"
            and all(d["fix_level"] != "goi_tho" for d in reply.cards)
        ):
            steps = tuple(
                f"{d['code']} · {s}"
                for d in reply.cards
                for s in d["action"].split("|")
                if s
            )
            return replace(reply, steps=steps, completed=len(steps))
        return reply

    def lookup(self, text, b="", m=""):
        text = normalize_display(text)
        if stop := self.warning(text, m):
            return stop
        if not text.strip():
            return Reply("pending", "Hãy nhập mã lỗi hoặc mô tả hiện tượng.")
        if re.search(r"\bden\b.*\b(nhay|chop)\b|\b(nhay|chop)\b.*\bden\b", plain(text)):
            q = parse_query(text, b or "", m or "")
            if not q.codes and "power" not in text.lower():
                return self.blink(b, text, m)
        return self.guided(lambda a: a.ask(text, b or "", m or "", guided_steps=True))

    def pages(self, text, b="", m=""):
        return self.warning(text, m) or self.guided(
            lambda a: a.pages(text or "", b or "", m or "")
        )

    def blink(self, brand, text="", model="", *values):
        if stop := self.warning(text, model, *values) or self.caption_warning(
            text, brand, model
        ):
            return stop
        q = parse_query(text or "", brand or "", model or "")
        if not q.books:
            return Reply("not_found", REJECT)
        if q.codes:
            return self.lookup(text, brand, model)
        if not q.brand:
            return Reply(
                "ask_brand",
                "Đèn của máy hãng nào đang nháy? Hãy chọn hãng để kiểm tra đúng cách xem mã.",
            )
        info = {"Panasonic": ("panasonic", 18), "Daikin": ("daikin", 73)}.get(q.brand)
        cards = [{"book": info[0], "page": info[1]}] if info else []
        return Reply("blink", blink(q.brand), cards=cards)

    def read(self, im, b, text, model="", *, backup=False, enhanced=False):
        if stop := self.warning(text, model) or self.caption_warning(text, b, model):
            return None, stop
        attempts = [self.assistant.llm]
        if backup and attempts[0] is not None:
            attempts.append(None)
        for index, model_client in enumerate(attempts):
            try:
                reading = on_screen(
                    im,
                    model_client,
                    b or "",
                    model or "",
                    text or "",
                    enhanced=enhanced,
                )
            except (ValueError, RuntimeError, KeyError, IndexError, OSError, TypeError):
                continue
            method = "ocr_backup" if index else "rule"
            if (
                self.compare is not None
                and model_client is not None
                and reading.status in {"ask_brand", "confirm", "uncertain"}
            ):
                try:
                    # Nếu đã xác định được dãy LED, nhờ mô hình đọc độc lập
                    # đúng vùng đó. Không đưa cả lời nhắn vào lần đối chiếu.
                    bounds = getattr(reading, "region", [])
                    if (
                        enhanced
                        and bounds
                        and len(reading.codes) == 1
                        and getattr(reading, "glyphs", None)
                    ):
                        zoom = focused(im, bounds)
                        second = on_screen(zoom, model_client, b or "", model or "", "")
                    else:
                        second = on_screen(
                            im,
                            None,
                            b or "",
                            model or "",
                            "" if enhanced else text or "",
                        )
                    reading, method = compare_scans(reading, second)
                except (
                    ValueError,
                    RuntimeError,
                    KeyError,
                    IndexError,
                    OSError,
                    TypeError,
                ):
                    reading = replace(
                        reading, message="OCR chưa thể đối chiếu. " + reading.message
                    )
            return reading, Reply("pending", reading.message, method=method)
        return None, Reply(
            "pending", "Không thể đọc ảnh lúc này. Hãy tra bằng chữ hoặc thử ảnh khác."
        )

    def commit(self, x, b, m, c, text):
        if stop := self.warning(text, m, c) or self.caption_warning(text, b, m):
            return stop
        if not x:
            return Reply("pending", "Hãy đọc ảnh trước khi xác nhận.")
        values = [
            s.strip().replace(" ", "").upper()
            for s in re.split("[,;/]", c or "")
            if s.strip()
        ]
        if omitted_risk(x, values, b or x.brand, self.assistant.retriever.docs):
            return Reply(
                "stop",
                "Một mã có thể nguy hiểm đã bị bỏ khỏi danh sách. Không tự xử lý. Hãy chụp rõ toàn bộ bảng hiển thị và báo cho kỹ thuật viên. "
                + STOP
                + ".",
                danger=1,
            )
        brand = b or x.brand
        model = (m or x.model or "").strip().upper()
        if (
            x.status in {"confirm", "ask_brand", "uncertain"}
            and brand
            and values
            and all(re.fullmatch("[A-Z0-9]{2,3}", s) for s in values)
        ):
            q = read_request(" ".join("mã " + s for s in values), brand, model)
            if q.conflict or (
                getattr(x, "device", "") and x.device != DEVICE.get(brand)
            ):
                return Reply("not_found", REJECT)
            result = codes_for(refine(Device(brand, q.model)), values)
            if result:
                return result
        return self.guided(
            lambda a: confirm(
                x,
                a,
                True,
                b or "",
                values,
                (m or x.model or "").strip().upper(),
                guided_steps=True,
            )
        )

    def advance(self, r, solved, *values):
        return (
            self.warning(*values)
            or self.caption_warning(" ".join(v for v in values if v))
            or self.assistant.follow(r, solved)
        )
