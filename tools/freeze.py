"""Chỉ khóa khi đã có phép đo dev trên cùng bản mã và dữ liệu."""

import argparse
from pathlib import Path

from src.base import ROOT
from src.finetune import eligible
from tools.validate_results import checked, verify


def freeze(dev, ft=None):
    m, _, _ = verify(dev)
    checked(m["split"] == "dev" and m["results"]["D"]["n"] == 30, "trạng thái dev")
    if eligible(m) and not (ft and ft.is_file()):
        raise ValueError("Cần ghi kết quả hoặc lý do chưa tinh chỉnh trước khi khóa.")
    path = ROOT / "evaluation.lock"
    if path.exists() and path.read_text("utf8").strip() == m["sha256"]:
        return m["sha256"]
    with path.open("x", encoding="utf8", newline="\n") as f:
        f.write(m["sha256"] + "\n")
    return m["sha256"]


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("dev", type=Path)
    p.add_argument("--ft", type=Path)
    print(freeze(**vars(p.parse_args())))
