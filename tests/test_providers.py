"""Hai máy chủ cục bộ dùng chung chuẩn chat/completions."""

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

import pytest
from PIL import Image

from src.answer import Assistant
from src.providers import connect
from src.vision import read_image


@pytest.fixture
def api(monkeypatch):
    events = []
    state = {"models": ["so-tay-qwen3-vl-4b"], "status": 200}

    class Service(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def respond(self, payload, status=200):
            data = json.dumps(payload, ensure_ascii=False).encode("utf8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            events.append((self.path, self.headers.get("Authorization"), None))
            self.respond(
                {"data": [{"id": x} for x in state["models"]]}, state["status"]
            )

        def do_POST(self):
            body = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            events.append((self.path, self.headers.get("Authorization"), body))
            content = body["messages"][0]["content"]
            answer = (
                {"brand": "LG", "code": "DE"}
                if len(content) > 1
                else {
                    "id": 1,
                    "page": 47,
                    "code": "4C",
                    "meaning": "Không có nước cấp vào",
                }
            )
            self.respond({"choices": [{"message": {"content": json.dumps(answer)}}]})

    with ThreadingHTTPServer(("127.0.0.1", 0), Service) as server:
        monkeypatch.setenv("RAG_PROVIDER_PORT", str(server.server_port))
        monkeypatch.setenv("RAG_API_URL", "https://example.invalid/v1")
        monkeypatch.setenv("RAG_API_KEY", "test-khong-duoc-gui")
        monkeypatch.delenv("RAG_MODEL", raising=False)
        monkeypatch.delenv("LM_API_TOKEN", raising=False)
        monkeypatch.setenv("NO_PROXY", "")
        monkeypatch.setenv("no_proxy", "")
        t = Thread(
            target=server.serve_forever, kwargs={"poll_interval": 0.02}, daemon=True
        )
        t.start()
        try:
            yield state, events
        finally:
            server.shutdown()
            t.join()


def test_lmstudio_chay_anh_va_kiem_chung_nguon(api):
    state, events = api
    llm = connect("lmstudio")
    answer = Assistant(llm=llm).ask("Samsung 4C")
    assert answer.method == "llm_verified"
    assert read_image(Image.new("RGB", (30, 30)), llm).codes == ["DE"]
    assert [e[0] for e in events] == ["/v1/models"] + ["/v1/chat/completions"] * 2
    assert all(e[1] is None for e in events)
    body = events[-1][2]
    assert body["model"] == state["models"][0]
    assert body["temperature"] == 0
    assert body["messages"][0]["content"][0]["image_url"]["url"].startswith(
        "data:image/png;base64,"
    )


def test_ollama_va_anh_khong_dung_khoa_may_khac(api, monkeypatch):
    monkeypatch.setenv("LM_API_TOKEN", "ma-thu-cuc-bo")
    state, events = api
    state["models"] = ["qwen3-vl:4b-cloud", "qwen3-vl:4b"]
    llm = connect("ollama")
    assert Assistant(llm=llm).ask("Samsung 4C").method == "llm_verified"
    assert read_image(Image.new("RGB", (10, 10)), llm).codes == ["DE"]
    assert all(e[1] is None for e in events)
    assert all(e[2]["model"] == "qwen3-vl:4b" for e in events[1:])


def test_lmstudio_co_xac_thuc(api, monkeypatch):
    monkeypatch.setenv("LM_API_TOKEN", "ma-thu-cuc-bo")
    _, events = api
    assert Assistant(llm=connect("lmstudio")).ask("Samsung 4C").method == "llm_verified"
    assert len(events) == 2 and all(e[1] == "Bearer ma-thu-cuc-bo" for e in events)


@pytest.mark.parametrize("status", [301, 302, 401, 403, 502])
def test_tu_choi_chuyen_huong_va_loi(api, status):
    state, events = api
    state["status"] = status
    with pytest.raises(RuntimeError):
        connect("lmstudio")
    assert len(events) == 1 and events[0][0] == "/v1/models"


def test_khong_tim_nham_mo_hinh_cloud(api, monkeypatch):
    state, events = api
    state["models"] = ["qwen3-vl:4b-cloud"]
    monkeypatch.setenv("RAG_MODEL", state["models"][0])
    with pytest.raises(RuntimeError):
        connect("ollama")
    assert len(events) == 1
