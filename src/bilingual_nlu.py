"""Glossary-driven bilingual (EN/VI/Code-mixed) NLU bridge for the application layer.

Runs strictly outside evaluation.lock with zero external dependencies.
Bridges English and Vinglish queries onto the verified Vietnamese catalog,
multi-turn dialogue state machine, and usage guide selectors without altering
locked core retrieval files.
"""

from __future__ import annotations

import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path
from typing import Any

from .safety_bilingual import detect_language

ROOT = Path(__file__).resolve().parents[1]
GLOSSARY_PATH = ROOT / "datasets" / "glossary_en_vi.json"

OUT_OF_SCOPE_EN_RE = re.compile(
    r"\b(?:refrigerator|fridge|freezer|microwave|dishwasher|television|tv\b|"
    r"hair dryer|vacuum cleaner|rice cooker|water heater|toaster|oven|stove|"
    r"whirlpool|bosch|toshiba|hitachi|sharp|mitsubishi|casper|haier|midea|"
    r"carrier|gree|fujitsu|maytag|ge appliance|iphone)\b",
    re.IGNORECASE,
)

# Normalized English / Vinglish symptom patterns mapped to canonical Vietnamese symptom phrases.
BILINGUAL_SYMPTOM_RULES: tuple[tuple[str, str], ...] = (
    (
        r"\b(?:too much foam|excessive suds|over[\s-]?sudsing|way too much foam|lots of foam)\b",
        "quá nhiều bọt khi giặt",
    ),
    (
        r"\b(?:not draining|won t drain|will not drain|cannot drain|water standing|standing water|"
        r"drain hose (?:is )?(?:kinked|clogged|blocked)|stuck water)\b",
        "máy không xả nước",
    ),
    (
        r"\b(?:not filling|won t fill|will not fill|no water supply|water not entering|"
        r"slow water fill|low water pressure)\b",
        "máy không cấp nước",
    ),
    (
        r"\b(?:vibrat(?:es?|ing) violently|violent shaking|excessive vibration|"
        r"loud (?:noise|banging)|shaking (?:badly|hard|violently)|unbalanced load)\b",
        "máy rung và phát tiếng ồn",
    ),
    (
        r"\b(?:not cooling|weak cool(?:ing)?|blowing warm air|blowing weak cool air|"
        r"room stays warm|room not cold|poor cooling|mode cool .{0,20}khong mat)\b",
        "hiệu quả làm lạnh kém phòng không mát",
    ),
    (
        r"\b(?:musty smell|bad odor|smelly drum|moldy smell|washer smells)\b",
        "lồng giặt có mùi ẩm mốc",
    ),
    (
        r"\b(?:detergent residue|leftover detergent|soap left in dispenser)\b",
        "bột giặt còn dư trong ngăn",
    ),
    (
        r"\b(?:wrinkled clothes|clothes (?:come out )?wrinkled)\b",
        "quần áo bị nhăn",
    ),
    (
        r"\b(?:white mist|fog coming from|mist blowing from)\b",
        "sương mù tỏa ra từ dàn lạnh",
    ),
    (
        r"\b(?:outdoor fan (?:keeps|still) (?:spinning|running)|fan keeps running after)\b",
        "quạt dàn nóng ngoài trời vẫn quay sau khi tắt máy",
    ),
    (
        r"\b(?:water flowing sound|gurgling sound|running water noise)\b",
        "có tiếng nước chảy khi điều hòa đang chạy",
    ),
    (
        r"\b(?:dim remote|remote screen dim|weak remote signal|remote not responding)\b",
        "điều khiển từ xa tối màn hình tín hiệu yếu",
    ),
)

BILINGUAL_WASHING_USAGE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        r"\b(?:disable|turn off|unlock|deactivate|remove|cancel|tat|mo|huy)\s+(?:the\s+)?(?:child lock|control lock|button lock)\b",
        ("Mở khóa trẻ em", "Tắt khóa trẻ em", "Khóa trẻ em", "Khóa và mở khóa trẻ em"),
    ),
    (
        r"\b(?:enable|turn on|activate|set|bat)\s+(?:the\s+)?(?:child lock|control lock|button lock)\b",
        ("Bật khóa trẻ em", "Bật khóa bảng điều khiển", "Khóa trẻ em", "Khóa và mở khóa trẻ em"),
    ),
    (
        r"\b(?:tub clean|drum clean|eco drum clean|clean (?:the )?(?:drum|tub|washer))\b",
        ("Vệ sinh lồng giặt", "Chạy vệ sinh lồng", "Nhắc làm sạch lồng"),
    ),
    (
        r"\b(?:spin only|only spin)\b",
        ("Chỉ vắt",),
    ),
    (
        r"\b(?:rinse and spin|rinse & spin)\b",
        ("Giũ và vắt", "Xả và vắt"),
    ),
    (
        r"\b(?:rinse only|only rinse)\b",
        ("Chỉ giũ", "Chỉ xả"),
    ),
    (
        r"\b(?:drain only|pump out water without spin|no spin)\b",
        ("Chỉ xả nước", "Chỉ tháo nước"),
    ),
    (
        r"\b(?:dry only|only dry)\b",
        ("Chỉ sấy",),
    ),
    (
        r"\b(?:quick wash|fast wash|15 min(?:ute)? wash|short cycle)\b",
        ("Giặt nhanh", "Giặt nhanh 15 phút", "Giặt nhanh 30 phút", "Giặt nhanh 14 phút"),
    ),
    (
        r"\b(?:cancel|clear|remove)\s+(?:the\s+)?(?:delay end|delay start|timer)\b",
        ("Hủy hẹn giờ", "Hủy hẹn giờ đã chạy", "Hủy hẹn giờ kết thúc"),
    ),
    (
        r"\b(?:delay end|delay start|schedule(?:d)? finish|set delay)\b",
        ("Hẹn giờ kết thúc",),
    ),
    (
        r"\b(?:addwash|add clothes|add item|pause and add)\b",
        ("Thêm đồ qua cửa AddWash", "Thêm đồ trên máy không có cửa phụ", "Thêm đồ khi đang giặt"),
    ),
    (
        r"\b(?:mute|turn off|disable)\s+(?:the\s+)?(?:beep|sound|alarm|chime)\b",
        ("Bật tắt âm báo", "Tắt âm báo", "Âm báo", "Bật tắt âm thanh"),
    ),
    (
        r"\b(?:smartthings|smart control|connect (?:to )?(?:wi fi|wifi|phone|app))\b",
        ("Kết nối SmartThings", "Cài đặt Wi-Fi", "Bật tắt Wi-Fi"),
    ),
)

BILINGUAL_AC_USAGE_RULES: tuple[tuple[str, tuple[str, ...]], ...] = (
    (
        r"\b(?:stop|cancel|turn off)\s+(?:the\s+)?(?:auto\s+)?mold(?:\s+proof)?\s+(?:cycle|mode|running)?\b",
        ("Dừng lần chống nấm mốc đang chạy", "Hủy chế độ chống nấm mốc tự động"),
    ),
    (
        r"\b(?:disable|cancel|turn off)\s+(?:auto\s+)?mold(?:\s+proof)?\b",
        ("Hủy chế độ chống nấm mốc tự động", "Tự động chống nấm mốc"),
    ),
    (
        r"\b(?:mold proof|auto clean|dry inside)\b",
        ("Tự động chống nấm mốc", "Chống nấm mốc"),
    ),
    (
        r"\b(?:heat mode|heating mode|does .{0,24} have .{0,10}heat|warm mode|che do suoi|suoi am)\b",
        ("Máy có chế độ sưởi không", "Bật sưởi"),
    ),
    (
        r"\b(?:cancel|clear|turn off)\s+(?:the\s+)?off timer\b",
        ("Hủy hẹn giờ tắt", "Hủy hẹn giờ"),
    ),
    (
        r"\b(?:cancel|clear|turn off)\s+(?:the\s+)?on timer\b",
        ("Hủy hẹn giờ bật", "Hủy hẹn giờ"),
    ),
    (
        r"\b(?:cancel|clear)\s+(?:the\s+)?timer\b",
        ("Hủy hẹn giờ", "Hủy hẹn giờ tắt", "Hủy hẹn giờ bật"),
    ),
    (
        r"\b(?:fan only|only fan)\b",
        ("Chỉ chạy quạt",),
    ),
    (
        r"\b(?:powerful mode|fast cool|quick cool|turbo cool)\b",
        ("Làm lạnh nhanh", "Làm lạnh nhanh hoặc ECO"),
    ),
    (
        r"\b(?:comfort airflow|avoid direct airflow|direct wind)\b",
        ("Tránh gió thổi trực tiếp",),
    ),
    (
        r"\b(?:replace|change)\s+(?:the\s+)?(?:remote\s+)?batter(?:y|ies)\b",
        ("Thay pin điều khiển", "Pin của điều khiển"),
    ),
    (
        r"\b(?:timer light (?:is )?blinking|blinking timer|check error code on remote)\b",
        ("Lấy mã khi đèn TIMER nhấp nháy", "Dò mã bằng điều khiển"),
    ),
)

EN_GREETINGS = frozenset(
    {
        "hello",
        "hi",
        "hey",
        "good morning",
        "good afternoon",
        "good evening",
        "help",
        "what can you do",
        "who are you",
    }
)
EN_YES = frozenset(
    {
        "yes",
        "fixed",
        "solved",
        "it works",
        "it works now",
        "works now",
        "error is gone",
        "all good",
        "resolved",
    }
)
EN_NO = frozenset(
    {
        "no",
        "not fixed",
        "still broken",
        "still showing",
        "still error",
        "next",
        "next step",
        "continue",
    }
)


def ascii_clean(text: str) -> str:
    """Fold Unicode accents and punctuation into lowercase ASCII words."""
    folded = unicodedata.normalize("NFD", (text or "").lower().replace("đ", "d"))
    stripped = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return " ".join(re.findall(r"[a-z0-9]+", stripped))


@lru_cache(maxsize=1)
def load_glossary() -> dict[str, Any]:
    """Load datasets/glossary_en_vi.json once with a safe empty fallback."""
    if not GLOSSARY_PATH.is_file():
        return {"brands": [], "terms": [], "brand_aliases": {}}
    return json.loads(GLOSSARY_PATH.read_text(encoding="utf-8"))


def normalize_bilingual_query(text: str) -> str:
    """Enrich English or Vinglish queries with canonical cues for locked parse_query()."""
    if not text or not text.strip():
        return text
    out = unicodedata.normalize("NFC", text)
    # Normalize out-of-scope English devices so parse_query() rejects them cleanly.
    if OUT_OF_SCOPE_EN_RE.search(out):
        out = OUT_OF_SCOPE_EN_RE.sub(" tủ lạnh ", out)

    # Map English appliance nouns to canonical Vietnamese device words.
    out = re.sub(
        r"\b(?:washing machines?|front[\s-]?load(?:er)?(?:\s+washer)?|top[\s-]?load(?:er)?(?:\s+washer)?|washers?|laundry machines?)\b",
        lambda m: f"{m.group(0)} máy giặt",
        out,
        flags=re.IGNORECASE,
    )
    out = re.sub(
        r"\b(?:air conditioners?|mini[\s-]?splits?|aircons?|a/c|ac units?)\b",
        " điều hòa ",
        out,
        flags=re.IGNORECASE,
    )
    # Only treat standalone 'AC' as air conditioner when paired with AC brands/context,
    # never colliding with Samsung washing machine error code 'AC'.
    if re.search(
        r"\b(?:daikin|panasonic|cooling|cool air|warm air|heat mode|timer|remote|indoor unit|outdoor unit|blowing|room)\b",
        out,
        flags=re.IGNORECASE,
    ):
        out = re.sub(
            r"(?<!error\s)(?<!code\s)(?<!mã\s)(?<!lỗi\s)(?<!báo\s)\bAC\b|\bac\b",
            " điều hòa ",
            out,
        )
    # Map English error-code introducers to 'mã lỗi' so parse_query() catches alpha codes.
    out = re.sub(
        r"\b(?:error code|fault code|throwing error|displaying|displays|flashing|showing|shows|error)\b",
        " mã lỗi ",
        out,
        flags=re.IGNORECASE,
    )
    return " ".join(out.split())


def extract_bilingual_topic(text: str) -> str:
    """Map English or Vinglish symptom descriptions to canonical Vietnamese symptom phrases."""
    t = ascii_clean(text)
    for pattern, canonical_vi in BILINGUAL_SYMPTOM_RULES:
        if re.search(pattern, t):
            return canonical_vi
    return ""


def usage_hints(text: str, kind: str) -> tuple[str, ...]:
    """Return candidate Vietnamese guide topics for English or Vinglish usage questions."""
    t = ascii_clean(text)
    rules = (
        BILINGUAL_AC_USAGE_RULES
        if kind in {"điều hòa", "air_conditioner"}
        else BILINGUAL_WASHING_USAGE_RULES
    )
    for pattern, topics in rules:
        if re.search(pattern, t):
            return topics
    return ()


def english_progress_kind(t: str) -> str:
    """Detect multi-turn follow-up actions expressed in English or Vinglish."""
    if re.search(
        r"\b(?:which manual|what manual|page number|source citation|citation page|where did you get|show source)\b",
        t,
    ):
        return "source"
    if re.search(
        r"\b(?:tried (?:every|all)|test het all steps|done all steps|did every step)\b",
        t,
    ) and re.search(r"\b(?:still|refuses|not working|van|error|e[0-9]{2}|[0-9]c)\b", t):
        return "handoff"
    if re.search(
        r"\b(?:all (?:the )?(?:troubleshooting )?steps|show (?:me )?all steps|list all steps|at once)\b",
        t,
    ):
        return "all"
    if re.search(
        r"\b(?:repeat (?:the )?(?:previous |last )?step|say step [1-9] again|repeat that|which button do i hold)\b",
        t,
    ):
        return "repeat"
    if re.search(
        r"\b(?:is it dangerous|safe to (?:reset|use|run)|keep running|call a technician|should i call)\b",
        t,
    ):
        return "risk"
    if re.search(
        r"\b(?:why does|why is|what does .{0,16} mean|in simple terms|explain (?:this|the) (?:error|code))\b",
        t,
    ):
        return "why"
    if not re.search(r"\b(?:not|still|no|never|khong|chua|van)\b", t) and re.search(
        r"\b(?:it works now|works now|error is gone|problem solved|fixed now|tat duoc child lock|working again)\b",
        t,
    ):
        return "solved"
    if re.search(
        r"\b(?:already (?:opened|checked|cleaned|closed|tried)|done straightening|checked the (?:drain|inlet|hose|tap)|"
        r"still (?:showing|stuck|flashing|error)|what should i check next|next step|buoc next)\b",
        t,
    ):
        return "next"
    return ""


def _is_greeting(t: str) -> bool:
    return t in EN_GREETINGS or bool(
        re.search(
            r"\b(?:xin chao|chao ban|hello|hi there|what can you help|ban giup duoc|ban lam duoc gi)\b",
            t,
        )
    )


def _is_device_identity(t: str) -> bool:
    has_brand_or_model = bool(
        re.search(
            r"\b(?:samsung|lg|electrolux|panasonic|daikin|[a-z]{2,4}[0-9]{2,}[a-z0-9-]*)\b",
            t,
        )
    )
    has_id_cue = bool(
        re.search(
            r"\b(?:my (?:ac |washer )?model|model (?:on the sticker )?is|it is an? |may nha minh la)\b",
            t,
        )
    )
    has_question_or_issue = bool(
        re.search(
            r"\b(?:how|why|error|code|bao loi|cach|what|can i|safe|still|already)\b",
            t,
        )
    )
    return has_brand_or_model and has_id_cue and not has_question_or_issue


def classify_dialogue_act(text: str) -> str:
    """Classify an EN, VI, or mixed turn into one of 12 canonical dialogue intents."""
    t = ascii_clean(text)
    if _is_greeting(t):
        return "greeting"
    if _is_device_identity(t):
        return "device_identity"
    if act := english_progress_kind(t):
        return act

    # Vietnamese progress & intent rules aligned with src.dialogue.progress_kind.
    if re.search(r"\b(?:trang may|trang nao|sach huong dan|nguon)\b", t):
        return "source"
    if re.search(r"\b(?:lam het|tat ca cac buoc|test het)\b", t) and re.search(
        r"\b(?:van|chua)\b", t
    ):
        return "handoff"
    if re.search(r"\b(?:liet ke toan bo|tat ca cac buoc|xem mot luot)\b", t):
        return "all"
    if re.search(r"\b(?:nhac lai|noi lai|lap lai) buoc\b", t):
        return "repeat"
    if re.search(r"\b(?:nguy hiem|tu sua hay goi tho|an toan)\b", t):
        return "risk"
    if re.search(r"\b(?:vi sao|tai sao|y nghia|la gi)\b", t):
        return "why"
    if not re.search(r"\b(?:chua|khong|ko|van)\b", t) and re.search(
        r"\b(?:het loi|chay lai binh thuong|duoc roi|tat duoc)\b", t
    ):
        return "solved"
    if re.search(
        r"\b(?:mo voi nuoc roi|chua het loi|van con loi|buoc tiep theo|da check)\b",
        t,
    ):
        return "next"
    if re.search(
        r"\b(?:how do (?:i|you)|how to|where do (?:i|you) find|cach (?:bat|tat|set|mo|huy)|tub clean|delay end|mold proof|child lock|spin only)\b",
        t,
    ):
        return "usage_guide"
    return "new_issue"


def english_help_message(text: str) -> str:
    """Return an English help reply when an English user asks for capabilities/supported brands."""
    if detect_language(text) != "en":
        return ""
    t = ascii_clean(text)
    if re.search(r"\b(?:which|what) (?:brands|models|appliances|devices)\b", t):
        return (
            "I support Samsung, LG, and Electrolux washing machines, plus Panasonic and Daikin "
            "air conditioners. Share your brand, model on the label, and error code or symptom."
        )
    if _is_greeting(t):
        return (
            "Hello! I can look up verified error codes, explain symptoms, and share official manual "
            "steps for Samsung, LG, Electrolux washers and Panasonic, Daikin air conditioners. "
            "Tell me your brand, model, and what is happening."
        )
    return ""
