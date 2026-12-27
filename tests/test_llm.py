import pytest
from PIL import Image

from src.answer import Assistant
from src.llm import LLM, decode
from src.vision import read_image


def test_gguf_sans_reseau(monkeypatch):
    import sys
    from types import SimpleNamespace

    records = []

    class M:
        def __init__(self, **cfg):
            assert 0 <= cfg["n_gpu_layers"] <= 32

        def create_chat_completion(self, **opts):
            assert opts["temperature"] == 0
            msg = opts["messages"][0]["content"]
            records.append(msg)
            val = (
                '{"brand":"Samsung","code":"4C"}'
                if len(msg) > 1
                else '{"id":1,"page":47,"code":"4C","meaning":"Không có nước cấp vào"}'
            )
            return {"choices": [{"message": {"content": val}}]}

    noop = lambda *a, **k: None
    mtmd = SimpleNamespace(mtmd_log_set=noop, mtmd_helper_log_set=noop)
    monkeypatch.setitem(
        sys.modules,
        "llama_cpp",
        SimpleNamespace(Llama=M, llama_log_callback=lambda f: f, mtmd_cpp=mtmd),
    )
    monkeypatch.setitem(
        sys.modules,
        "llama_cpp.llama_chat_format",
        SimpleNamespace(MTMDChatHandler=noop),
    )
    llm = LLM("gguf")
    assert Assistant(llm=llm).ask("Samsung 4C").method == "llm_verified"
    assert read_image(Image.new("RGB", (20, 20)), llm).codes == ["4C"]
    assert records[-1][0]["image_url"]["url"].startswith("data:image/png;base64,")
    assert 'page":1,' not in records[0][-1]["text"]


@pytest.mark.parametrize("value", [None, [], 123, "[]", "{}", "no JSON"])
def test_noi_dung_json_khong_hop_le(value):
    assert decode(value) == {}


@pytest.mark.parametrize(
    "u",
    [
        "http://localhost:8080" + "@outside.invalid",
        "http://127.0.0.1:3000" + "@outside.invalid/v1",
        "http://abc.net",
        "https://user:password" + "@example.invalid/v1",
        "https://abc.org/?secret=abc",
        "https://",
    ],
)
def test_cam_url_co_thong_tin_dang_nhap(monkeypatch, u):
    monkeypatch.setenv("RAG_API_URL", u)
    with pytest.raises(ValueError):
        LLM("api")
