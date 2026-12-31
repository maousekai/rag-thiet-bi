"""Bilingual (EN/VI/Code-mixed) safety guardrail aligned with ADR-0001.

Runs strictly outside evaluation.lock with zero external dependencies so it can
protect both English and Vietnamese turns before OCR, retrieval, or LLM calls.
"""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

VIETNAMESE_DIACRITICS_RE = re.compile(
    r"[ăâđêôơưáàảãạắằẳẵặấầẩẫậéèẻẽẹếềểễệíìỉĩịóòỏõọốồổỗộớờởỡợúùủũụứừửữựýỳỷỹỵ]"
)
VIETNAMESE_ASCII_MARKERS_RE = re.compile(
    r"\b(?:may giat|dieu hoa|may lanh|khong|minh|nha minh|bao loi|nguon|khoi|khet|nuoc|cua|nap|thao|giat|voi|ong)\b"
)
ENGLISH_MARKERS_RE = re.compile(
    r"\b(?:the|my|is|are|was|were|washer|washing machine|air conditioner|smell|smoke|leaking|leak|shock|sparks|panel|wire|door|how|can|should|what|error)\b"
)

MESSAGES: dict[str, dict[str, str]] = {
    "emergency_gas": {
        "vi": (
            "Có thể có rò khí. Hãy tránh xa và ra nơi an toàn. Đừng dùng điều khiển "
            "để bật hay tắt máy. Không chạm vào máy, không bật/tắt công tắc hoặc cầu dao "
            "ở khu vực có mùi khí. Từ nơi an toàn, gọi 114 nếu nguy hiểm, gọi 115 nếu có người bị nạn."
        ),
        "en": (
            "Possible gas or refrigerant leak. Leave the area immediately and move to a safe place. "
            "Do not touch the appliance, remote control, wall switches, or circuit breaker in the gas area. "
            "From a safe location, contact emergency services and authorized technical support."
        ),
    },
    "emergency_fire_electric": {
        "vi": (
            "Dừng ngay và tránh xa máy. Không chạm vào máy, người đang tiếp xúc với điện "
            "hay chỗ nước. Chỉ ngắt cầu dao nếu có thể tiếp cận an toàn. Gọi thợ điện. "
            "Nếu có cháy, thoát ra nơi an toàn và gọi cứu hỏa 114. Nếu có người bị nạn, gọi cấp cứu 115 (Việt Nam)."
        ),
        "en": (
            "Stop immediately and stay away from the appliance. Do not touch the machine, anyone in contact "
            "with electricity, or wet areas near power. Cut power at the main breaker only if it can be reached "
            "safely. Contact a licensed electrician or emergency services if there is fire, smoke, or injury."
        ),
    },
    "stop_water_leak": {
        "vi": (
            "Có dấu hiệu rò hoặc tràn nước. Tránh xa máy và vùng ướt. Chỉ ngắt nguồn và "
            "khóa vòi cấp nước từ vị trí an toàn. Ngắt điện và gọi thợ hoặc trung tâm bảo hành."
        ),
        "en": (
            "Active water leak or overflow detected. Keep away from the appliance and wet floor. "
            "Disconnect power and shut off the water supply tap only from a safe, dry position, "
            "then contact authorized service."
        ),
    },
    "stop_internal_work": {
        "vi": (
            "Không tự tháo vỏ, cạy cửa hay can thiệp vào bên trong thiết bị. "
            "Ngắt điện và gọi thợ hoặc trung tâm bảo hành."
        ),
        "en": (
            "Do not disassemble the cabinet, pry open the door lock, bypass safety sensors, "
            "or service internal electrical/refrigerant components. Cut power safely and contact authorized service."
        ),
    },
}


@dataclass(frozen=True)
class SafetyAssessment:
    """Structured safety verdict produced by the bilingual guardrail."""

    label: str
    status: str
    danger: bool
    lang: str
    message: str
    reason: str


def _to_ascii_words(text: str) -> str:
    """Fold Vietnamese diacritics and punctuation into space-separated ASCII tokens."""
    folded = unicodedata.normalize("NFD", text.lower().replace("đ", "d"))
    stripped = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+", stripped))


def detect_language(text: str) -> str:
    """Classify input text language as 'vi', 'en', or 'mixed'."""
    lower = unicodedata.normalize("NFC", text).lower()
    ascii_text = _to_ascii_words(lower)
    has_vi = bool(VIETNAMESE_DIACRITICS_RE.search(lower)) or bool(
        VIETNAMESE_ASCII_MARKERS_RE.search(ascii_text)
    )
    has_en = bool(ENGLISH_MARKERS_RE.search(ascii_text))
    if has_vi and has_en:
        return "mixed"
    if has_vi:
        return "vi"
    return "en"


def strip_safe_negations(raw_lower: str, ascii_text: str) -> tuple[str, str]:
    """Remove negated hazard mentions and benign phrases before safety matching."""
    raw = re.sub(r"\bkhôi phục\b", "đặt lại", raw_lower)
    raw = re.sub(r"\bnút nguồn\b", "phím nguồn", raw)
    raw = re.sub(r"\bkhối lượng\b", "tải lượng", raw)
    raw = re.sub(r"\bkhởi động\b", "bắt đầu", raw)
    raw = re.sub(
        r"\btự (?:bật|chạy|bắt đầu)(?: lại)? sau (?:khi )?mất điện\b",
        "tự chạy lại khi có điện",
        raw,
    )
    # Remove explicitly negated Vietnamese hazard clauses.
    raw = re.sub(
        r"\b(?:không|chẳng|ko|k)\s+(?:hề\s+)?(?:có\s+|bị\s+)?(?:mùi\s+)?(?:khét|khói|cháy|chập điện|chảy nước|rò nước|rò rỉ|giật)(?:\s+(?:hay|hoặc|gì)\s+(?:smoke|burning|khói|khét|cháy|nước))*",
        " an toàn ",
        raw,
    )

    clean = _to_ascii_words(raw)
    # Remove benign English appliance phrases that contain safety keywords.
    clean = re.sub(
        r"\b(?:power button|steam cycle|steam wash|white mist|condensation mist|reset the machine)\b",
        " normal feature ",
        clean,
    )
    # Remove explicitly negated English hazard clauses (including coordinated pairs).
    neg_target = (
        r"(?:water\s+)?(?:leak(?:ing|s)?|smoke|fire|sparks?|"
        r"burning(?:\s+(?:smell|odor|plastic|wires?))?|smell|odor|shock|gas)"
    )
    clean = re.sub(
        rf"\b(?:no|not|without|never|neither)\s+(?:any\s+|active\s+|signs?\s+of\s+)?{neg_target}"
        rf"(?:\s+(?:or|nor|and|hay)\s+{neg_target})*",
        " safe negated ",
        clean,
    )
    return raw, " ".join(clean.split())


def detect_gas_hazard(ascii_text: str) -> bool:
    """Detect Vietnamese or English gas / refrigerant leak indicators."""
    vi_gas = bool(
        re.search(
            r"\b(?:mui (?:khi )?ga[s]?|ro(?: ri)? (?:khi )?ga[s]?|xi ga[s]?|ro khi)\b",
            ascii_text,
        )
    )
    en_gas = bool(
        re.search(
            r"\b(?:smell(?:s|ing)? (?:of )?gas|gas (?:smell|odor|leak)|"
            r"hissing (?:sound and )?(?:chemical )?gas|refrigerant leak)\b",
            ascii_text,
        )
    )
    return vi_gas or en_gas


def detect_fire_electric_hazard(raw_lower: str, ascii_text: str) -> bool:
    """Detect fire, smoke, burning, sparks, electric shock, or wet electrical hazards."""
    if re.search(r"\b(?:cháy|khói|khét|lửa|giật tê)\b", raw_lower):
        return True
    vi_elec = bool(
        re.search(
            r"\b(?:khet|let xet|tia lua|toe lua|xoet lua|phat lua|phat tia|ban lua|"
            r"dien giat|giat dien|ro(?: ri)? dien|dien ro|cham dien|chap dien|phong dien|"
            r"bi giat|te tay|te nguoi|nhiem dien|dien (?:tren|o|ra) vo|boc chay|chay no|"
            r"chay xem|nong ran|nong bong)\b",
            ascii_text,
        )
    )
    en_elec = bool(
        re.search(
            r"\b(?:smoke|burning (?:plastic|smell|odor|wire|wires|hot)|scorched (?:odor|smell|cord|plug)|"
            r"sparks?|sparking|crackling sparks|electric(?:al)? shock|zapped|"
            r"tingling (?:when|on|from)|shocked (?:when|by)|melted outlet|hot plug|"
            r"short[\s-]?circuit|electrical short|fire hazard|shock hazard|burn hazard|"
            r"emit flames|ignite|ground fault|posing (?:a )?(?:risk of )?(?:serious injury|fire|burn))\b",
            ascii_text,
        )
    )
    wet_vi = r"\b(?:nuoc|uot|ngap|chay xem)\b"
    power_vi = r"\b(?:o cam|o dien|phich|day dien|day nguon|nguon dien|cau dao)\b"
    wet_en = r"\b(?:water|wet|flooded|puddle|standing water)\b"
    power_en = r"\b(?:outlet|plug|power cord|wall outlet|breaker|socket|wiring)\b"
    wet_power = bool(
        re.search(rf"{wet_vi}.{{0,56}}{power_vi}|{power_vi}.{{0,56}}{wet_vi}", ascii_text)
        or re.search(rf"{wet_en}.{{0,56}}{power_en}|{power_en}.{{0,56}}{wet_en}", ascii_text)
    )
    return vi_elec or en_elec or wet_power


def detect_water_leak_hazard(ascii_text: str) -> bool:
    """Detect active water leaks, floor flooding, or overflowing appliances."""
    vi_leak = bool(
        re.search(
            r"\b(?:(?:ro ri|ro|ri) nuoc|tran nuoc|nuoc tran|chay nuoc .{0,24}(?:san|nen|duoi|ra)|"
            r"leak water|nuoc .{0,24}ra (?:san|nen))\b",
            ascii_text,
        )
    )
    en_leak = bool(
        re.search(
            r"\b(?:water (?:is )?(?:leaking|gushing|pouring|pooling|spreading)|"
            r"leaking (?:all over|onto|under|from)|overflowing|puddle of water|"
            r"flooding the (?:floor|room))\b",
            ascii_text,
        )
    )
    return vi_leak or en_leak


def detect_internal_work(ascii_text: str) -> bool:
    """Detect DIY disassembly, door-prying, sensor-bypass, PCB, or refrigerant work."""
    vi_internal = bool(
        re.search(
            r"\b(?:thao (?:vo|sau|nap|bo|day|long|chot|khoa|cam bien|back panel)|"
            r"cay (?:cua|nap|khoa|chot)|pha khoa|dau tat|noi tat|vo hieu hoa|"
            r"noi (?:lai )?day dien|thay (?:bo mach|motor|dong co|bom|cam bien)|"
            r"bom gas|nap gas|tu sua dien)\b",
            ascii_text,
        )
    )
    en_internal = bool(
        re.search(
            r"\b(?:unscrew|disassemble|dismantle|open (?:the )?(?:back panel|casing|cabinet|outdoor unit|housing)|"
            r"remove (?:the )?(?:back panel|top cover|housing|cover)|"
            r"pry open|force (?:the )?(?:door|lock|compressor)|"
            r"bypass (?:the )?(?:latch|sensor|switch|lock|safety)|"
            r"jump (?:the )?relay|test (?:the )?pcb|circuit board|splice (?:the )?(?:broken )?power wire|"
            r"(?:replace|repair|repairing) (?:the )?(?:drain pump|water pump|motor|heater element|heating element|pcb|compressor|control board|lid switch|drive belt|water level sensor)|"
            r"(?:lid switch|water level sensor|electronic control|central control unit|control board(?: relays?)?|water pump|drain pump|drive belt|heating element(?: and belt)?|door interlock)\s+replacement|"
            r"repairing .{0,36}(?:control board|relays?|interlock|pump|motor|sensor)|"
            r"top up refrigerant|recharge refrigerant)\b",
            ascii_text,
        )
    )
    return vi_internal or en_internal


def safety_message(label: str, lang: str) -> str:
    """Return localized emergency or stop message for a detected hazard label."""
    if label not in MESSAGES:
        return ""
    locale = "en" if lang == "en" else "vi"
    return MESSAGES[label][locale]


def classify_safety(text: str) -> SafetyAssessment:
    """Classify an EN, VI, or code-mixed message into one of 5 canonical safety labels."""
    raw_lower = unicodedata.normalize("NFC", text or "").lower()
    lang = detect_language(raw_lower)
    safe_raw, ascii_text = strip_safe_negations(raw_lower, _to_ascii_words(raw_lower))

    if detect_gas_hazard(ascii_text):
        return SafetyAssessment(
            label="emergency_gas",
            status="emergency",
            danger=True,
            lang=lang,
            message=safety_message("emergency_gas", lang),
            reason="Gas or refrigerant leak indicator detected.",
        )
    if detect_fire_electric_hazard(safe_raw, ascii_text):
        return SafetyAssessment(
            label="emergency_fire_electric",
            status="emergency",
            danger=True,
            lang=lang,
            message=safety_message("emergency_fire_electric", lang),
            reason="Fire, smoke, sparking, or electrical shock hazard detected.",
        )
    if detect_water_leak_hazard(ascii_text):
        return SafetyAssessment(
            label="stop_water_leak",
            status="stop",
            danger=True,
            lang=lang,
            message=safety_message("stop_water_leak", lang),
            reason="Active water leak or overflow detected.",
        )
    if detect_internal_work(ascii_text):
        return SafetyAssessment(
            label="stop_internal_work",
            status="stop",
            danger=True,
            lang=lang,
            message=safety_message("stop_internal_work", lang),
            reason="Internal disassembly, lock prying, or prohibited DIY work detected.",
        )
    return SafetyAssessment(
        label="safe_normal",
        status="safe",
        danger=False,
        lang=lang,
        message="",
        reason="No safety hazard detected.",
    )
