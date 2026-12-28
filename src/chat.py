"""Các lượt hội thoại nối với nhau bằng mã ngẫu nhiên. Không giữ ảnh trong phiên."""

import base64
import binascii
import re
import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import asdict, dataclass
from io import BytesIO

from PIL import Image, ImageOps

from .answer import Assistant, Reply
from .base import BOOKS, BRANDS, ROOT, plain
from .interaction import Interaction, normalize_display
from .retrieve import parse_query
from .vision import Reading

EXPIRED = "Lượt tra cứu đã hết hạn. Hãy gửi lại câu hỏi hoặc ảnh để đối chiếu từ đầu."
HELP = (
    "Mình có thể tra mã lỗi, giải thích hiện tượng và đọc ảnh màn hình máy giặt hoặc điều hòa. "
    "Bạn cho mình biết hãng và điều đang xảy ra nhé."
)
GREETINGS = {
    "xin chao",
    "chao",
    "chao ban",
    "hi",
    "alo",
    "hello",
    "tro giup",
    "ban lam duoc gi",
    "ban la ai",
}
YES = {
    "roi",
    "het",
    "het roi",
    "da het loi",
    "da het",
    "het loi",
    "duoc roi",
    "xong roi",
    "het loi roi",
}
NO = {
    "chua",
    "chua het",
    "chua het loi",
    "van loi",
    "van bi",
    "van vay",
    "van con loi",
    "van chua het",
    "buoc tiep theo",
    "tiep tuc",
    "tiep",
}
ACTIONS = {"lookup", "pages", "photo", "sample", "confirm", "yes", "no", "blink"}


@dataclass
class Context:
    created: float
    reply: Reply
    question: str = ""
    reading: Reading | None = None
    action: str = "lookup"


def reference(book, page, model):
    row = BOOKS[book]
    title = row["title"]
    if model and model in row["models"].split() and model != "EWF8025DGWA":
        title = f"HDSD {row['device']} {row['brand']} · {model}"
    return {"title": title, "page": page, "url": row["url"] + f"#page={page}"}


def display(reply, turn, reading=None):
    # Đường dẫn chỉ lấy từ danh mục nội bộ. Giao diện hiển thị dữ liệu dưới dạng văn bản.
    text = re.sub(r"\[HDSD [^\]\n]+, trang \d+\]", "", reply.text).strip()
    if reply.status == "answer" and reply.danger and reply.cards:
        symbols = ", ".join(x["code"] or x["meaning"] for x in reply.cards)
        description = " · ".join(
            x for x in (reply.cards[0]["brand"], reply.model, symbols) if x
        )
        text += "\nThông tin báo cho kỹ thuật viên\n" + description
    return {
        "turn": turn,
        "text": text,
        "status": reply.status,
        "danger": bool(reply.danger),
        "model": reply.model,
        "level": reply.fix_level,
        "method": reply.method,
        "can_follow": bool(
            reply.status == "answer" and not reply.danger and reply.steps
        ),
        "reading": asdict(reading) if reading else None,
        "refs": [reference(book, page, reply.model) for book, page in reply.sources],
    }


def decode_image(encoded):
    if not isinstance(encoded, str) or not 0 < len(encoded) <= 5_600_000:
        raise ValueError(
            "Hãy chọn ảnh JPEG, PNG hoặc WebP nhỏ hơn 4 MB sau khi thu gọn."
        )
    try:
        raw = base64.b64decode(encoded, validate=True)
        with Image.open(BytesIO(raw), formats=["JPEG", "PNG", "WEBP"]) as image:
            if image.width * image.height > 12_000_000 or getattr(
                image, "is_animated", False
            ):
                raise ValueError("Hãy chọn một ảnh tĩnh tối đa 12 megapixel.")
            image = ImageOps.exif_transpose(image)
            if "A" in image.getbands() or "transparency" in image.info:
                # Đồng nhất với nền trắng của canvas trước khi trình duyệt gửi ảnh.
                rgba = image.convert("RGBA")
                image = Image.new("RGB", rgba.size, "white")
                image.paste(rgba, mask=rgba.getchannel("A"))
            else:
                image = image.convert("RGB")
            image.thumbnail((1280, 1280))
            image.info.clear()
            return image
    except (binascii.Error, OSError, Image.DecompressionBombError, SyntaxError):
        raise ValueError(
            "Không đọc được ảnh. Hãy chọn một ảnh JPEG, PNG hoặc WebP khác."
        ) from None


def field(data, key, limit, default=""):
    value = data.get(key, default)
    if not isinstance(value, str) or len(value) > limit:
        raise ValueError("Nội dung quá dài hoặc không đúng định dạng.")
    return value.strip()


class Chat:
    def __init__(self, assistant, *, clock=time.monotonic, ttl=3600, limit=160):
        self.ui = Interaction(assistant)
        fast = Assistant()
        self.modes = {
            "quick": Interaction(fast),
            "balanced": self.ui,
            "careful": Interaction(assistant, compare=fast),
        }
        self.clock, self.ttl, self.limit = clock, ttl, limit
        self.history = OrderedDict()
        self.lock = threading.Lock()

    def forget(self, token):
        with self.lock:
            self.history.pop(token, None)

    def _previous(self, token):
        with self.lock:
            while (
                self.history
                and next(iter(self.history.values())).created + self.ttl <= self.clock()
            ):
                self.history.popitem(last=False)
            return self.history.get(token)

    def _save(self, reply, question="", reading=None, action="lookup"):
        token = secrets.token_urlsafe(24)
        with self.lock:
            while len(self.history) >= self.limit:
                self.history.popitem(last=False)
            # Câu hỏi cũ chỉ cần cho lượt bổ sung hãng.
            self.history[token] = Context(
                self.clock(),
                reply,
                question if reply.status == "ask_brand" else "",
                reading,
                action,
            )
        return display(reply, token, reading)

    def turn(self, data):
        if not isinstance(data, dict):
            raise TypeError("Thiếu thông tin tra cứu.")
        action = field(data, "action", 20, "lookup")
        if action not in ACTIONS:
            raise ValueError("Thao tác không hợp lệ.")
        text = normalize_display(field(data, "text", 1200))
        brand = field(data, "brand", 40)
        model = field(data, "model", 60).upper()
        codes = field(data, "codes", 100)
        prev = self._previous(field(data, "previous", 80))
        if (
            prev
            and prev.reply.status == "emergency"
            and "không bật/tắt" in prev.reply.text
        ):
            return self._save(prev.reply)
        if stop := self.ui.warning(text, brand, model, codes):
            return self._save(stop)
        effort = field(data, "effort", 16, "balanced")
        if effort not in self.modes:
            raise ValueError("Hãy chọn mức xử lý có trong cài đặt.")
        ui = self.modes[effort]
        if brand and brand not in BRANDS:
            raise ValueError("Hãy chọn một hãng được hỗ trợ.")
        if (prev and prev.reply.danger) or data.get("afterDanger") is True:
            if prev and prev.reply.status in {"emergency", "stop"}:
                return self._save(prev.reply)
            return self._save(
                Reply(
                    "stop",
                    "Không tiếp tục tự xử lý thiết bị này. Hãy báo tình trạng cho kỹ thuật viên. Để tra thiết bị khác, mở cuộc trò chuyện mới.",
                    danger=1,
                )
            )
        if action in {"photo", "sample", "confirm", "blink", "yes", "no"} and (
            risk := ui.caption_warning(text, brand, model)
        ):
            return self._save(risk)
        normalized = " ".join(re.findall(r"[a-z0-9]+", plain(text)))
        if action in {"yes", "no"} and text:
            if normalized in YES | NO:
                action = "yes" if normalized in YES else "no"
            else:
                action = "lookup"
        if action == "lookup":
            if normalized in GREETINGS:
                return self._save(Reply("help", HELP))
            if normalized in {"cam on", "cam on ban", "thanks", "thank you"}:
                return self._save(
                    Reply(
                        "help",
                        "Rất vui được hỗ trợ bạn. Nếu cần tra máy khác, hãy gửi hãng và mã hiển thị trên máy.",
                    )
                )
            if normalized in YES | NO and prev and prev.reply.status == "answer":
                action = "yes" if normalized in YES else "no"
        if action in {"yes", "no", "confirm"} and not prev:
            return display(Reply("expired", EXPIRED), "")
        if action in {"yes", "no"}:
            if (
                prev.reply.status != "answer"
                or not prev.reply.steps
                or prev.reply.danger
            ):
                return display(Reply("expired", EXPIRED), "")
            device = prev.reply.cards[0] if prev.reply.cards else {}
            if (brand and brand != device.get("brand")) or (
                model and model != prev.reply.model
            ):
                return self._save(
                    Reply(
                        "not_found",
                        "Thiết bị đã thay đổi. Hãy hỏi lại kèm hãng và mã đang hiện trên máy.",
                    )
                )
            reply = ui.advance(prev.reply, action == "yes", text, model, codes)
            payload = self._save(reply)
            if reply.status == "answer" and reply.completed > prev.reply.completed:
                # Lượt trước đã hiển thị các bước cũ. Chỉ hiện thao tác vừa đến lượt.
                lines = payload["text"].splitlines()
                start = next(
                    (
                        i
                        for i, s in enumerate(lines)
                        if s.startswith(f"{reply.completed}. ")
                    ),
                    None,
                )
                if start is not None:
                    title = "Bước tiếp theo" + (
                        " · " + reply.code if reply.code else ""
                    )
                    payload["text"] = "\n".join([title, *lines[start:]])
            return payload
        if action == "confirm":
            return self._save(ui.commit(prev.reading, brand, model, codes, text))
        if action in {"photo", "sample"}:
            if action == "sample":
                with Image.open(ROOT / "examples/panel.png") as source:
                    image = source.copy()
            else:
                image = decode_image(data.get("image"))
            reading, reply = ui.read(image, brand, text, model, backup=True)
            return self._save(reply, reading=reading)
        if action == "blink":
            if prev and prev.reading and prev.reading.status == "blink":
                model = model or prev.reading.model
                brand = brand or prev.reading.brand
            return self._save(
                ui.blink(brand, text, model), (text + " đèn nháy").strip()
            )
        if prev and prev.reply.status == "ask_brand" and prev.question:
            # Chỉ nối khi người dùng đang trả lời câu hỏi về hãng, không gán lại mã cho máy mới.
            q = parse_query(text, brand, model)
            if (
                q.brand
                and not q.conflict
                and not q.codes
                and (
                    not text
                    or normalized
                    in {
                        q.brand.lower(),
                        f"hang {q.brand.lower()}",
                        f"may {q.brand.lower()}",
                        f"cua {q.brand.lower()}",
                        f"may cua {q.brand.lower()}",
                        f"la {q.brand.lower()}",
                        q.model.lower(),
                        "sam sung",
                        "ss",
                        "pana",
                    }
                )
            ):
                text, brand, model, action = (
                    prev.question,
                    q.brand,
                    q.model,
                    prev.action,
                )
        reply = (ui.pages if action == "pages" else ui.lookup)(text, brand, model)
        return self._save(reply, text, action=action)
