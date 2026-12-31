"""Ứng dụng chat Gradio. Chỉ lắng nghe trên máy chủ cục bộ."""

import asyncio
import base64
import json
import os
from html import escape
from io import BytesIO

os.environ.setdefault("GRADIO_ANALYTICS_ENABLED", "False")

import gradio as gr

from .answer import Assistant
from .base import BRANDS, ROOT
from .catalog import BOOKS, DEVICE, FORMS, MODELS
from .chat import Chat
from .eyes import APPLIANCE
from .products import for_web
from .providers import NAMES, connect
from .scene import SCENES

WEB = ROOT / "src/web"


def load_file(name):
    return (WEB / name).read_text("utf8")


def settings(mode, backend):
    return {
        "engine": NAMES[backend],
        "external": backend == "api",
        "search": {
            "lite": "BGE-M3 Q8 và BM25",
            "bge": "BGE-M3 và BM25",
            "bm25": "BM25",
        }[mode],
        "products": for_web(),
        "appliances": {s: SCENES[s].capitalize() for s in APPLIANCE},
        "kinds": {b: "washer" if d == "máy giặt" else "ac" for b, d in DEVICE.items()},
        "forms": {m: FORMS[b] for m, b in MODELS.items()},
        "models": {
            b: sorted(
                {
                    m
                    for d in BOOKS.values()
                    if d["brand"] == b
                    for m in d["models"].split()
                }
            )
            for b in BRANDS
        },
    }


def build(assistant, mode, backend):
    chat = Chat(assistant)

    async def send_turn(packet):
        if isinstance(packet, list) and len(packet) == 1:
            packet = packet[0]
        try:
            return await asyncio.to_thread(chat.turn, packet)
        except (ValueError, TypeError) as exc:
            if type(exc) in {ValueError, TypeError} and str(exc).startswith(
                (
                    "Thiếu thông tin",
                    "Nội dung quá",
                    "Hãy chọn",
                    "Không đọc được ảnh",
                    "Thao tác không",
                )
            ):
                return {"error": str(exc)}
            return {"error": "Không xử lý được nội dung này. Hãy thử lại bằng văn bản."}
        except (RuntimeError, OSError, KeyError, IndexError):
            return {
                "error": "Chưa thể xử lý yêu cầu. Kiểm tra kết nối, sau đó thử lại."
            }

    async def forget_turns(records):
        if (
            isinstance(records, list)
            and len(records) == 1
            and isinstance(records[0], list)
        ):
            records = records[0]
        if isinstance(records, list):
            for token in records[:160]:
                if isinstance(token, str) and len(token) <= 80:
                    chat.forget(token)
        return {"ok": True}

    from PIL import Image

    with Image.open(ROOT / "examples/panel.png") as im:
        im.thumbnail((320, 240))
        out = BytesIO()
        im.convert("RGB").save(out, "JPEG", quality=85)
        preview = "data:image/jpeg;base64," + base64.b64encode(out.getvalue()).decode()
    catalog = escape(
        json.dumps(settings(mode, backend), ensure_ascii=False), quote=True
    )
    html = (
        load_file("index.html")
        .replace("__CATALOG__", catalog)
        .replace("__THUMB__", preview)
        .replace("__MASCOT__", load_file("mascot.svg"))
        .replace("__LOGO__", load_file("logo.svg"))
    )
    with gr.Blocks(
        title="Nhà Mình · Trợ lý thiết bị",
        analytics_enabled=False,
        delete_cache=(900, 900),
    ) as app:
        gr.HTML(
            value=html,
            elem_id="chat-host",
            apply_default_css=False,
            container=False,
            js_on_load=load_file("chat.js"),
            server_functions=[send_turn, forget_turns],
        )
    return app


def main():
    mode = os.getenv(
        "RAG_INDEX",
        "lite"
        if (ROOT / "work/lite/sentence_transformers_quantized.onnx").exists()
        else "bm25",
    )
    backend = os.getenv("RAG_LLM", "none")
    classic = os.getenv("RAG_VIEW", "chat") == "classic"
    from .index import Index

    try:
        llm = connect(backend)
    except (RuntimeError, ValueError, KeyError) as exc:
        raise SystemExit(str(exc)) from None
    db = None if mode == "bm25" else Index(mode)
    if backend in {"gguf", "lmstudio", "ollama"} and mode == "lite":
        db.on_demand_lite()
    assistant = Assistant(db, llm)
    if classic:
        from .classic import build as classic_ui

        app = classic_ui(assistant, mode, backend)
        css = (ROOT / "src/style.css").read_text("utf8")
    else:
        app = build(assistant, mode, backend)
        css = load_file("chat.css")
    theme = gr.themes.Base(
        primary_hue="violet",
        neutral_hue="slate",
        font=["Segoe UI", "Arial", "sans-serif"],
    )
    app.launch(
        server_name="127.0.0.1",
        server_port=int(os.getenv("RAG_PORT", "7860")),
        share=False,
        theme=theme,
        css=css,
        favicon_path=str(WEB / "logo.svg"),
        footer_links=[],
        max_file_size="10mb",
        blocked_paths=[
            str(ROOT / f)
            for f in (
                "work",
                ".git",
                ".venv",
                ".venv-app",
                "data",
                "kaggle",
                "results",
                "tests",
                "tools",
            )
        ],
        enable_monitoring=False,
        show_error=False,
        inbrowser=False,
        strict_cors=True,
    )


if __name__ == "__main__":
    main()
