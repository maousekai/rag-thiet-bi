"""Đưa thông tin người dùng vừa hỏi lên trước, không tự thêm thao tác vào sách."""

import re
from dataclasses import replace

from .dialogue import clean


def wait_for_model(reply, device):
    if reply.danger or device.model or reply.status != "answer":
        return reply
    if device.brand == "LG" and reply.code == "CL" and len(reply.cards) == 1:
        return replace(
            reply,
            text="CL thường là thông báo khóa trẻ em trên máy giặt LG. Tổ hợp phím mở khóa tùy dòng máy. Bạn gửi mình mã model trên tem, chẳng hạn FV1410S4P, để mình chỉ đúng nút nhé.",
            steps=(),
            completed=0,
        )
    return reply


def completion_time(t, answer):
    """Chỉ tính thời lượng hẹn kết thúc khi có mốc giờ rõ hoặc số giờ trực tiếp."""
    hours = None
    if m := re.search(r"\bsau (\d{1,2})\s*(?:tieng|gio|h)\b", t):
        hours = int(m[1])
        target = ""
    else:
        points = re.findall(r"\b(\d{1,2})\s*(?:gio|h)\b", t)
        if len(points) != 2 or re.search(
            r"\b(?:phut|ruoi|sang mai|ngay mai|dem qua)\b|\d+h\d+", t
        ):
            return ""
        start, end = map(int, points)
        if not (0 <= start < end < 24 and end - start <= 12):
            return ""
        hours = end - start
        target = f" để giặt xong lúc {end} giờ"
    if "24 giờ" not in answer or not 1 <= hours <= 24:
        return ""
    if "từ 3 đến 24 giờ" in answer and hours < 3:
        return "Mốc bạn muốn sớm hơn giới hạn 3 giờ của dòng máy này."
    return f"Bạn cần hẹn {hours} giờ{target}. Hãy kiểm tra xem chương trình đã chọn có cho phép mốc này không."


def clarify(reply, device, text, prior=None):
    """Giữ nguồn, ngữ cảnh và cảnh báo kể cả khi câu trả lời được rút gọn."""
    if reply.danger:
        return reply
    t = clean(text)
    if reply.status == "ask_brand":
        if reply.code:
            return replace(
                reply, text=f"Bạn thấy {reply.code} trên thiết bị gì, hãng nào vậy?"
            )
        return reply
    if reply.status == "answer" and reply.steps:
        reply = wait_for_model(reply, device)
        if reply.code in {"LC", "LC1"} and re.search(
            r"\b(?:san|dat|dau ong|ha thap)\b", t
        ):
            info = next((s for s in reply.steps if "sàn" in s), "")
            if info and info not in reply.text:
                return replace(reply, text=reply.text + "\n" + info)
        if (
            reply.code == "DC"
            and len(reply.steps) == 2
            and "tránh dùng lực" in reply.steps[1].lower()
            and re.search(r"\b(?:cua|nap) (?:dong|chua)\b", t)
        ):
            return replace(
                reply, text=reply.text + "\n2. " + reply.steps[1], completed=2
            )
        return reply
    if reply.status != "guide" or not reply.cards:
        return reply
    row = reply.cards[0]
    title = clean(row["topic"])
    answer = row["answer"]
    lead = ""
    if title == "hen gio ket thuc":
        lead = completion_time(t, answer)
    elif "khoa" in title:
        if re.search(r"\b(?:tat|ngat) (?:nguon|may)\b", t):
            # Không khẳng định máy giữ khóa nếu sách của dòng này không nói rõ.
            keeps = next(
                (line for line in answer.split(". ") if "tat may van" in clean(line)),
                None,
            )
            if keeps:
                lead = keeps.rstrip(".") + "."
                answer = answer.replace(keeps, "").strip()
        if (
            prior
            and "rinse" in t
            and "dry" in t
            and "Delay End" in answer
            and "Add Item" in answer
        ):
            lead = "Hai phím để điều khiển khóa trên dòng này là Delay End và Add Item."
    elif (
        title == "giu va vat"
        and prior
        and prior.cards
        and clean(prior.cards[0].get("topic", "")) == "chi giu"
    ):
        lead = "Nếu đã giũ xong, bạn chọn chỉ vắt để khỏi phải giũ lại. Nếu chưa bắt đầu, bạn có thể chọn cả giũ và vắt."
    elif title == "them do tren may khong co cua phu" and "cua" in t:
        lead = "Mình chưa có hướng dẫn mở cửa phụ cho model này. Sách có hướng dẫn thêm đồ qua cửa chính nếu máy hỗ trợ."
    if lead:
        return replace(
            reply, text=reply.text.removesuffix(row["answer"]) + lead + "\n" + answer
        )
    return reply


def partial_model(text, query):
    """Mẫu U9 và mã U9 là hai câu hỏi khác nhau nếu có từ giới thiệu dòng máy."""
    if query.model or len(query.codes) != 1:
        return ""
    code = re.escape(query.codes[0])
    rest, n = re.subn(
        r"\b(?:mẫu|dòng|dòng máy|model)\s+" + code + r"\b",
        " ",
        text,
        flags=re.IGNORECASE,
    )
    return " ".join(rest.split()) if n else ""


def denied_example(text, query):
    if len(query.codes) != 1:
        return False
    code = re.escape(query.codes[0].lower())
    t = clean(text)
    return "vi du" in t and re.search(
        r"\bkhong (?:he )?(?:bao|hien|co) (?:ma |loi )?" + code + r"\b", t
    )


def remote_stop(reply, text):
    if (
        reply.status == "emergency"
        and "điều khiển" not in reply.text
        and re.search(r"\b(?:dieu khien|remote)\b", clean(text))
    ):
        return replace(
            reply, text="Tắt bằng điều khiển chưa đủ để bảo đảm an toàn. " + reply.text
        )
    return reply
