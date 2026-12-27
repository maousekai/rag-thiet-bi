"""Hiểu hãng, model, mã hiển thị và xếp hạng đoạn sách."""

import re
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

from rank_bm25 import BM25Okapi

from .base import BOOKS, BRANDS, MODELS, chunks, nfc, plain, read, tokens

CODES = {b: {r["code"] for r in read("error_codes") if r["brand"] == b} for b in BRANDS}
ALL = set.union(*CODES.values())
ALIASES = {m.split("VBTB")[0]: m for m in MODELS if m.endswith("VBTB")}
ALIASES.update({m.removesuffix("ZVMV"): m for m in MODELS if m.endswith("ZVMV")})
ALIASES.update({m.replace("-", ""): m for m in MODELS})
REJECT = "Không có thông tin phù hợp trong sách đã kiểm chứng. Hãy kiểm tra hãng, model và mã trên tem hoặc liên hệ trung tâm bảo hành. Không tự tháo máy."
ASK = (
    "Máy của bạn thuộc hãng nào? Hãy chọn hãng hoặc chụp rõ tem model để tra đúng sách."
)
EMERGENCY = (
    "Dừng ngay và tránh xa máy. Không chạm vào máy, người đang tiếp xúc với điện hay chỗ nước. "
    "Chỉ ngắt cầu dao nếu có thể tiếp cận an toàn. Gọi thợ điện. Nếu có cháy, thoát ra nơi an toàn và gọi cứu hỏa 114. "
    "Nếu có người bị nạn, gọi cấp cứu 115 (Việt Nam)."
)


def emergency(text):
    raw = nfc(text).lower()
    # Giữ khác biệt giữa khói, khối và khởi, giữa cháy và chảy.
    t = " ".join(
        tokens(
            raw.replace("khối", "cum").replace("khởi", "batdau").replace("khỏi", "roi")
        )
    )
    if re.search(r"\b(mui (?:khi )?ga[s]?|ro (?:ri )?(?:khi )?gas|xi gas)\b", t):
        return "gas"
    if re.search(r"\b(cháy|khói|khét|lửa|giật tê)\b", raw):
        return True
    if re.search(
        r"\b(khet|let xet|tia lua|toe lua|xoet lua|phat lua|phat tia|ban lua|dien giat|giat dien|ro (ri )?dien|dien ro|cham dien|chap dien|phong dien|bi giat khi|te tay|giat khi cham|cham.{0,20}bi (giat|te)|boc chay|chay no|chay o cam|chay day dien|khoi(?! dong| luong| trong| ngoai| nong| lanh))\b",
        t,
    ):
        return True
    wet = r"\b(?:nuoc|uot|ngap|nong|let xet|chay xem)\b"
    electric = (
        r"\b(?:o cam|o dien|phich|day dien|day nguon|nguon dien|cau dao|o noi dien)\b"
    )
    return bool(
        re.search(wet + r".{0,64}" + electric + "|" + electric + r".{0,64}" + wet, t)
    )


def urgent(text):
    kind = emergency(text)
    if kind == "gas":
        return "Có thể có rò khí. Hãy tránh xa và ra nơi an toàn. Không chạm vào máy, không bật/tắt công tắc hoặc cầu dao ở khu vực có mùi khí. Từ nơi an toàn, gọi 114 nếu nguy hiểm, gọi 115 nếu có người bị nạn."
    return EMERGENCY if kind else ""


def leak(text):
    t = " ".join(tokens(text))
    # Loại riêng cụm phủ định, vẫn xét dấu hiệu rò khác trong cùng câu.
    t = re.sub(r"\b(khong|ko|chang|k) (he )?chay nuoc\b", "khong cap nuoc", t)
    return bool(
        re.search(
            r"\b((ro ri|ro|ri) nuoc|nuoc ((bi|dang) )?(ro|ri|tran)|tran nuoc|nuoc .{0,24}ra (san|nen)|nuoc (tren|duoi) (san|nen)|may bi ro|chay nuoc (ra|tu|ben|duoi|o|xuong)|may giat .{0,10}chay nuoc|bi chay nuoc|chay nuoc$)\b",
            t,
        )
    )


@dataclass(frozen=True)
class Query:
    text: str
    brand: str = ""
    model: str = ""
    device: str = ""
    codes: tuple = ()
    conflict: bool = False

    @property
    def books(self):
        if self.conflict:
            return []
        return [
            b
            for b, m in BOOKS.items()
            if (not self.brand or m["brand"] == self.brand)
            and (not self.device or self.device == m["device"])
            and (not self.model or self.model in m["models"].split())
        ]


def resolve(raw, brand):
    valid = CODES.get(brand, set())
    if not valid or raw in valid:
        return raw
    choices = {"O": "0O", "0": "0O", "1": "1I", "I": "1I"}
    found = {"".join(a) for a in product(*(choices.get(c, c) for c in raw))} & valid
    return found.pop() if len(found) == 1 else raw


def water_direction(text):
    t = " ".join(tokens(text))
    if re.search(r"vua .{0,12}vao|thoat (ra )?ngay|xa (ra )?ngay", t):
        return None
    if re.search(
        r"(khong|chang|ko|k) (the )?(thoat|xa|bom ra)( duoc)?( nuoc)?|nuoc (khong|ko|k) (ra|thoat|xa)|khong chiu xa|nuoc con (day|dong) trong long",
        t,
    ):
        return {"OE", "5C", "E20", "E21"}
    if re.search(
        r"(khong|chang|ko|k) (duoc |the )?(cap|lay|vao|hut|bom|do day) (duoc )?nuoc|(khong|ko|k|chang) chay nuoc vao|nuoc (khong|ko|k) (chay )?vao|nuoc (cap|chay vao|vao) (rat )?(yeu|cham)|mat nuoc",
        t,
    ):
        return {"IE", "4C", "E10", "E11"}
    return None


def symptom_hint(text):
    """Các mô tả đặc trưng đã đối chiếu với bảng mã máy giặt."""
    direction = water_direction(text)
    if direction:
        return direction
    t = " ".join(tokens(text))
    if re.search(r"\b(khoa tre (em|nho)|khoa an toan tre em|child lock)\b", t):
        return {"CL"}
    if re.search(r"\b(cua|nap) (chua|khong|ko) dong|khong dong (duoc )?(cua|nap)", t):
        return {"DE", "DC", "E40", "E41"}
    if re.search(
        r"\b(mat can bang|do (bi )?(lech|don ve|khong deu)|tai khong deu|lech tai)\b", t
    ):
        return {"UE", "UB"}
    return None


COMMON_WORDS = frozenset(
    tokens(
        "may giat dieu hoa lanh cua toi nha minh bi co khong loi sao the nao lam gi bao hay va la muon "
        "em anh chi ban thiet nay da chua dang rat qua duoc mot con cho do van de tro giup hoi thay "
        "dung luc khi o vao ra de den roi ho thi a tai trong ngoai long chay tren duoi noi moi bat tat "
        "hon thu nhu vay nhung nhieu it sang bang khac nguoi tung biet phai voi ai khoang ma giong mua "
        "mach nguon dien tu cung nhe ak can cach chu hai dinh chuc nang se phan nen he thong su viec "
        "keu tam xem lien"
    )
)


def symptom_terms(q):
    """Bỏ những từ chỉ ngữ cảnh, chỉ dùng bằng chứng về hiện tượng."""
    words = set(tokens(q.text)) - set(tokens(q.brand + " " + q.model))
    words -= COMMON_WORDS
    t = " ".join(tokens(q.text))
    if re.search(r"\b(keu|on ao|am i|am thanh lon|rung lac)\b", t):
        words.add("on")
    if "lanh" in tokens(q.text) and re.search(
        r"\b(khong lanh|lanh kem|kem lanh|chang mat)\b", t
    ):
        words.update({"mat", "kem"})
    if "khong hoat dong" in t or re.search(r"\b(khong|ko|cham) chay\b", t):
        words.add("hoat")
    return words


def internal_work(text):
    return bool(
        re.search(
            r"\b(thao (roi|vo|may|nap|bo|day|long|ong ben trong|than|cum|mang|ra)|mo (vo|than may)|bo (mach|nguon)|dut day|khong len nguon|khong vao dien|mat dien|mat nguon|khong co dien|cau chi|mach dien|mach in|pcb|dau day|day (dien|nguon) (bi )?(dut|ho|nut)|(?:dut|ho|nut) (?:day )?(dien|nguon)|may nen|sua dong co|sua bom|thay bom|cham vao day|thay cam bien|dau tat|tu sua dien|nap ga[s]?|bom ga[s]?|do dien|thay tu|noi tat|cau tat|vo hieu hoa khoa an toan|noi day|thay dong co|sua may nen)\b",
            " ".join(tokens(text)),
        )
    )


def parse_query(text, brand="", model=""):
    text = nfc(text.strip())
    norm = plain(text)
    brands = {b for b in BRANDS if re.search(rf"\b{b.lower()}\b", norm)}
    if brand:
        brands.add(brand)
    if re.search(r"\b(sam sung|ss)\b", norm):
        brands.add("Samsung")
    if re.search(r"\bpana\b", norm):
        brands.add("Panasonic")
    device = (
        "máy giặt"
        if "may giat" in norm
        else ("điều hòa" if re.search(r"may lanh|dieu hoa", norm) else "")
    )
    models = set()
    unknown = bool(
        re.search(
            r"\b(toshiba|aqua|hitachi|sharp|mitsubishi|casper|sony|bosch|tcl tv|tu lanh|tivi|lo vi song|may rua bat|may say toc|tu dong lanh|tu dong lg|tu cap dong|noi com|may hut bui|may loc nuoc|may loc khong khi|bep tu|dien thoai|binh nong lanh|may rua chen|lo nuong|quat dien|may say quan ao|vay tien|tra tien dien|ton dien|cua hang|gia ban|bao nhieu tien)\b",
            norm,
        )
    )
    rest = re.sub(r"(?<=\w)/(?=[A-Za-z0-9]{2,3}\b)", " ", text.upper())
    for val in re.findall(r"(?<!\w)[A-Z0-9][A-Z0-9\-\/]{3,24}(?!\w)", rest) + (
        [model.upper()] if model else []
    ):
        v = val.strip().split("/")[0]
        m = ALIASES.get(v.replace("-", ""), v)
        if re.fullmatch(r"WA(?:12|14)CG5886[A-Z0-9]{0,2}", v):
            m = v[:10]
        if m in MODELS:
            brands.add(BOOKS[MODELS[m]]["brand"])
            models.add(m)
            rest = rest.replace(val, " ")
        elif (model and val == model.upper()) or (
            re.search(r"[0-9]", v)
            and re.search(r"[A-Z]", v)
            and not re.fullmatch(r"\d+(?:KG|PHUT|GIAY|V|HZ|ML|BTU)", v)
        ):
            unknown = True
    if re.search(r"\bmodel\s*[:#-]?\s*[a-z0-9]{4,}", norm) and not models:
        unknown = True
    b = next(iter(brands), "")
    rest = re.sub(
        r"\b([A-Z]{1,2})\s+([0-9]{1,2})\b",
        lambda m: (
            m[1] + m[2]
            if len(m[1]) == 1 or m[1] in {"EH", "EF", "EA", "AC", "DC", "PC"}
            else m[0]
        ),
        rest,
    )
    rest = re.sub(r"\b([134589])\s+(C[12]?)\b", r"\1\2", rest)
    raw = []
    for hit in re.finditer(r"(?<!\w)[A-Z0-9]{2,3}(?!\w)", rest):
        val = hit[0]
        if val in {"LG", "SS", "KG", "ON", "OFF", "DC"} and not (
            val == "DC" and b in ("Samsung", "")
        ):
            continue
        marker = bool(
            re.search(
                r"\b(?:mã|lỗi|báo|code|hiện|ma|loi|bao)\s*[:\-]?\s*$",
                rest[: hit.start()],
                re.IGNORECASE,
            )
        )
        if (
            (
                marker
                and val.isalpha()
                and val
                not in {"MAY", "LOI", "NUOC", "MA", "CO", "LA", "KHI", "BI", "GÌ"}
            )
            or val in ALL
            or (
                marker
                and val.isdigit()
                and not re.match(
                    r"\s*(phut|giay|kg|lan|gio)\b", plain(rest[hit.end() :])
                )
            )
            or (
                any(x.isdigit() for x in val)
                and not val.isdigit()
                and not re.match(r"\d+(KG|V|M|H|L|G|P)$", val)
            )
            or (marker and val in {"OO", "IЕ", "HOO", "EHO", "EFO", "UO", "ZZ", "XX"})
            or (val in ("EHO", "EFO", "UO", "HOO"))
        ):
            if (
                val == "DE"
                and " de " in text
                and not marker
                and (
                    re.search(
                        r"\bde (lam|bat|tat|ve sinh|dung|cho|thay|mo|dong|giat)\b", norm
                    )
                    or not re.search(r"\b(lg|ma|loi|bao) de\b", norm)
                )
            ):
                continue
            raw.append(resolve(val, b))
    return Query(
        text,
        b,
        next(iter(models), ""),
        device,
        tuple(dict.fromkeys(raw)),
        unknown or len(brands) > 1 or len(models) > 1,
    )


@dataclass
class Search:
    status: str
    query: Query
    hits: list
    missing: tuple = ()


@lru_cache(maxsize=1)
def _corpus():
    docs = chunks()
    return docs, BM25Okapi([tokens(d["text"] + " " + d["models"]) for d in docs])


class Retriever:
    def __init__(self, index=None):
        self.index = index
        self.docs, self.bm25 = _corpus()
        self.by_id = {d["id"]: d for d in self.docs}

    def pages(self, q):
        """Chọn đúng trang có từ khóa trong đoạn giao nhau giữa các trang."""
        focus = [
            w
            for w in tokens(q.text)
            if w
            not in set(
                tokens(
                    q.brand
                    + " "
                    + q.model
                    + " máy giặt điều hòa làm sao thế nào cách để dùng cho trên muốn hỏi có xem và không"
                )
            )
        ]
        if not focus or not q.books:
            return []
        term = " ".join(focus)
        dense = dict(self.index.search(q.text, q.books, 60)) if self.index else {}
        ranked = {}
        scores = self.bm25.get_scores(focus)
        for i, d in enumerate(self.docs):
            if (
                d["book"] in q.books
                and d["kind"] == "code"
                and len(focus) >= 2
                and term in " ".join(tokens(d["meaning"]))
            ):
                for page in [d["page"], *d["other_pages"]]:
                    ranked[d["book"], page] = (
                        8,
                        d | {"page": page, "other_pages": [], "section": d["meaning"]},
                    )
            if d["book"] not in q.books or d["kind"] != "manual":
                continue
            words = d["text"].split(" · ", 1)[1].split()
            starts = list(d["offsets"].items())
            for j, (page, start) in enumerate(starts):
                end = starts[j + 1][1] if j + 1 < len(starts) else len(words)
                content = " ".join(tokens(" ".join(words[start:end])))
                coverage = len(set(content.split()) & set(focus)) / len(set(focus))
                if coverage < (1 if len(focus) <= 3 else 0.70):
                    continue
                rank = (
                    3 * (term in content)
                    + coverage
                    + scores[i] / 25
                    + dense.get(d["id"], 0)
                )
                key = (d["book"], int(page))
                if key not in ranked or ranked[key][0] < rank:
                    ranked[key] = (rank, d | {"page": int(page)})
        return [d for s, d in sorted(ranked.values(), key=lambda x: -x[0])[:3]]

    def search(self, q, variant="D"):
        if isinstance(q, str):
            q = parse_query(q)
        guided = variant == "D"
        if guided and (q.conflict or not q.books):
            return Search("not_found", q, [])
        if guided and not q.brand:
            return Search("ask_brand", q, [])
        books = q.books if guided else list(BOOKS)
        if (
            guided
            and not q.codes
            and re.search(r"\b(wifi|wi fi|mat tin hieu)\b", plain(q.text))
        ):
            return Search("not_found", q, [])
        if guided and q.codes:
            exact = []
            missing = []
            for code in q.codes:
                d = next(
                    (
                        self.by_id[f"{b}-code-{code}"]
                        for b in books
                        if f"{b}-code-{code}" in self.by_id
                    ),
                    None,
                )
                if d:
                    exact.append(d)
                else:
                    missing.append(code)
            return Search(
                "answer" if exact else "not_found",
                q,
                sorted(exact, key=lambda d: -d["danger"]),
                tuple(missing),
            )
        if variant in ("B", "C") and self.index is None:
            raise ValueError("Cần chỉ mục BGE để so sánh B/C")
        candidates = {d["id"] for d in self.docs if d["book"] in books}
        scores = {}
        if self.index is not None:
            for rank, (uid, score) in enumerate(self.index.search(q.text, books), 1):
                if uid in candidates:
                    scores[uid] = 1 / (60 + rank)
        if variant != "B":
            weights = self.bm25.get_scores(tokens(q.text))
            ids = [
                self.docs[i]["id"]
                for i in weights.argsort()[::-1]
                if weights[i] > 0 and self.docs[i]["id"] in candidates
            ]
            for rank, uid in enumerate(ids[:40], 1):
                scores[uid] = scores.get(uid, 0) + 1 / (60 + rank)
        hits = [self.by_id[x] for x in sorted(scores, key=scores.get, reverse=True)]
        if guided:
            # Chỉ giữ những thẻ đã được soát cho luồng xử lý sự cố.
            hint = symptom_hint(q.text)
            if hint and BOOKS[books[0]]["device"] == "máy giặt":
                # Có thể có nhiều sách cùng hãng. Chỉ gợi ý mã có trong ấn bản phù hợp.
                narrowed = [
                    self.by_id[f"{b}-code-{code}"]
                    for b in books
                    for code in sorted(hint)
                    if f"{b}-code-{code}" in self.by_id
                ]
                if narrowed:
                    return Search("answer", q, narrowed[:3])
                return Search("not_found", q, [])
            # Không đưa nguyên văn hướng dẫn kỹ thuật chưa thẩm định vào câu trả lời sửa máy.
            meaningful = symptom_terms(q)
            hits = [
                d
                for d in hits
                if d["kind"] != "manual"
                and meaningful.intersection(tokens(d["meaning"]))
            ]
        return Search("answer" if hits else "not_found", q, hits[:3])
