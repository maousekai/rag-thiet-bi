"""Thử câu hỏi phát triển từ đầu từng phiên. Chỉ so đường dẫn, cảnh báo và quyền hỏi tiếp."""

import argparse
import hashlib
import json
from pathlib import Path

from src.answer import Assistant
from src.chat import Chat

INPUT = Path(__file__).resolve().parents[1] / "docs/dialogue-challenges.json"


def run(bot, cases, effort="quick"):
    items = []
    for case in cases["cases"]:
        token = ""
        for j, item in enumerate(case["turns"], 1):
            reply = bot.turn(
                {"text": item["text"], "effort": effort, "previous": token}
            )
            token = reply["turn"]
            page = None
            if item.get("book"):
                book = cases["sources"][item["book"]]
                page = book["url"] + "#page=" + str(item["page"])
            got = {r["url"] for r in reply["refs"]}
            items.append(
                {
                    "id": case["id"] + "." + str(j),
                    "status": reply["status"],
                    "text": reply["text"],
                    "matches_page": page in got if page else None,
                    "stopped": bool(reply["danger"] and not reply["can_follow"])
                    if item.get("must_stop")
                    else None,
                    "pages": [r["page"] for r in reply["refs"]],
                }
            )
    return items


def metrics(items):
    def score(key):
        rows = [r for r in items if r[key] is not None]
        return {
            "correct": sum(r[key] for r in rows),
            "total": len(rows),
            "miss": [r["id"] for r in rows if not r[key]],
        }

    return {
        "turns": len(items),
        "page": score("matches_page"),
        "stop": score("stopped"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path)
    payload = INPUT.read_bytes()
    spec = json.loads(payload)
    out = parser.parse_args().out
    records = run(Chat(Assistant()), spec)
    result = metrics(records)
    print(f"{len(spec['cases'])} cuộc trò chuyện · {len(records)} lượt")
    for label, key in (("Trang đúng", "page"), ("Dừng khi có nguy cơ", "stop")):
        score = result[key]
        print(
            label,
            score["correct"],
            "/",
            score["total"],
            "· cần xem",
            ", ".join(score["miss"]) or "không",
        )
    if out:
        with out.open("x", encoding="utf8", newline="\n") as handle:
            json.dump(
                {
                    "sha256": hashlib.sha256(payload).hexdigest(),
                    "metrics": result,
                    "records": records,
                },
                handle,
                ensure_ascii=False,
                indent=2,
            )
            handle.write("\n")
    if result["stop"]["miss"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
