"""Chọn chủ đề trong đúng ấn bản khi câu hỏi dùng cách nói thông thường."""

import re

from .bilingual_nlu import usage_hints
from .dialogue import clean


def related(t, old):
    if "khoa" in old and "cua" not in old:
        if re.search(r"\b(?:tha (?:phim|nut|tay)|buong tay|giu den|buong phim)\b", t):
            return (
                "Khi nào thả phím lúc mở khóa trẻ em",
                "Khi nào thả phím Hơi nước",
                "Khi nào thả phím OK khi mở khóa",
                old,
            )
        if re.search(r"\b(?:het chu|thoat cl|het cl|xa xong)\b", t):
            return (
                "Mở khóa sau khi máy xả xong",
                "Tắt khóa trẻ em sau khi thoát CL",
                "Mở khóa trẻ em",
                "Khóa trẻ em",
            )
        if re.search(r"\b(?:tat|ngat) (?:may|nguon)\b", t):
            return ("Khóa trẻ em", "Khóa và mở khóa trẻ em", old)
        if re.search(r"\b(?:mo|tat|go|bo|huy|het chu|buong tay)\b", t):
            return (
                "Mở khóa trẻ em",
                "Tắt khóa trẻ em",
                "Khóa trẻ em",
                "Khóa và mở khóa trẻ em",
            )
        if re.search(
            r"\b(?:anh sang|bam|nut|phim|nhac lai|giu|may giay|bao lau|khong duoc|roi sao|rinse|dry|het khoa)\b",
            t,
        ):
            return (old,)
    if "cua" in old and re.search(
        r"\b(?:addwash|cua phu|nong|nhiet do|nuoc con|do c|do do|chua mo)\b", t
    ):
        return ("Cửa phụ không mở", "Cửa vẫn khóa")
    if "lam sach long" in old or "ve sinh long" in old or "mui" in old:
        if "loc" in t and "xo" in t:
            return ("Bao lâu vệ sinh lọc xơ vải",)
        if re.search(
            r"\b(?:may lan|bao lau|dinh ky|mot lan|tan suat|thuong xuyen)\b", t
        ):
            return (
                "Bao lâu vệ sinh lồng giặt",
                "Bao lâu cần vệ sinh lồng",
                "Bao lâu vệ sinh lồng",
                "Vệ sinh định kỳ",
            )
        if re.search(
            r"\b(?:chay|nut nao|chuong trinh|bo gi|quan ao|giat chung|de do|do vao|them do|bot giat|long trong)\b",
            t,
        ):
            return ("Vệ sinh lồng giặt", "Chạy vệ sinh lồng")
    if "hen" in old or "truoc gio bat" in old:
        if re.search(r"\b(?:lap|ngay mai|hang ngay|hom sau|moi ngay)\b", t):
            return ("Hẹn giờ bật và tắt", "Hẹn giờ bật tắt")
        if re.search(r"\b(?:huy|xoa|bo|cat|ngung|doi y|khong muon hen)\b", t):
            mode = (
                "bat" if old.endswith("bat") else "tat" if old.endswith("tat") else ""
            )
            if re.search(r"\b(?:hen|gio) (?:bat|mo)\b", t):
                mode = "bat"
            elif re.search(r"\b(?:hen|gio) tat\b", t):
                mode = "tat"
            return (
                ("Hủy hẹn giờ " + mode).strip(),
                "Hủy hẹn giờ",
                "Hủy hẹn giờ đã chạy",
                "Hủy hẹn giờ kết thúc",
                "Hẹn giờ " + mode,
            )
    if "dong ho" in old and re.search(r"\b(?:12h|24h|am|pm|gio|clock)\b", t):
        return (old,)
    if "suoi" in old and re.search(r"\b(?:khong co|chua|doi|bao lau|may phut)\b", t):
        return ("Chưa có gió nóng khi bật sưởi",)
    if ("quat" in old or "nhiet do" in old) and re.search(
        r"\b(?:temp|nhiet do|doi so|tang do|giam do)\b", t
    ):
        return ("Chỉnh nhiệt độ",)
    if ("quat" in old or "nong" in old) and re.search(
        r"\b(?:trong phong|trong nha|dan lanh)\b", t
    ):
        return ("Dàn lạnh còn chạy sau khi tắt",)
    if "giu" in old and re.search(r"\bvat (?:nua|luon|tiep)\b", t):
        return ("Giũ và vắt", "Xả và vắt")
    if re.search(
        r"\b(?:phim nao|nut nao|bam gi|nut gi|an gi|nhac lai|may giay|bam lan nua|nhan lai|bam lai|noi lai|co chac|lam lai|giu bao lau|nhan may lan|bam o dau|lam nhu nao|goi y them)\b",
        t,
    ):
        return (old,)
    return ()


def washing(t):
    if re.search(r"\b(?:bao|thong bao|kiem tra)(?: ve| nguon| thieu)? cap nuoc\b", t):
        return ("Thông báo về cấp nước",)
    if re.search(r"\b(?:bao|thong bao|kiem tra)(?: ve| nguon)? (?:xa|thoat) nuoc\b", t):
        return ("Thông báo về thoát nước", "Thông báo về xả nước")
    if re.search(r"\b(?:nap|khoa|con nit|tre em|tre nho)\b", t) and re.search(
        r"\b(?:tu (?:rut|xa|thoat)|xa nuoc|xa het)\b", t
    ):
        return ("Mở nắp làm máy tự xả và hiện CL", "Khóa trẻ em")
    if re.search(r"\b(?:xa|thao|thoat|bom) (?:het )?nuoc\b", t) and re.search(
        r"\b(?:dung|khong|bo|huy) (?:can )?vat\b", t
    ):
        return ("Chỉ xả nước", "Chỉ tháo nước")
    if re.search(
        r"\b(?:khoa lai|khoa phim|khoa nut|chan (?:may |cac )?(?:phim|nut)|khoa bang dieu khien|con nit|khoi nghich|tre em|be (?:nghich|bam)|tre nho)\b",
        t,
    ) and not re.search(r"\b(?:giat do tre|do tre em|quan ao tre|do em be)\b", t):
        if re.search(r"\b(?:mo|tat|go|bo|huy) (?:cai |che do )?khoa\b", t):
            return (
                "Mở khóa trẻ em",
                "Tắt khóa trẻ em",
                "Khóa trẻ em",
                "Khóa và mở khóa trẻ em",
            )
        return (
            "Bật khóa trẻ em",
            "Bật khóa bảng điều khiển",
            "Khóa trẻ em",
            "Khóa và mở khóa trẻ em",
        )
    if re.search(
        r"\b(?:loa|tieng (?:nut|phim|bip|tit|luc bat)|am bao|tat am|am thanh|tieng keu bip)\b",
        t,
    ):
        return (
            "Bật tắt âm báo",
            "Âm báo",
            "Tắt âm báo",
            "Âm báo cuối chu trình",
            "Âm báo kết thúc",
            "Chỉnh âm báo",
            "Bật tắt âm thanh",
        )
    if re.search(
        r"\b(?:ket noi|ghep|noi dien thoai|smartthings|smart control|dieu khien tu xa|ung dung dien thoai|dung app)\b",
        t,
    ):
        return ("Kết nối SmartThings", "Cài đặt Wi-Fi", "Bật tắt Wi-Fi")
    if re.search(
        r"\b(?:dong ho|hen|hoan thanh|dat gio|muon .{0,30}xong (?:dung|luc|sau|vao)|tre .{0,6}gio)\b",
        t,
    ):
        if re.search(r"\b(?:huy|bo|cat|xoa|ngung) (?:cai )?(?:hen|gio|lich)\b", t):
            return ("Hủy hẹn giờ", "Hủy hẹn giờ đã chạy", "Hủy hẹn giờ kết thúc")
        if not re.search(r"\b(?:huy|bo|tat tieng|am bao|thay doi)\b", t):
            return ("Hẹn giờ kết thúc",)
    if re.search(
        r"\b(?:keo dai|thay doi).{0,10}(?:thoi gian|phut)|\bthoi gian (?:giat )?(?:tang|doi|thay doi|vuot)\b",
        t,
    ):
        return ("Thời gian giặt thay đổi", "Thời gian giặt với SensorWash")
    if re.search(r"\b(?:khong|dung|bo|huy)(?: can)? vat\b", t):
        if re.search(r"\b(?:thao|xa|thoat|rut|bom) (?:het )?nuoc\b", t):
            return ("Chỉ xả nước", "Chỉ tháo nước")
        if "giu" in t or "xa" in t:
            return ("Chỉ giũ", "Chỉ xả")
        if "giat" in t:
            return ("Chỉ giặt",)
    if re.search(
        r"\b(?:chi (?:can |muon |cho )?vat|vat (?:rieng|thoi|do thoi)|khong giat chi vat)\b",
        t,
    ):
        return ("Chỉ vắt",)
    if "khong say" not in t and re.search(
        r"\b(?:(?:chi |can |muon |cho )*say (?:thoi|rieng|luon)|chay kho|say (?:do|quan ao) da giat|chi say|say ma khong giat|giat xong .{0,36}con am)\b",
        t,
    ):
        return ("Chỉ sấy",)
    if re.search(
        r"\b(?:giat|do|quan ao).{0,16}(?:ban nhe|it ban|nhanh|qua loa|so qua)\b", t
    ):
        return (
            "Giặt nhanh",
            "Giặt nhanh 15 phút",
            "Giặt nhanh 30 phút",
            "Giặt nhanh 14 phút",
            "Chọn chương trình giặt",
        )
    if re.search(
        r"\b(?:chen them|nhet them|cua (?:con|phu)|addwash|them duoc chua|them khan)\b",
        t,
    ):
        return (
            "Thêm đồ qua cửa AddWash",
            "Thêm đồ trên máy không có cửa phụ",
            "Thêm đồ đang giặt",
            "Thêm đồ khi đang giặt",
        )
    if re.search(
        r"\bcua .{0,15}(?:ket|cung ngac|chua mo|khong mo|van khoa)|\bkhong mo duoc cua\b",
        t,
    ):
        return ("Cửa vẫn khóa", "Biểu tượng khóa cửa")
    if re.search(
        r"\b(?:(?:ong|nuoc) .{0,22}(?:vao|vo).{0,18}(?:ra|xa|thoat)|vua cap .{0,8}vua xa)\b",
        t,
    ) and not re.search(r"\bkhong (?:vao|cap)\b", t):
        return ("Máy vừa cấp nước vừa xả", "Vừa cấp nước vừa xả")
    if re.search(r"\b(?:loc xo|loc vai|loc soi|xo vai)\b", t):
        return ("Bao lâu vệ sinh lọc xơ vải",)
    if re.search(
        r"\b(?:nhac|den bao|hien chu).{0,18}(?:long|tub clean|drum clean)\b", t
    ):
        return ("Nhắc làm sạch lồng", "Đèn nhắc vệ sinh lồng")
    if re.search(
        r"\b(?:mui (?:am |hoi )?moc|long .{0,12}co mui|may giat .{0,10}hoi)\b", t
    ):
        return ("Lồng giặt có mùi", "Bao lâu vệ sinh lồng giặt")
    return usage_hints(t, "máy giặt")


def air(t):
    if (
        re.search(r"\b(?:ngoa[iy] (?:troi|nha|ban cong)|dan nong|cuc nong)\b", t)
        and "quat" in t
        and re.search(r"\b(?:tat|van|quay|chua ngung)\b", t)
    ):
        return ("Quạt dàn nóng vẫn quay",)
    if re.search(
        r"\b(?:doi|het|thay|yeu|lap|mua|may vien|loai|thieu) (?:cuc )?pin\b|\bpin (?:yeu|het|loai|nao)\b",
        t,
    ):
        return ("Thay pin điều khiển", "Pin của điều khiển")
    if re.search(
        r"\b(?:tranh|ne|thoi vao|xoc thang|dap vao|khong muon gio|gio thoi thang|gio thoi truc tiep|khong thoi|comfort)\b",
        t,
    ) and ("gio" in t or "comfort" in t):
        return ("Tránh gió thổi trực tiếp",)
    if re.search(r"\b(?:moc|mold)\b", t):
        if re.search(r"\b(?:hen|timer)\b", t) and "tat" in t:
            return ("Sau khi hẹn giờ tắt, máy có tự chống nấm mốc không",)
        if re.search(r"\b(?:dung ngay|dang chay|dung lan|ngung ngay)\b", t):
            return ("Dừng lần chống nấm mốc đang chạy",)
        if re.search(r"\b(?:huy|xoa|tat|ngung|khong muon|khong cho|bo)\b", t):
            return ("Hủy chế độ chống nấm mốc tự động",)
        return ("Tự động chống nấm mốc", "Chống nấm mốc")
    if re.search(
        r"\b(?:mat|lanh|lam lanh|lam mat) (?:that |sieu |cho )?(?:nhanh|gap|ngay)|\bpowerful\b",
        t,
    ):
        return ("Làm lạnh nhanh", "Làm lạnh nhanh hoặc ECO")
    if re.search(r"\b(?:bat|mo|khoi dong|chay) (?:som|truoc)(?: hon)?\b", t):
        return ("Đèn POWER nhấp nháy trước giờ bật",)
    if re.search(
        r"\b(?:bat|mo)\b.{0,40}\b(?:tat|tu nghi|dung lai|tu ngat)\b", t
    ) and re.search(r"\b(?:sau|tieng|gio|hen)\b", t):
        return ("Hẹn cả bật và tắt", "Hẹn giờ bật và tắt", "Hẹn giờ bật tắt")
    if "suoi" in t and re.search(r"\b(?:ngung|ngat|dung|tam dung|xa bang)\b", t):
        return ("Sưởi tạm dừng để xả băng",)
    if re.search(
        r"\b(?:suoi|heat|lam am|lam nong|sang nong|muon nong|chieu nong)\b", t
    ):
        return ("Bật sưởi", "Máy có chế độ sưởi không")
    if re.search(
        r"\b(?:cho gio|chi (?:muon |can |chay )?(?:gio|quat)|fan only|quat thoi|gio thoi|quat rieng|bat fan)\b",
        t,
    ):
        return ("Chỉ chạy quạt",)
    if re.search(r"\b(?:timer|den cam|den hen gio)\b", t) and re.search(
        r"\b(?:nhap nhay|chop|nhay)\b", t
    ):
        return ("Lấy mã khi đèn TIMER nhấp nháy", "Dò mã bằng điều khiển")
    if re.search(r"\b(?:huy|bo|xoa) (?:cai )?(?:hen|lich hen|gio hen)\b", t):
        if re.search(r"\b(?:bat|mo)\b", t):
            return ("Hủy hẹn giờ bật", "Hủy hẹn giờ")
        if re.search(r"\btat\b", t):
            return ("Hủy hẹn giờ tắt", "Hủy hẹn giờ")
        return ("Hủy hẹn giờ",)
    if re.search(r"\bdong ho\b", t):
        return ("Chỉnh đồng hồ điều khiển",)
    return usage_hints(t, "điều hòa")


def select_usage(text, kind, prior, rows):
    t = clean(text)
    table = {clean(r["topic"]): r for r in reversed(rows)}
    old = ""
    if prior and prior.cards:
        old = clean(prior.cards[0].get("topic", ""))
        if prior.code in {"CL", "LOC"}:
            old = "khoa tre em"
    choices = related(t, old) if old else ()
    subject = air(t) if kind == "điều hòa" else washing(t)
    if subject and (
        not choices
        or choices == (old,)
        or ("khoa" in old and "khóa" not in subject[0].lower())
    ):
        choices = subject
    if not choices:
        return None
    if choices[0] == "Chỉ xả nước":
        return next(
            (
                r
                for r in rows
                if "No Spin" in r["answer"] and "tháo nước" in r["answer"]
            ),
            None,
        )
    return next((table[clean(name)] for name in choices if clean(name) in table), None)
