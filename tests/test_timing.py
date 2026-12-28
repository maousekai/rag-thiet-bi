"""Đo thời gian chờ ở trình duyệt. Máy chủ trả kết quả ngay khi có thể."""

import json
import shutil
import subprocess

import pytest

from src.base import ROOT

JS = (ROOT / "src/web/chat.js").read_text("utf8")


@pytest.mark.skipif(not shutil.which("node"), reason="Cần Node.js để chạy JavaScript")
def test_nhip_hoi_thoai_va_uu_tien_canh_bao():
    start = JS.index("function thinkingDelay(")
    end = JS.index("\n}", start) + 2
    probe = (
        JS[start:end]
        + """
const fast={status:"answer",danger:false};
console.log(JSON.stringify([
  thinkingDelay(fast,0,true),
  thinkingDelay(fast,1500,true),
  thinkingDelay(fast,3600,true),
  thinkingDelay(fast,0,false),
  thinkingDelay({...fast,danger:true},10,true),
  ...["emergency","error","stop","expired"].map(status=>thinkingDelay({status},0,true))
]));
"""
    )
    values = json.loads(subprocess.check_output(["node", "-e", probe], cwd=ROOT))
    assert 2000 <= values[0] <= 3000
    assert values[1] == values[0] - 1500
    assert not any(values[2:])
    assert "Đang suy nghĩ" in JS
    assert (
        JS.index("await server.send_turn(data)")
        < JS.index("thinkingDelay(reply,")
        < JS.index("loader.remove();")
    )
