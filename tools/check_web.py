"""Kiểm tra đúng giao diện chat, luồng xác nhận và hai lượt độc lập."""

import argparse
import base64
import json
import re
import secrets
from html import unescape
from time import perf_counter

import requests

from src.base import ROOT


class LocalWeb:
    def __init__(self, port=7861):
        self.url = f"http://127.0.0.1:{int(port)}"
        self.session = requests.Session()
        self.session.trust_env = False
        self.session_id = secrets.token_hex(12)
        response = self.session.get(
            self.url + "/config", timeout=(1, 4), allow_redirects=False
        )
        if response.status_code != 200:
            raise ValueError("Không nhận diện được ứng dụng.")
        cfg = response.json()
        if (
            not cfg.get("title", "").startswith("Sổ tay nhà mình")
            or cfg.get("api_prefix") != "/gradio_api"
        ):
            raise ValueError("Cổng đã có ứng dụng khác.")
        matches = [
            c
            for c in cfg["components"]
            if c.get("type") == "html"
            and c["props"].get("elem_id") == "chat-host"
            and "send_turn" in c["props"].get("server_fns", [])
        ]
        if len(matches) != 1:
            raise ValueError("Chưa thấy giao diện chat.")
        self.component = matches[0]["id"]
        catalog = re.search(r'data-catalog="([^"]+)"', matches[0]["props"]["value"])
        if not catalog:
            raise ValueError("Thiếu mô tả ứng dụng.")
        self.settings = json.loads(unescape(catalog[1]))

    def send(self, **data):
        tic = perf_counter()
        body = {
            "component_id": self.component,
            "fn_name": "send_turn",
            "session_hash": self.session_id,
            "data": data,
        }
        result = self.session.post(
            self.url + "/gradio_api/component_server",
            timeout=(2, 180),
            allow_redirects=False,
            json=body,
        )
        if result.status_code != 200:
            raise RuntimeError(f"HTTP {result.status_code}")
        packet = result.json()
        print(
            data.get("action", "lookup"),
            packet.get("status", "invalid"),
            packet.get("method", ""),
            round(perf_counter() - tic, 2),
            "s",
            flush=True,
        )
        if "error" in packet or packet.get("method") in {"offline", "ocr_backup"}:
            raise RuntimeError("Cần kiểm tra đường truyền mô hình.")
        return packet


def check(port=7861):
    a, b = LocalWeb(port), LocalWeb(port)
    print(a.settings["engine"], a.settings["search"], flush=True)
    missing = a.send(text="Máy giặt 4C")
    assert missing["status"] == "ask_brand"
    first = a.send(text="Samsung", previous=missing["turn"])
    assert (
        first["refs"][0]["url"].endswith("#page=47")
        and first["can_follow"]
        and "vòi cấp nước" in first["text"]
    )
    other = b.send(text="LG LE")
    assert other["danger"] and "Ngắt điện" in other["text"] and not other["can_follow"]
    second = a.send(action="no", previous=first["turn"])
    assert "2. " in second["text"] and "1. " not in second["text"]
    danger = b.send(action="photo", image="0", text="bốc khói")
    assert (
        danger["status"] == "emergency"
        and "114" in danger["text"]
        and not danger["reading"]
    )
    payload = base64.b64encode((ROOT / "examples/panel.png").read_bytes()).decode()
    scanned = a.send(action="photo", image=payload)
    x = scanned["reading"]
    assert x["brand"] == "LG" and x["codes"] == ["DE"] and x["model"] == "T2512VBTB"
    assert not scanned["refs"] and not scanned["can_follow"]
    confirm = {
        "action": "confirm",
        "brand": x["brand"],
        "model": x["model"],
        "codes": "DE",
    }
    assert b.send(**confirm)["status"] == "expired"
    answer = a.send(previous=scanned["turn"], **confirm)
    assert answer["refs"][0]["page"] == 31 and "Đóng cửa" in answer["text"]
    assert a.send(action="yes", previous=answer["turn"])["status"] == "solved"
    print("Đạt kiểm tra web, ảnh, nguồn, phân tách phiên và cảnh báo khẩn cấp.")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--port", type=int, default=7861)
    check(p.parse_args().port)
