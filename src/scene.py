"""Phân loại ảnh tổng thể bằng CLIP trên máy. Không gửi ảnh cho dịch vụ tải mô hình."""

import hashlib
import os
import re
from functools import lru_cache
from pathlib import Path
from threading import Lock

import numpy as np
from PIL import Image, ImageOps

ROOT = Path(__file__).resolve().parents[1]
SCENE_FOLDER = ROOT / "work/scene"
if re.fullmatch(r"[0-9a-f]{16}", os.getenv("RAG_SCENE_KEY", "")):
    SCENE_FOLDER = SCENE_FOLDER / os.environ["RAG_SCENE_KEY"]
WEIGHTS = SCENE_FOLDER / "vision_model_quantized.onnx"
SHA256 = "583fd1110a514667812fee7d684952aaf82a99b959760c8d7dca7e0ab9839299"
LIB = ROOT / "src/library"
MEAN = np.array([0.48145466, 0.4578275, 0.40821073], np.float32)
STD = np.array([0.26862954, 0.26130258, 0.27577711], np.float32)
LOCK = Lock()
SCENES = {
    "washer_front": "máy giặt cửa trước",
    "washer_top": "máy giặt cửa trên",
    "washer": "máy giặt",
    "ac": "điều hòa treo tường",
    "remote": "điều khiển điều hòa",
    "panel": "bảng điều khiển",
    "tag": "tem thiết bị",
}


def verified(file=WEIGHTS):
    if not file.is_file() or file.stat().st_size != 89117001:
        return False
    with file.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest() == SHA256


@lru_cache(maxsize=1)
def setup():
    import onnxruntime as ort

    if not verified():
        return None
    options = ort.SessionOptions()
    options.intra_op_num_threads = 2
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    options.enable_cpu_mem_arena = False
    net = ort.InferenceSession(
        str(WEIGHTS), sess_options=options, providers=["CPUExecutionProvider"]
    )
    with np.load(LIB / "scenes.npz", allow_pickle=False) as data:
        prompts = {name: data[name] for name in data.files}
    return net, prompts


def encode(net, image):
    rgb = image.convert("RGB")
    frames = [ImageOps.fit(rgb, (224, 224), method=Image.Resampling.BICUBIC)]
    if max(rgb.size) / min(rgb.size) > 1.13:
        frames.append(
            ImageOps.pad(
                rgb, (224, 224), method=Image.Resampling.BICUBIC, color=(122, 116, 104)
            )
        )
    array = np.asarray([np.asarray(f) for f in frames], np.float32) / 255.0
    x = ((array - MEAN) / STD).transpose(0, 3, 1, 2).copy()
    v = net.run(["image_embeds"], {"pixel_values": x})[0]
    v /= np.linalg.norm(v, axis=1, keepdims=True).clip(min=1e-6)
    result = v.mean(axis=0)
    return result / max(1e-6, np.linalg.norm(result))


def scores(vector, prompts):
    return {name: float(np.max(items @ vector)) for name, items in prompts.items()}


def predict(values):
    if not values:
        return ""
    ordered = sorted(values, key=values.get, reverse=True)
    top = ordered[0]
    if top == "other" or values[top] < 0.19 or values[top] < values["other"] + 0.006:
        return ""
    if top.startswith("washer"):
        front, back = values["washer_front"], values["washer_top"]
        if max(front, back) > values[top] - 0.022 and abs(front - back) > 0.009:
            return "washer_top" if back > front else "washer_front"
        return "washer"
    return top


HEAD = SCENE_FOLDER / "appliance.npz"


@lru_cache(maxsize=1)
def head():
    if not HEAD.is_file():
        return None
    with np.load(HEAD, allow_pickle=False) as data:
        return {name: data[name] for name in ("classes", "mean", "coef")}


def classify(vector, prompts, learned):
    values = scores(vector, prompts)
    first = predict(values)
    if learned is None:
        return first or "other"
    logits = (vector - learned["mean"]) @ learned["coef"]
    gains = {str(s): float(w) for s, w in zip(learned["classes"], logits, strict=True)}
    front, top = gains["washer_front"], gains["washer_top"]
    machine = max(front, top)
    laundry = max(values["washer"], values["washer_top"], values["washer_front"])
    outside = values["other"]
    best = max(values.values())
    lead = max(gains, key=gains.get)
    # Một số bảng điều khiển tường giống điều khiển cầm tay. Không gán hãng
    # hoặc loại máy chỉ từ nút, chữ in hay màu màn hình.
    margin = gains[lead] - sorted(gains.values())[-2]
    if lead == "other" and gains[lead] > 0.42 and margin > 0.20:
        return "other"
    if (
        lead.endswith("_panel")
        and gains[lead] > 0.22
        and max(values["panel"], values["remote"], values["ac"]) > best - 0.024
    ):
        if (
            lead == "ac_panel"
            and first == "remote"
            and gains["remote"] > 0.16
            and values["remote"] > values["panel"] + 0.012
        ):
            return "remote"
        return "panel"
    if (
        lead.startswith("washer")
        and machine > 0.35
        and margin > 0.21
        and laundry > best - 0.035
    ):
        return lead if abs(front - top) > 0.12 else "washer"
    if lead == "remote" and gains["remote"] > 0.58 and values["remote"] > best - 0.020:
        return "remote"
    if lead == "tag" and values["tag"] > best - 0.008:
        return "tag"
    if first == "tag" and values["tag"] > values["panel"] + 0.004:
        return "tag"
    if first == "panel" and (values["panel"] > laundry + 0.007 or machine < 0.235):
        return "panel"
    if (
        first == "remote"
        and values["panel"] > values["remote"] - 0.008
        and gains["remote"] < 0.36
    ):
        return "panel"
    if first == "ac" and gains["other"] < 0.22 and gains["ac"] > 0.09:
        return "ac"
    if lead == "other" and (not first or gains["other"] > 0.27):
        return "other"
    if (
        lead.startswith("washer")
        and outside >= laundry
        and gains["other"] > 0.16
        and gains["other"] >= machine - 0.16
    ):
        return "other"
    if (first.startswith("washer") and lead != "other") or (
        lead.startswith("washer")
        and machine > 0.18
        and laundry > best - 0.018
        and laundry > outside - 0.010
    ):
        if abs(front - top) < 0.078 or machine < 0.16:
            return "washer"
        return "washer_front" if front > top else "washer_top"
    if lead in {"remote", "ac"} and (
        first == lead or (gains[lead] > 0.28 and values[lead] > best - 0.009)
    ):
        return lead
    if first == "remote" and values["remote"] > outside + 0.01:
        return "remote"
    return "other"


def identify(image):
    if min(image.size) < 32 or not WEIGHTS.is_file():
        return ""
    with LOCK:
        state = setup()
        if state is None:
            return ""
        net, prompts = state
        return classify(encode(net, image), prompts, head())
