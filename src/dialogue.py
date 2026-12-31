"""Hiểu câu trả lời ngắn theo thiết bị và lượt đang hỏi, không lưu nội dung ảnh."""

import re
from dataclasses import dataclass

from .base import tokens
from .bilingual_nlu import (
    english_help_message,
    english_progress_kind,
    extract_bilingual_topic,
    normalize_bilingual_query,
)
from .retrieve import parse_query


def clean(text):
    return " ".join(tokens(text))


def cabinet(text):
    t = clean(text)
    if re.search(
        r"\b(?:cua (?:o )?(?:tren|phia tren)|nap tren|long dung|top load)\b", t
    ):
        return "top"
    if re.search(
        r"\b(?:cua (?:o )?(?:ngang|truoc|phia truoc)|long ngang|front load)\b", t
    ):
        return "front"
    return ""


@dataclass(frozen=True)
class Device:
    brand: str = ""
    model: str = ""
    form: str = ""
    kind: str = ""


def stated(text, brand="", model=""):
    # “của hãng Samsung” và “cửa hàng Samsung” có dấu tiếng Việt khác nhau.
    suggestion = re.sub(
        r"\b(?:điều khiển|ghép nối|kết nối|nối|liên kết)(?: bằng| với| qua)? (?:chiếc )?điện thoại\b",
        "kết nối ứng dụng",
        text,
        flags=re.IGNORECASE,
    )
    suggestion = re.sub(
        r"\baqua preserve\b", "giữ nước xả", suggestion, flags=re.IGNORECASE
    )
    suggestion = re.sub(r"\bcủa\s+hãng\b", "hãng", suggestion, flags=re.IGNORECASE)
    suggestion = normalize_bilingual_query(suggestion)
    return parse_query(suggestion, brand, model)


def identity(text, q):
    """Phân biệt lời bổ sung thông tin với tình huống mới có cả tên hãng."""
    if q.conflict or q.codes:
        return False
    t = clean(text)
    if re.search(
        r"\b(?:do ban|ban nhe|may ban|may do|dong cua|mo cua|do nhe|do tre|giat nhanh|nhan may|bat nguon|tat nguon)\b",
        t,
    ):
        return False
    if q.model:
        t = t.replace(clean(q.model), " ")
        t = re.sub(
            r"\b(?:ten tren tem|tren nhan|cua phong ben|phong ben|thi sao|thay ghi|ma model|xem ky|doc nham|xem lai|tem may|ten may|kiem tra lai|dung la|cho do tu phia tren|ben phong khach|dang loi|cua me|con so|thay chu|mo len tren)\b",
            " ",
            t,
        )
    if q.model or q.brand or cabinet(text):
        t = re.sub(
            r"\b(?:khong nho ten nua|khong biet (?:ten|model)|cai kia|cai khac|may khac|may moi|may thu hai|tren may|may nha me|dieu khien van co chu)\b",
            " ",
            t,
        )
    t = re.sub(
        r"\b(?:sam sung|ss|pana|lg|samsung|daikin|panasonic|electrolux|may giat|may lanh|dieu hoa|dieu hoa nhiet do|cua tren|cua ngang|cua truoc|long dung|long ngang|nap tren)\b",
        " ",
        t,
    )
    return not (
        set(t.split())
        - {
            "la",
            "day",
            "do",
            "nha",
            "minh",
            "em",
            "may",
            "cua",
            "hang",
            "dung",
            "hieu",
            "dang",
            "xai",
            "sai",
            "loai",
            "cai",
            "anh",
            "chi",
            "a",
            "da",
            "oi",
            "ban",
            "nhe",
            "ne",
            "toi",
            "model",
            "ma",
            "dong",
            "tem",
            "tren",
            "ten",
            "ghi",
            "thay",
            "nhan",
            "ky",
            "doc",
            "ra",
            "nham",
            "roi",
            "vay",
            "phia",
            "nap",
            "khac",
            "sv",
            "moi",
            "ben",
            "me",
            "can",
            "ho",
            "chac",
            "bo",
            "sung",
            "xem",
            "nhin",
            "go",
            "so",
            "o",
            "tu",
            "ay",
            "nay",
            "ah",
            "no",
            "phai",
            "chiec",
            "con",
            "thi",
            "hinh",
            "nhu",
            "co",
            "su",
            "ba",
            "to",
            "bac",
            "chau",
            "lai",
            "cho",
        }
    )


def progress_kind(t):
    """Câu hỏi giữ nguyên tiến độ. Một kết quả đã thử mới chuyển bước."""
    if re.search(
        r"\b(trang nao|trang may|trang bn|sach ghi trang|cho sach ghi|trang bao nhieu|sach nao|sach gi|tai lieu nao|o dau ghi|trich dan|xem nguon|nguon dau|nguon nao|lay o dau|co nguon|nguon tham khao|dua vao dau|trong sach)\b",
        t,
    ) or t in {"nguon", "nguon sach", "nguon?"}:
        return "source"
    if re.search(
        r"\b(?:da |thu |lam )*(?:lam|thu|kiem tra|thuc hien) (?:het|tat ca|du cac buoc|xong het)\b",
        t,
    ) and re.search(r"\b(?:van|chua|ko duoc|khong duoc|con bao)\b", t):
        return "handoff"
    if re.search(
        r"\b(?:tat ca|toan bo|het|day du|tong hop|ca) (?:cac )?(?:buoc|huong dan|quy trinh)|\b(?:xem|huong dan|noi|chi|liet ke) (?:het|mot luot|toan bo|tat ca)\b|\b(?:gom|may|bao nhieu) buoc\b",
        t,
    ):
        return "all"
    if re.search(
        r"\b(?:nhac lai|lap lai|noi lai|chi lai|doc lai|huong dan lai|buoc truoc|buoc (?:dau|thu nhat|so [0-9]|[1-9])|xem lai buoc|quay lai buoc)\b",
        t,
    ):
        return "repeat"
    if re.search(r"\b(buoc (?:ke|tiep|sau)|tiep theo|xong roi thi|lam gi tiep)\b", t):
        return "next"
    if re.search(
        r"\b(?:nguy hiem|an toan|nghiem trong|co sao khong|co bi hu|co hong|co hu|co nang|tu (?:sua|xu ly)|goi tho|dung tiep|giat tiep|chay tiep|bat lai|con dung duoc)\b",
        t,
    ):
        return "risk"
    if re.search(
        r"\b(?:vi sao|tai sao|sao lai|sao ban|bi sao|tai dau|do dau|nguyen nhan|ly do|nghia la|y nghia|la gi|loi gi|giai thich|giai dap|noi ro|noi de hieu|don gian hon|khong hieu|chua hieu|hieu la|la sao|sao vay)\b",
        t,
    ):
        return "why"
    if re.search(
        r"\b(?:khong het|ko het|chua het|van (?:khong|ko|hien|bao|con|the|vay|bi|loi|chua|y chang|nhu cu|khong duoc|con y|y vay|y nguyen|vay hoai)|chua duoc|chua khoi|chua on|con loi|con bi|co loi lai|khong an thua|khong thay doi|chang an thua|khong duoc roi)\b",
        t,
    ):
        return "next"
    if not re.search(
        r"\b(khong|ko|chua|neu|van|sao|lam gi|lam the nao|the nao|chua chac)\b", t
    ) and re.search(
        r"\b(?:het (?:loi|roi|ma)|da het|khoi roi|on roi|da on|duoc roi|xong xuoi|thanh cong|da khoi|binh thuong roi|chay lai roi|chay duoc|hoat dong (?:lai|binh thuong)|giai quyet xong|tat duoc roi|mo duoc roi)\b",
        t,
    ):
        return "solved"
    if re.search(
        r"\b(?:tiep (?:theo|tuc|di|la|den)|buoc (?:ke|tiep|sau)|roi sao|sau do|lam gi nua|gio sao|lam xong|lam roi|thu roi|kiem tra roi|da lam|da thu|da kiem tra|da mo|da dong|da nan|da ve sinh|roi ma|ngay tu dau|dan tiep|gio (?:lam|phai lam|can lam) gi)\b",
        t,
    ) or (
        t.endswith(" roi")
        and re.search(
            r"\b(mo|dong|van|voi|ong|nap|cua|nuoc|thu|lam|xong|kiem tra|nhan|giu|bat|tat|thang)\b",
            t,
        )
    ):
        return "next"
    if re.search(
        r"\b(?:(?:voi|van) (?:cap )?(?:nuoc )?(?:da |van |dang |mo )*(?:mo|thong|co nuoc)|(?:ong|duong ong) (?:cap |xa |nuoc |cung |da |van )*(?:(?:khong|ko|k) (?:bi )?(?:xoan|gap|tat|tac|nghen|de|be)|thang|binh thuong|thong))\b",
        t,
    ):
        return "next"
    if re.fullmatch(
        r"(?:vay |gio |bay gio )?(?:huong dan (?:minh|toi|em)|lam the nao|chi (?:minh|em|toi) voi|nen lam gi|phai lam sao|gio sao day)(?: (?:ban|oi|voi|a|bay gio|nhi|nha|nhe|vay))*",
        t,
    ):
        return "repeat"
    return english_progress_kind(t)


def explain(card, is_symptom):
    key = card.get("code")
    name = card["brand"]
    if is_symptom:
        return (
            "Theo mô tả của bạn, mục gần nhất trong hướng dẫn là “"
            + card["meaning"]
            + "”. Mình chưa thể xác nhận mã khi chưa thấy ký hiệu trên máy."
        )
    intro = (
        f"Với {name}, {key} có nghĩa là "
        if key
        else "Theo hướng dẫn, tình trạng này có nghĩa là "
    )
    meaning = card["meaning"]
    point = intro + meaning[:1].lower() + meaning[1:].rstrip(".") + "."
    if key in {"IE", "E10", "E11", "4C"}:
        return (
            point
            + " Nếu vòi đóng hoặc đường cấp bị cản, nước sẽ vào không đủ. Mã này chưa cho biết chính xác chỗ nào bị cản."
        )
    if key in {"OE", "E20", "E21", "5C"}:
        return (
            point
            + " Mình đang kiểm tra đường nước đi ra. Khi ống xả bị gập hoặc tắc, nước có thể còn đọng trong lồng."
        )
    if key in {"UB", "UE"}:
        return (
            point
            + " Khi quần áo dồn về một bên, tải trong lồng không còn cân bằng lúc vắt."
        )
    if key == "CL":
        return (
            point
            + " Khi khóa đang bật, việc bấm phím có thể không thay đổi được chương trình. Cách mở khóa phụ thuộc dòng máy."
        )
    if card.get("info"):
        return point
    return (
        point
        + " Thông tin này giúp khoanh vùng chỗ cần kiểm tra. Mình chưa có căn cứ để kết luận một linh kiện đã hỏng."
    )


def follow_words(reply, t, books):
    from dataclasses import replace

    if (
        not reply.cards
        or reply.danger
        or reply.status not in {"answer", "handoff", "guide", "pages", "ask_model"}
    ):
        return None
    action = progress_kind(t)
    card = reply.cards[0]
    if action == "source":

        def title(key):
            row = books[key]
            if (
                reply.model
                and reply.model in row["models"].split()
                and reply.model != "EWF8025DGWA"
            ):
                return f"HDSD {row['device']} {row['brand']} · {reply.model}"
            return row["title"]

        info = "\n".join(f"{title(b)} · trang {p}" for b, p in reply.sources)
        return replace(
            reply,
            text="Bạn mở mục “Nguồn” dưới câu trả lời để xem đúng trang nhé.\n" + info,
        )
    if reply.status != "answer" or not reply.steps or len(reply.cards) != 1:
        return None
    if reply.code in {"LC", "LC1"} and re.search(
        r"\b(?:san|dat|dau ong|dat ong|vi tri ong|ha thap)\b", t
    ):
        position = next((s for s in reply.steps if "sàn" in s), "")
        if position:
            return replace(reply, text=position)
    if reply.code in {"UE", "UB"} and re.search(
        r"\b(?:mot|1|moi|it) (?:cai|chiec|do|bo|khan)|\bqua it\b", t
    ):
        return "next"
    if reply.code in {"IE", "4C", "E10", "E11"} and re.search(
        r"\b(?:voi khac|nuoc ben|nuoc van (?:chay|manh|co))\b", t
    ):
        if "vòi nước khác" in reply.steps[reply.completed - 1] and re.search(
            r"\b(?:manh|tot|binh thuong|deu|khong yeu)\b", t
        ):
            return "next"
        return replace(
            reply,
            text="Mình cần kiểm tra riêng đường cấp vào máy này.\n" + reply.steps[0],
        )
    if t.isdigit() and 1 <= int(t) <= len(reply.steps):
        n = int(t)
        return replace(
            reply,
            completed=max(reply.completed, n),
            text=f"Bước {n} · {reply.code}\n{n}. {reply.steps[n - 1]}",
        )
    if action == "why":
        reason = explain(card, card.get("by_symptom", False))
        return replace(reply, text=reason)
    if action == "risk":
        if card["info"]:
            msg = (
                card["meaning"]
                + ". Đây là thông báo theo hướng dẫn của dòng máy đang tra."
            )
        else:
            msg = "Sách cho phép thử các bước bên ngoài máy. Mình không thể kết luận thiết bị an toàn chỉ từ một mã."
        return replace(
            reply,
            text=msg
            + " Nếu có dấu hiệu bất thường hoặc đã làm đủ các bước mà lỗi vẫn còn, hãy dừng và liên hệ bảo hành.",
        )
    if action == "all":
        listing = "\n".join(f"{i}. {s}" for i, s in enumerate(reply.steps, 1))
        return replace(
            reply,
            text=f"Bạn có thể xem cả {len(reply.steps)} bước dưới đây. Mình vẫn giữ tiến độ ở bước {reply.completed}.\n"
            + listing
            + "\nNếu làm xong mà máy vẫn báo, hãy dừng và liên hệ bảo hành.",
        )
    if action == "repeat":
        num = re.search(r"\bbuoc (?:so |thu )?([1-9])\b", t)
        n = (
            int(num[1])
            if num
            else (
                1
                if re.search(r"\b(dau|thu nhat)\b", t)
                else max(1, reply.completed - 1)
                if "truoc" in t
                else reply.completed
            )
        )
        if n > len(reply.steps):
            return replace(
                reply,
                text=f"Phần này có {len(reply.steps)} bước. Bạn đang ở bước {reply.completed}.",
            )
        return replace(
            reply, text=f"Mình nhắc lại bước {n} nhé.\n{n}. {reply.steps[n - 1]}"
        )
    if action in {"next", "solved", "handoff"}:
        return action
    return None


def new_machine(text):
    return bool(
        re.search(
            r"\b(?:may khac|cai khac|may moi|may thu (?:hai|2)|thiet bi khac|doi may|(?:doi|chuyen) (?:qua|sang) (?:cai|may|hang|lg|samsung|panasonic|electrolux|daikin)|"
            r"another (?:machine|washer|ac|appliance)|different (?:machine|washer|ac|appliance)|switch to)\b",
            clean(text),
        )
    )


def update_device(previous, q, text, possible):
    reset = new_machine(text)
    reset = (
        reset
        or (q.brand and previous.brand and q.brand != previous.brand)
        or (q.device and previous.kind and q.device != previous.kind)
    )
    form = cabinet(text)
    if reset or q.conflict:
        previous = Device()
    compatible = (
        not q.codes
        or not previous.brand
        or any(possible(c, previous.brand) for c in q.codes)
    )
    if not q.brand and not compatible:
        previous = Device()
    model = q.model or (previous.model if not form or previous.form == form else "")
    if q.model and q.model != previous.model:
        previous = Device(brand=previous.brand)
    return Device(
        q.brand or previous.brand,
        model,
        form or previous.form,
        q.device or previous.kind,
    )


def topic(text):
    t = clean(text)
    # Không thay bằng mã nếu người hỏi chỉ mô tả. Dùng mô tả rõ hơn để tìm trang.
    rules = (
        (
            r"\b(?:nuoc vo|do nuoc vo|vua vao|nuoc vua vao|nuoc vao) (?:roi |la |da |lai |vua )*(?:chay |thoat |xa )?(?:ra|xa) (?:lien|ngay|luon)|\bvua vao vua ra\b",
            "nước vừa vào đã thoát ngay",
        ),
        (
            r"\b(?:dong nuoc|con day nuoc|nuoc van day|nuoc con day|nuoc qua nhieu trong long|nuoc con nguyen|nuoc (?:ko|khong|k) chiu ra|khong xa nuoc)\b",
            "máy không xả nước",
        ),
        (
            r"\b(vua (?:vao|cap|lay).{0,15}(?:thoat|xa)|nuoc vao (?:roi |lai )?(?:thoat|xa) (?:luon|ngay))\b",
            "nước vừa vào đã thoát ngay",
        ),
        (
            r"\b(?:nuoc (?:van |con |cu |bi |dang )*(?:nam|dong|day|u|ngap|mac ket) (?:lai )?(?:trong|o|duoi)|(?:long giat|trong long|trong may) (?:van |con |bi )*(?:nuoc|day nuoc|dong nuoc)|(?:ko|khong|k|chang) (?:chiu |the )?(?:bom|thoat|xa|rut|day) (?:nuoc )?(?:ra|duoc)|(?:nuoc|may) (?:van |mai )?(?:k|khong|ko|chang) (?:chiu )?(?:thoat|rut|xa)|ket nuoc|nuoc (?:khong|ko|k) (?:chiu )?chay ra)\b",
            "máy không xả nước",
        ),
        (
            r"\b(?:nuoc (?:cap )?(?:vao (?:rat )?(?:it|nho giot|ri ri|cham|yeu)|(?:ko|khong|k|chang) (?:chiu )?(?:cap|vao|bom vao))|(?:ko|khong|k|chang) (?:chiu |the |thay |co )?(?:hut|lay|vao|cap|co) (?:duoc )?nuoc|long (?:van )?kho rang|cap nuoc (?:qua |rat )?(?:lau|cham|yeu))\b",
            "máy không cấp nước",
        ),
        (
            r"\b(?:nhay (?:lung tung|loan xa)|rung (?:ban|bat|lac|manh|du|qua|rat)|keu (?:rat |qua )?(?:to|on)|on (?:qua|ao)|nhay khoi|lac (?:du|manh)|rung khi vat)\b",
            "máy rung và phát tiếng ồn",
        ),
        (
            r"\b(?:phong (?:van )?(?:nong|ham|khong mat|chang mat)|(?:ko|khong|k|chang) (?:du |thay |duoc )?(?:mat|lanh)|lanh (?:yeu|kem)|chi (?:thay )?(?:co )?(?:gio|quat)|thoi (?:toan |ra )?gio nong)\b",
            "hiệu quả làm lạnh kém phòng không mát",
        ),
        (
            r"\b(?:quan ao|do giat|do) (?:bi |van |con )*(?:nhan|nhau)\b",
            "quần áo bị nhăn",
        ),
        (
            r"\b(?:mui (?:hoi|moc|am)|hoi (?:qua|moc)|boc mui|co mui la)\b",
            "lồng giặt có mùi ẩm mốc",
        ),
        (
            r"\b(?:ngan .{0,10}con .{0,10}(?:bot|nuoc) giat|bot giat (?:van |con )*(?:du|sot|khong tan))\b",
            "bột giặt còn dư trong ngăn",
        ),
        (
            r"\b(?:qua troi bot|bot (?:nhieu|day|qua)|rat nhieu bot)\b",
            "quá nhiều bọt khi giặt",
        ),
    )
    for pattern, phrase in rules:
        if re.search(pattern, t):
            return phrase
    return extract_bilingual_topic(text)


def general(t):
    if re.search(
        r"\b(?:ho tro (?:nhung |cac )?(?:dong|may|model|hang|thiet bi)|(?:hang|may|dong may|thiet bi|model) nao|cac hang ho tro|danh sach (?:may|model|hang)|biet (?:nhung |cac )?hang)\b",
        t,
    ):
        return "Mình tra được máy giặt Samsung, LG, Electrolux và điều hòa Panasonic, Daikin. Bạn có thể gửi tên máy trên tem để mình kiểm tra đúng dòng."
    if re.search(
        r"\b(?:thoi tiet|danh de|bong da|gia vang|chung khoan|lam tho|ke chuyen|viet code|tin tuc|an gi|di du lich|dien thoai iphone)\b",
        t,
    ):
        return "Mình chỉ hỗ trợ máy giặt và điều hòa. Nếu cần, bạn cứ mô tả hiện tượng, chẳng hạn “máy giặt còn nước trong lồng”."
    if re.search(
        r"\b(?:ban (?:co the )?(?:giup|lam|ho tro|giai dap|tra cuu|biet) (?:duoc )?(?:nhung )?(?:gi|dieu gi)|ban la ai|cach (?:su dung|dung) (?:bot|chat|ban)|bat dau (?:tu dau|the nao)|minh can (?:duoc )?(?:giup do|ho tro))\b",
        t,
    ):
        return "Mình có thể giúp bạn đọc mã lỗi, tìm nguyên nhân theo triệu chứng và hướng dẫn sử dụng máy. Nếu chưa biết mã, bạn cứ gửi ảnh nguyên máy hoặc kể điều bạn thấy."
    if re.search(r"\b(?:gui anh|chup anh|chup the nao|chup ra sao|chup cho nao)\b", t):
        return "Bạn bấm dấu + cạnh ô nhập rồi chọn ảnh. Ảnh toàn máy giúp nhận dạng thiết bị. Để đọc mã, chụp thêm màn hình chính diện, rõ cả những ký tự đang sáng. Nếu gửi tem, hãy che số sê-ri và mã QR."
    return english_help_message(t)


def spoken(text):
    """Chỉ sửa cách gõ có ngữ cảnh, tránh đổi một mã DC thật."""
    t = re.sub(r"\b(?:ko|k0|khum|khong|hông)\b", "không", text, flags=re.IGNORECASE)
    t = re.sub(r"\bđc\b", "được", t, flags=re.IGNORECASE)
    t = re.sub(
        r"\bdc\b(?=\s+(?:ko|k|không|nút|phím|máy|vậy|rồi|chưa|khum|hông|thế|ạ|nữa))",
        "được",
        t,
    )
    t = re.sub(
        r"\b(?:bấm|nhấn|mở|tắt|bật|đóng|giặt|xả|vắt|chạy|vào|lấy|xem|làm|cho|không)\s+dc\b",
        lambda m: m[0][:-2] + "được",
        t,
    )
    # Chỉ nhận phủ định rõ trong một liệt kê, không gỡ cảnh báo còn dấu hiệu
    # cháy trước đó (như “hết khói” hoặc “không còn khói nữa”).
    if (
        re.search(r"\bkhông (?:có )?khói\b", t, re.IGNORECASE)
        and re.search(r"\bkhông (?:có )?cháy\b", t, re.IGNORECASE)
        and not re.search(
            r"\b(?:nữa|trước|nãy|vừa|mới|liệu|lúc|suýt|đã|dập|hơi|hình như|bây giờ|biết|tưởng|hết|chắc|nếu)\b",
            t,
            re.IGNORECASE,
        )
    ):
        t = re.sub(
            r"\bkhông (?:có )?(?:cháy|khói)(?=\s*[,;])", " ", t, flags=re.IGNORECASE
        )
    return t.strip()


def question_for(text, reply):
    """Giữ thông tin tối thiểu để hỏi bổ sung. Không lưu câu không liên quan."""
    if reply.status == "product":
        return " ".join("mã " + code for code in stated(text).codes)
    if reply.status == "pending":
        return topic(text)
    if reply.status in {"ask_brand", "ask_model", "blink"}:
        return text[:320]
    if reply.status in {"answer", "guide"} and reply.cards:
        card = reply.cards[0]
        if card.get("kind") == "guide":
            return card["topic"]
        if reply.code and not card.get("by_symptom"):
            return " ".join("mã " + d["code"] for d in reply.cards if d.get("code"))
        return topic(text) or card.get("meaning", "")
    if reply.status == "not_found":
        if re.search(
            r"\b(?:lam mat|lam lanh|mat|lanh) (?:sieu |that )?(?:nhanh|gap)\b",
            clean(text),
        ):
            return "Làm lạnh nhanh"
        raw = stated(text)
        if raw.codes:
            return " ".join("mã " + c for c in raw.codes)
        without_id = re.sub(
            r"(?<!\w)(?=[\w/-]*\d)(?=[\w/-]*[a-zA-Z])[a-zA-Z0-9/-]{4,32}(?!\w)",
            " ",
            text,
        )
        if len(without_id) <= 200 and re.search(
            r"\b(?:khoa|hen|loc|may giat|dieu hoa|may lanh|vat|say|giat|quat|gio|them|lam lanh|dieu khien|ve sinh|pin|nhiet do|sach)\b",
            clean(without_id),
        ):
            return without_id
    return ""


def needs_model(t):
    return bool(
        re.search(
            r"\b(?:khong (?:biet|ro|nho|thay|tim (?:ra|duoc))|tim o dau|xem (?:o dau|cho nao|nhu the nao)|tem (?:nam|o|dan)|ma may o dau|model (?:la gi|nam|o dau)|xem ten may|doc (?:o dau|cho nao))\b",
            t,
        )
    )


def requests_copy(text, q):
    """Có thể nhắn một nhãn kèm lời đính chính. Giữ chủ đề cũ khi chỉ đổi nhãn."""
    t = clean(text)
    if q.codes or q.conflict or new_machine(text):
        return False
    if q.model and re.search(
        r"\b(?:dung la|phai la|nhin lai|xem lai tem|doc nham|ten tren tem|nham tem|ghi tren|tem ghi|ma may la|tren may la|nham may|may me|may ben|cung hen|nhu vay|moi dung)\b",
        t,
    ):
        return not re.search(
            r"\b(?:co ma|bao them|muon|loi khac|co mui|khong chay|loi moi|vat rieng|chi vat|ve sinh|lam sach|say|hen gio|bip|khoa tre em|them duoc|them do|addwash|nhiet do|tang gio)\b",
            t,
        )
    return identity(text, q)
