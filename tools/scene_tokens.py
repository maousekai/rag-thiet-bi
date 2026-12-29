"""Tạo nguyên mẫu bằng mô tả loại thiết bị. Dùng khi thay đổi nhóm hoặc bản CLIP."""

import argparse
import hashlib
from pathlib import Path

import numpy as np
import onnxruntime as ort
from tokenizers import Tokenizer

TEXT_SHA = "73baab855d406190da9faa498cfedf65f15cf309f4cc7385b7b032e6d08e5c3a"
TOKEN_SHA = "f7f3b7af117d467b58374797691a6438d3e6b9e9cef800dfd5dced7f697a90cd"
# CLIP bản này được luyện với chú thích tiếng Anh.
TOPICS = {
    "washer_front": (
        "a front-loading washing machine with a circular door on the front",
        "a front load washing machine",
        "a washer with a round glass door",
        "a front loader laundry appliance",
    ),
    "washer_top": (
        "a top-loading washing machine with a lid",
        "a top load washing machine",
        "a top-loading laundry washer",
        "a top loader washing machine with an open lid",
    ),
    "washer": (
        "a washing machine",
        "a clothes washer standing in a laundry room",
        "a laundry machine at home",
        "a washing machine with laundry inside",
    ),
    "ac": (
        "a split air conditioner mounted on a wall",
        "a white indoor air conditioning unit",
        "a wall mounted ductless mini split air conditioner",
        "a wall air conditioner with vents blowing air",
    ),
    "remote": (
        "a handheld air conditioner remote control with LCD",
        "an AC remote controller",
        "a hand holding a remote for air conditioning",
        "an air conditioner remote control with buttons",
    ),
    "panel": (
        "a close up of a washing machine control panel",
        "an appliance digital display showing an error",
        "a digital LED seven segment error code",
        "the buttons and timer screen of a washing machine",
    ),
    "tag": (
        "a model and serial number sticker with a bar code",
        "a product information label on an appliance",
        "the rating plate of a home appliance with text",
        "a close up of a barcode and serial number",
    ),
    "other": (
        "a refrigerator or freezer with doors",
        "a TV on a wall",
        "a flat screen television or computer monitor",
        "a computer keyboard",
        "a kitchen microwave oven",
        "a dishwasher with dishes",
        "a home appliance such as a refrigerator",
        "a fridge in a kitchen",
        "a TV remote control",
        "a stove with knobs",
        "a mobile phone",
        "a wall fan",
        "a close up of a person",
        "a human face",
        "a pet dog or cat",
        "something outdoors",
        "a paper document",
        "a laptop",
        "a table with furniture",
        "a plate of food",
        "a screenshot of a website",
        "an empty room indoors",
        "a car dashboard",
        "a clothes dryer",
        "a person in a room",
        "a meter or clock",
        "a blurred picture",
        "a white wall",
        "a blank black image",
        "a generic object",
    ),
}


def build(root, out):
    tok = root / "tokenizer.json"
    weights = root / "text_model_quantized.onnx"
    if any(
        hashlib.sha256(f.read_bytes()).hexdigest() != sha
        for f, sha in ((tok, TOKEN_SHA), (weights, TEXT_SHA))
    ):
        raise ValueError("Bộ mã hóa văn bản không đúng phiên bản.")
    encoder = Tokenizer.from_file(str(tok))
    opts = ort.SessionOptions()
    opts.intra_op_num_threads = 2
    opts.inter_op_num_threads = 1
    session = ort.InferenceSession(
        str(weights), sess_options=opts, providers=["CPUExecutionProvider"]
    )
    result = {}
    for category, phrases in TOPICS.items():
        groups = []
        for desc in phrases:
            batch = [desc, "a photo of " + desc, "a phone photo of " + desc + "."]
            ids = [encoder.encode(prompt).ids for prompt in batch]
            length = max(map(len, ids))
            token_ids = np.array(
                [v + [0] * (length - len(v)) for v in ids], dtype=np.int64
            )
            vectors = session.run(None, {"input_ids": token_ids})[0]
            vectors /= np.linalg.norm(vectors, axis=1, keepdims=True)
            groups.append(np.mean(vectors, axis=0))
        values = np.asarray(groups)
        result[category] = (
            values / np.linalg.norm(values, axis=1, keepdims=True)
        ).astype("float32")
    np.savez_compressed(out, **result)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    parser.add_argument("out", type=Path)
    build(**vars(parser.parse_args()))
