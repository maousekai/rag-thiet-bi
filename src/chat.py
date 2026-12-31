"""Các lượt hội thoại nối với nhau bằng mã ngẫu nhiên. Không giữ ảnh trong phiên."""

import base64
import binascii
import re
import secrets
import threading
import time
from collections import OrderedDict
from dataclasses import asdict, dataclass, replace
from dataclasses import field as dc_field
from io import BytesIO

from PIL import Image, ImageOps

from .advice import clarify, denied_example, partial_model, remote_stop, wait_for_model
from .answer import Assistant, Reply
from .base import BRANDS, ROOT, plain
from .bilingual_cards import localize_reply
from .bilingual_nlu import EN_GREETINGS, EN_NO, EN_YES, english_help_message
from .catalog import (
    ALL_CODES,
    BOOKS,
    DEVICE,
    EXTRA,
    FORMS,
    MODELS,
    codes_for,
    continue_card,
    device_line,
    possible,
    read_request,
    refine,
)
from .dialogue import (
    Device,
    cabinet,
    clean,
    follow_words,
    general,
    identity,
    needs_model,
    new_machine,
    question_for,
    requests_copy,
    spoken,
    topic,
    update_device,
)
from .eyes import APPLIANCE, FORM
from .guides import BY_BOOK, bare, guide, render_guide, suggestions
from .interaction import Interaction, normalize_display
from .products import PRODUCTS, find_models, verified_book
from .retrieve import REJECT, symptom_hint
from .scene import SCENES
from .vision import Reading

EXPIRED = "Lượt tra cứu đã hết hạn. Hãy gửi lại câu hỏi hoặc ảnh để đối chiếu từ đầu."
HELP = (
    "Mình có thể tra mã lỗi, giải thích hiện tượng và nhận diện máy giặt hoặc điều hòa từ một ảnh chụp cả máy. "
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
} | set(EN_GREETINGS)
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
} | set(EN_YES)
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
} | set(EN_NO)
# Hãng, tên máy và mã lỗi đứng riêng không cho biết người dùng đang nói tiếng Anh.
DEVICE_TOKENS = {word.upper() for word in (*BRANDS, *MODELS, *ALL_CODES)}
ACTIONS = {"lookup", "pages", "photo", "sample", "confirm", "yes", "no", "blink"}


@dataclass
class Context:
    created: float
    reply: Reply
    question: str = ""
    reading: Reading | None = None
    action: str = "lookup"
    device: Device = dc_field(default_factory=Device)
    product: str = ""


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
            image.thumbnail((1920, 1920))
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

    def _save(
        self,
        reply,
        question="",
        reading=None,
        action="lookup",
        device=None,
        keep=None,
        product="",
    ):
        token = secrets.token_urlsafe(24)
        with self.lock:
            while len(self.history) >= self.limit:
                self.history.popitem(last=False)
            if keep is not None:
                self.history[token] = replace(keep, created=self.clock())
            else:
                if device is None:
                    card = reply.cards[0] if reply.cards else {}
                    device = refine(Device(card.get("brand", ""), reply.model))
                self.history[token] = Context(
                    self.clock(),
                    reply,
                    question_for(question, reply),
                    reading,
                    action,
                    device,
                    product,
                )
        words = re.findall(r"[\w/-]+", question)
        shown_reply = (
            localize_reply(reply, question)
            if any(word.upper() not in DEVICE_TOKENS for word in words)
            else reply
        )
        result = display(shown_reply, token, reading)
        if product:
            result["product"] = product
        if device:
            result["suggestions"] = suggestions(reply, device)
        return result

    def _product(self, code, reading=None, question=""):
        # Danh mục có thể trỏ sang hướng dẫn của hãng nhưng không cấp quyền
        # dùng các bước sửa của máy có mã gần giống.
        p = PRODUCTS[code]
        name = SCENES[p["scene"]]
        brand = p["brand"]
        text = (
            f"Mình đọc được {code} trên ảnh. Bạn kiểm tra lại trên tem nhé. "
            if reading
            else ""
        )
        text += f"{brand} {code} là {name}."
        if p.get("series"):
            text += f" Hướng dẫn chung cho dòng {p['series']}, bạn đối chiếu phiên bản trên tem nhé."
        if p.get("trouble"):
            text += f" Phần xử lý sự cố bắt đầu ở trang {p['trouble']} của tệp PDF."
        elif p.get("pages"):
            text += " Bạn có thể mở hướng dẫn kèm theo để đối chiếu."
        elif p.get("manual_url"):
            text += (
                " Mình có đường dẫn hướng dẫn nhưng chưa kiểm tra được nội dung tệp."
            )
        else:
            text += " Mình chưa tìm được hướng dẫn đúng mã này."
        if question and (topic(question) or read_request(question).codes):
            text += " Mình chưa có quy trình xử lý lỗi đã đối chiếu riêng cho máy này."
        return self._save(
            Reply("product", text), question, reading=reading, product=code
        )

    def turn(self, data):
        if not isinstance(data, dict):
            raise TypeError("Thiếu thông tin tra cứu.")
        action = field(data, "action", 20, "lookup")
        if action not in ACTIONS:
            raise ValueError("Thao tác không hợp lệ.")
        text = spoken(normalize_display(field(data, "text", 1200)))
        brand = field(data, "brand", 40)
        model = field(data, "model", 60).upper()
        codes = field(data, "codes", 100)
        prev = self._previous(field(data, "previous", 80))
        if (
            prev
            and prev.reply.status == "emergency"
            and (
                "không bật/tắt" in prev.reply.text
                or "do not touch the appliance, remote control, wall switches"
                in prev.reply.text.lower()
            )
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
                return self._save(remote_stop(prev.reply, text))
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
            return self._save(risk, text, device=refine(Device(brand, model)))
        normalized = " ".join(re.findall(r"[a-z0-9]+", plain(text)))
        if action in {"yes", "no"} and text:
            if normalized in YES | NO:
                action = "yes" if normalized in YES else "no"
            else:
                action = "lookup"
        if (
            action == "lookup"
            and prev
            and prev.reading
            and prev.reading.status == "retake"
            and prev.reading.brand
            and not (model or brand)
            and re.fullmatch(
                r"(?:dung|phai|chuan)(?: roi)?(?: a| ban| nhe)?", normalized
            )
        ):
            text = " ".join(filter(None, [prev.reading.brand, prev.reading.model]))
            normalized = clean(text)
        q = read_request(text, brand, model)
        chosen = field(data, "appliance", 20)
        if chosen and chosen not in APPLIANCE:
            raise ValueError("Hãy chọn một loại thiết bị trong danh sách.")
        if action in {"lookup", "pages"}:
            matches = find_models(text + " " + model)
            if len(matches) > 1:
                return self._save(
                    Reply(
                        "not_found",
                        "Bạn gửi từng mã máy để mình đối chiếu đúng hướng dẫn nhé.",
                    )
                )
            code = next(iter(matches), "")
            if (
                not code
                and prev
                and prev.product
                and not (q.model or q.conflict or model or new_machine(text))
            ):
                held = PRODUCTS[prev.product]
                if not q.brand or q.brand == held["brand"]:
                    code = prev.product
            if code and not verified_book(code):
                p = PRODUCTS[code]
                scene = p["scene"]
                rest = re.sub(re.escape(code), " ", text, flags=re.IGNORECASE)
                other = read_request(rest, brand, model if model != code else "")
                if (
                    other.conflict
                    or other.model
                    or (other.brand and other.brand != p["brand"])
                    or (other.device and other.device != APPLIANCE[scene])
                    or (
                        chosen
                        and chosen != scene
                        and not (chosen == "washer" and scene.startswith("washer_"))
                        and not (chosen == "remote" and scene == "ac")
                    )
                    or (cabinet(rest) and cabinet(rest) != FORM.get(scene))
                ):
                    return self._save(
                        Reply(
                            "not_found",
                            "Thông tin bạn gửi chưa khớp với mã máy. Bạn kiểm tra lại hãng và tên thiết bị nhé.",
                        )
                    )
                return self._product(code, question=rest)
        previous_device = prev.device if prev else Device()
        if chosen and action in {"photo", "lookup", "pages", "confirm"}:
            kind, form = APPLIANCE[chosen], FORM.get(chosen, "")
            user_form = cabinet(text)
            if (
                (q.brand and DEVICE.get(q.brand) != kind)
                or (q.device and q.device != kind)
                or (form and user_form and user_form != form)
                or (form and q.model in MODELS and FORMS[MODELS[q.model]] != form)
            ):
                return self._save(
                    Reply(
                        "not_found",
                        "Tên thiết bị đang chọn chưa khớp thông tin bạn gửi. Bạn đổi thiết bị hoặc bỏ chọn rồi thử lại nhé.",
                    )
                )
            if (previous_device.kind and previous_device.kind != kind) or (
                previous_device.form and form and previous_device.form != form
            ):
                previous_device = Device()
            previous_device = replace(
                previous_device, kind=kind, form=form or previous_device.form
            )
        # Nhắn thêm tên hãng sau khi gửi ảnh chỉ bổ sung biểu mẫu.
        if (
            action == "lookup"
            and prev
            and prev.reading
            and prev.reading.status in {"confirm", "ask_brand", "uncertain"}
            and not q.conflict
            and (
                identity(text, q)
                or normalized
                in {"dung", "dung roi", "xac nhan", "ok", "uh", "roi", "dung vay"}
            )
        ):
            old = prev.reading
            who = q.brand or old.brand
            current = q.model or (old.model if who == old.brand else "")
            if who and getattr(old, "device", "") and DEVICE[who] != old.device:
                return self._save(
                    Reply(
                        "not_found",
                        "Hãng vừa nhập chưa khớp loại máy trên ảnh. Hãy kiểm tra lại hoặc gửi ảnh mới.",
                    )
                )
            prompt = "Bạn kiểm tra các ký hiệu trên máy, sửa mã nếu cần rồi bấm Xác nhận và tra cứu nhé."
            reading = replace(
                old,
                brand=who,
                model=current,
                message=prompt,
                status="confirm" if who and old.codes else old.status,
            )
            return self._save(
                Reply("pending", prompt), reading=reading, device=prev.device
            )
        if action == "lookup":
            neutral = not q.codes and not topic(text)
            if (
                neutral
                and prev
                and prev.reading
                and prev.reading.status == "retake"
                and (name := getattr(prev.reading, "name", ""))
                and not getattr(prev.reading, "unsupported", False)
                and not (q.brand or q.model or q.conflict or new_machine(text))
                and (
                    needs_model(normalized)
                    or normalized
                    in {
                        "may gi",
                        "day la may gi",
                        "may nay la may gi",
                        "ten thiet bi la gi",
                        "loai may gi",
                        "may gi vay",
                    }
                )
            ):
                info = f"Đây có vẻ là {name.lower()}. Bạn chưa cần biết mã máy. "
                if not prev.device.brand:
                    info += "Nếu biết hãng, bạn cho mình biết tên hãng nhé. "
                info += "Bạn muốn hỏi cách dùng hay máy đang có biểu hiện gì?"
                return self._save(
                    Reply("ask_detail" if prev.device.brand else "ask_brand", info),
                    keep=prev,
                )

            if (
                prev
                and prev.reply.status in {"ask_model", "ask_brand", "not_found"}
                and not (q.codes or q.model)
                and needs_model(normalized)
            ):
                req = "Bạn xem dòng Model, Model No. hoặc Mã sản phẩm trên tem ở thân máy, phiếu mua hàng hay phiếu bảo hành. Đừng di chuyển hoặc tháo máy. Bạn có thể chụp tem sau khi che số sê-ri và mã QR."
                if prev.reply.status == "ask_model":
                    req = "Mình vẫn cần đúng model để tra an toàn. " + req
                return self._save(
                    Reply("ask_model", req),
                    prev.question,
                    action=prev.action,
                    device=prev.device,
                )
            if (
                prev
                and prev.reply.status == "ask_model"
                and (cabinet(text) or "nap" in normalized)
                and not q.codes
                and not q.model
                and not new_machine(text)
            ):
                return self._save(
                    replace(
                        prev.reply,
                        text="Kiểu cửa giúp thu hẹp phạm vi. Mình vẫn cần đúng tên model trên tem máy vì hướng xử lý có thể khác nhau. Trong lúc chờ, bạn tạm dừng thao tác nhé.",
                    ),
                    prev.question,
                    device=update_device(prev.device, q, text, possible),
                )
            if neutral and not q.conflict:
                msg = general(normalized) or english_help_message(text)
                if normalized in GREETINGS or msg:
                    return self._save(Reply("help", msg or HELP), keep=prev)
                if re.fullmatch(
                    r"(?:da |ok )?(?:cam on|cam on ban|cam on nhieu|thanks|thank you|thank|cam on nhe|cam on ban nhe|cam on nha|cam on ban nha|cam on a|cam on ban nhieu)",
                    normalized,
                ):
                    info = (
                        (
                            " Nếu cần hỏi thêm về "
                            + device_line(prev.device)
                            + ", bạn cứ nhắn tiếp nhé."
                        )
                        if prev and prev.device.brand
                        else " Bạn cứ nhắn khi cần tra cứu thêm nhé."
                    )
                    return self._save(
                        Reply("help", "Rất vui vì giúp được bạn." + info), keep=prev
                    )
            if normalized in YES | NO and prev and prev.reply.status == "answer":
                action = "yes" if normalized in YES else "no"
            elif prev and prev.reply.cards and neutral and not q.conflict:
                same = (
                    (not q.brand or q.brand == prev.device.brand)
                    and (not q.model or q.model == prev.device.model)
                    and (not q.device or q.device == prev.device.kind)
                )
                if same:
                    follow = follow_words(prev.reply, normalized, BOOKS)
                    if isinstance(follow, Reply):
                        return self._save(
                            follow,
                            prev.question,
                            action=prev.action,
                            device=prev.device,
                        )
                    if follow in {"next", "solved", "handoff"}:
                        action = "yes" if follow == "solved" else "no"
                        if follow == "handoff":
                            prev = replace(
                                prev,
                                reply=replace(
                                    prev.reply, completed=len(prev.reply.steps)
                                ),
                            )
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
            reply = (
                continue_card(prev.reply, action == "yes")
                if prev.reply.method == "edition"
                else ui.advance(prev.reply, action == "yes", text, model, codes)
            )
            payload = self._save(reply, device=prev.device)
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
            answer = ui.commit(prev.reading, brand, model, codes, text)
            current = (
                refine(
                    Device(
                        brand or getattr(prev.reading, "brand", ""),
                        model or getattr(prev.reading, "model", ""),
                    )
                )
                if prev.reading
                else Device()
            )
            return self._save(
                wait_for_model(answer, current),
                " ".join("mã " + k for k in re.split(r"[,;/]", codes) if k.strip()),
                device=current,
            )
        if action in {"photo", "sample"}:
            if action == "sample":
                with Image.open(ROOT / "examples/panel.png") as source:
                    image = source.copy()
            else:
                image = decode_image(data.get("image"))
            stated_device = refine(
                update_device(
                    previous_device if action == "photo" else Device(),
                    q,
                    text,
                    possible,
                )
            )
            reading, reply = ui.read(
                image,
                stated_device.brand or brand,
                text,
                stated_device.model or model,
                backup=True,
                enhanced=action == "photo",
            )
            if (
                reading
                and getattr(reading, "name", "")
                and not reply.danger
                and (
                    (stated_device.kind and reading.device != stated_device.kind)
                    or (
                        stated_device.form
                        and reading.form
                        and reading.form != stated_device.form
                    )
                )
            ):
                msg = f"Ảnh có vẻ là {reading.name.lower()}, khác với thiết bị đang chọn. Bạn kiểm tra lại tên thiết bị hoặc bỏ chọn rồi gửi lại ảnh nhé."
                reading = Reading("conflict", msg)
                reply = Reply("pending", msg)
            if (
                reading
                and reading.status not in {"conflict", "blink"}
                and not stated_device.model
            ):
                stated_device = replace(
                    stated_device,
                    kind=getattr(reading, "device", "") or stated_device.kind,
                    form=stated_device.form or getattr(reading, "form", ""),
                )
            if reading and getattr(reading, "product", "") and not reply.danger:
                return self._product(reading.product, reading)
            if reading and reading.status == "conflict":
                stated_device = Device()
            detail = ""
            if (
                reading
                and reading.status == "retake"
                and not getattr(reading, "unsupported", False)
                and topic(text)
            ):
                detail = text
                prompt = reading.message.split(" Bạn biết hãng máy không?")[0]
                prompt += f"\nMình đã ghi nhận tình trạng {topic(text)}. Bạn xác nhận hãng hoặc nhắn tên trên tem để mình tra tiếp nhé."
                reply = replace(reply, text=prompt)
                reading = replace(reading, message=prompt)
            return self._save(reply, detail, reading=reading, device=stated_device)
        if action == "blink":
            if prev and prev.reading and prev.reading.status == "blink":
                model = model or prev.reading.model
                brand = brand or prev.reading.brand
            return self._save(
                ui.blink(brand, text, model), (text + " đèn nháy").strip()
            )
        device = update_device(previous_device, q, text, possible)
        if q.device and q.brand and q.device != DEVICE[q.brand] and not q.model:
            return self._save(
                Reply(
                    "not_found",
                    f"Mình chưa có tài liệu cho {q.device} {q.brand}. Bạn kiểm tra tên model trên tem hoặc hỏi hãng giúp mình nhé.",
                ),
                text,
            )
        if (
            q.conflict
            or (device.brand and device.kind and DEVICE[device.brand] != device.kind)
            or (
                device.model in MODELS
                and device.form
                and device.form != FORMS[MODELS[device.model]]
            )
        ):
            failure = Reply("not_found", REJECT)
            if (
                prev
                and not q.codes
                and not q.model
                and prev.reply.status == "not_found"
                and prev.question
                and not question_for(text, failure)
            ):
                return self._save(prev.reply, keep=prev)
            return self._save(failure, text)
        device = refine(device)
        if (
            device.kind
            and action == "lookup"
            and not q.codes
            and not topic(text)
            and re.fullmatch(
                r"(?:(?:day la |day |cai |chiec |la )?(?:may(?: giat| lanh)?|thiet bi|dieu hoa)(?: nay)? (?:la )?(?:ten |loai )?(?:gi|nao)|ten thiet bi la gi)(?: vay| a| the| ban)?",
                normalized,
            )
        ):
            name = device_line(device)
            return self._save(
                Reply(
                    "ask_detail" if device.brand else "ask_brand",
                    f"Mình đang tra cho {name}. Bạn muốn hỏi gì về máy này?"
                    if device.brand
                    else f"Mình đang tra cho {name}. Bạn có biết tên hãng không?",
                ),
                device=device,
            )
        if (
            prev
            and prev.question
            and (
                not prev.product
                or (
                    q.model in MODELS
                    and PRODUCTS[prev.product]["brand"] == device.brand
                    and not new_machine(text)
                )
            )
            and (device.brand or device.form)
            and requests_copy(text, q)
            and (
                prev.reply.status
                in {"ask_brand", "ask_model", "not_found", "blink", "pending"}
                or q.model
                or cabinet(text)
            )
            and (not prev.device.brand or prev.device.brand == device.brand or q.model)
        ):
            text, action = prev.question, prev.action
            if action == "blink" and device.model:
                text = "đèn TIMER nhấp nháy"
                action = "lookup"
            q = read_request(text, device.brand, device.model)
            if q.conflict:
                return self._save(Reply("not_found", REJECT), text, device=device)
        if (
            q.codes
            and q.codes[0] not in ALL_CODES
            and (remaining := partial_model(text, q))
        ):
            return self._save(
                Reply(
                    "ask_model" if device.brand else "ask_brand",
                    "Đó có thể là một phần tên máy. Bạn gửi hãng và đầy đủ dòng model trên tem giúp mình nhé.",
                ),
                remaining,
                device=device,
            )
        if identity(text, q) and (device.brand or device.form or q.device):
            if not device.brand:
                return self._save(
                    Reply(
                        "ask_brand",
                        "Máy của bạn thuộc hãng nào? Nếu tiện, bạn có thể gửi ảnh toàn máy.",
                    ),
                    device=device,
                )
            return self._save(
                Reply(
                    "ask_detail",
                    f"Mình đang tra cho {device_line(device)}. Máy đang hiện mã gì, có biểu hiện gì lạ hay bạn muốn hỏi cách sử dụng?",
                ),
                device=device,
            )
        key = topic(text) if not q.codes and action == "lookup" else ""
        lookup_text = key or re.sub(
            r"\bcủa\s+hãng\b", "hãng", text, flags=re.IGNORECASE
        )
        reply = codes_for(device, q.codes)
        if (
            device.model
            and tuple(q.codes) == ("CL",)
            and (
                not reply
                or reply.status == "not_found"
                or (
                    reply.status == "answer"
                    and not reply.danger
                    and reply.cards[0].get("info")
                )
            )
        ):
            # CL có thể nằm ngay trong câu hỏi cách dùng sau khi máy tự xả.
            item = next(
                (
                    row
                    for row in BY_BOOK[MODELS[device.model]]
                    if bare(text, device) in row["phrases"]
                ),
                None,
            )
            if item:
                reply = render_guide(item, device)
        blinks = (
            not device.model
            and re.search(
                r"\bden\b.*\b(nhay|chop)\b|\b(nhay|chop)\b.*\bden\b", plain(text)
            )
            and "power" not in plain(text)
        )
        if (
            not q.codes
            and blinks
            and device.brand == "Panasonic"
            and "timer" in clean(text)
            and re.search(r"\b(?:dung|ngung|khong chay|ngat)\b", clean(text))
        ):
            return self._save(
                Reply(
                    "ask_model",
                    "Mình hiểu đèn TIMER đang nhấp nháy. Các dòng Panasonic có cách dò mã khác nhau. Bạn cho mình tên model trên tem hoặc mô tả các nút trên điều khiển nhé.",
                ),
                text,
                device=device,
            )
        if not q.codes and action in {"lookup", "pages"} and not blinks:
            prior = prev.reply if prev and device == prev.device else None
            reply = guide(
                text,
                device,
                prior=prior,
                llm=ui.assistant.llm,
                index=ui.assistant.retriever.index,
                symptom=key,
            )
        if (
            reply is None
            and not q.codes
            and device.brand
            and (device.form or device.model in EXTRA)
        ):
            hints = sorted(
                c
                for c in (symptom_hint(lookup_text) or set())
                if possible(c, device.brand)
            )
            if hints:
                for candidate in hints:
                    match = codes_for(device, [candidate], symptom=True)
                    if match and match.status != "not_found":
                        reply = match
                        break
        if reply is None:
            reply = (ui.pages if action == "pages" else ui.lookup)(
                lookup_text, device.brand, device.model
            )
        if (
            not q.codes
            and reply.status == "answer"
            and reply.cards
            and (
                (device.form and FORMS[reply.book] != device.form)
                or (reply.code and not symptom_hint(lookup_text) and not key)
            )
        ):
            reply = Reply(
                "ask_detail",
                "Mình chưa đủ căn cứ để gắn một mã lỗi. Máy đang hiện ký hiệu gì? Nếu không có ký hiệu, bạn mô tả điều xảy ra ngay trước và sau khi máy dừng nhé.",
                model=device.model,
            )
        if reply.cards and not q.codes and reply.status == "answer":
            reply = replace(
                reply, cards=[dict(d, by_symptom=True) for d in reply.cards]
            )
        if (
            not reply.danger
            and reply.status in {"not_found", "ask_brand", "answer"}
            and denied_example(text, q)
        ):
            return self._save(
                Reply(
                    "ask_detail",
                    f"Mình hiểu, máy không báo {q.codes[0]}. Bạn chép nguyên văn thông báo trên màn hình hoặc mô tả hiện tượng giúp mình nhé.",
                    model=device.model,
                ),
                device=device,
            )
        if reply.status == "ask_brand" and "phần " not in reply.text:
            if q.codes:
                msg = f"Bạn thấy {', '.join(q.codes)} trên thiết bị gì, hãng nào vậy?"
            elif key:
                msg = f"Mình hiểu là {key}. Bạn cho mình biết hãng và tên máy nếu có để mình tìm đúng hướng dẫn nhé."
            else:
                msg = "Bạn dùng thiết bị gì, của hãng nào? Bạn có thể nhắn tên trên tem hoặc gửi ảnh toàn máy."
            reply = replace(reply, text=msg)
        reply = clarify(
            reply,
            device,
            text,
            prior=prev.reply if prev and prev.device == device else None,
        )
        return self._save(reply, text, action=action, device=device)
