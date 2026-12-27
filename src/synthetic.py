"""Vẽ bảng điện tử và tem giả lập. Không ghi thông tin nhãn vào pixel phụ hay EXIF."""

import os
import random
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

from .base import BOOKS, DATA, write_csv


def font(name, size):
    paths = [
        Path(os.getenv("WINDIR", "C:/Windows")) / "Fonts" / (name + ".ttf"),
        Path("/usr/share/fonts/truetype/dejavu")
        / ("DejaVuSansMono-Bold.ttf" if name == "consolab" else "DejaVuSans-Bold.ttf"),
    ]
    return ImageFont.truetype(str(next(p for p in paths if p.exists())), size)


def panel(brand, model, code, i):
    rng = random.Random(171 + i)
    w, h = 840, 470
    bg = rng.choice(["#d5d7d8", "#f3f3ee", "#33373e", "#c9c5bb"])
    im = Image.new("RGB", (w, h), bg)
    d = ImageDraw.Draw(im)
    ink = "#eaeff3" if bg == "#33373e" else "#19252f"
    d.rounded_rectangle((22, 19, 818, 451), radius=23, outline="#90969d", width=3)
    d.text(
        (52, 45), brand.upper() if i % 2 else brand, font=font("arialbd", 45), fill=ink
    )
    d.rounded_rectangle((48, 122, 788, 337), radius=21, fill="#454c52")
    d.rounded_rectangle((55, 129, 781, 330), radius=16, fill="#0a1317")
    d.ellipse((93, 159, 106, 172), fill="#64f9c7")
    color = rng.choice(["#ff622d", "#5afae8", "#fd392f", "#ccfbff", "#9bff64"])
    light = Image.new("RGBA", im.size)
    face = font(
        ["consolab", "arialbd", "bahnschrift", "segoeuib"][i % 4], rng.randint(135, 171)
    )
    ImageDraw.Draw(light).text(
        (420 + rng.randint(-36, 36), 217), code, anchor="mm", font=face, fill=color
    )
    im = Image.alpha_composite(
        im.convert("RGBA"), light.filter(ImageFilter.GaussianBlur(8))
    )
    im = Image.alpha_composite(im, light).convert("RGB")
    d = ImageDraw.Draw(im)
    d.rounded_rectangle(
        (48, 360, 532, 430), radius=7, fill="#f9f9f5", outline="#858c93", width=2
    )
    d.text((66, 379), "MODEL  " + model, font=font("consolab", 32), fill="#202429")
    for j in range(3):
        x = 608 + 65 * j
        d.ellipse((x, 373, x + 42, 415), outline=ink, width=3)
    effect = ["thẳng", "xoay", "mờ", "chói", "phối hợp"][i % 5]
    angle = rng.choice([-7, -4, 4, 8]) if i % 5 in (1, 4) else 0
    blur = rng.choice([1.5, 2.1, 2.7]) if i % 5 in (2, 4) else 0
    if i % 5 in (3, 4):
        y, x = np.mgrid[0:h, 0:w]
        alpha = (
            np.exp(-(((x + 0.63 * y - rng.randrange(400, 720)) / 62) ** 2))
            * rng.uniform(0.35, 0.69)
        )[..., None]
        im = Image.fromarray(
            (np.asarray(im) * (1 - alpha) + 255 * alpha).astype(np.uint8)
        )
    if angle:
        im = im.rotate(
            angle, resample=Image.Resampling.BICUBIC, expand=True, fillcolor="#858580"
        )
    if blur:
        im = im.filter(ImageFilter.GaussianBlur(blur))
    return im, effect, angle, blur


def main():
    examples = {
        "samsung": "4C 5C 9C2 1C 4C2 UB DC1 OC",
        "lg": "IE UE LE CL OE FE PE E3",
        "panasonic": "H11 H19 F97 H58 F93 H00 H14 H97",
        "daikin": "U4 A6 E6 F3 U0 C9 L5 P4",
        "electrolux": "E20 E40 E10 EF0 EH0 E91 E20 E40",
    }
    pairs = [(k, c) for k, cs in examples.items() for c in cs.split()]
    random.Random(715).shuffle(pairs)
    rows = []
    (DATA / "images").mkdir(exist_ok=True)
    for i, (b, code) in enumerate(pairs):
        m = BOOKS[b]
        model = m["models"].split()[i % len(m["models"].split())]
        im, effect, angle, blur = panel(m["brand"], model, code, i)
        file = f"images/panel_{i + 1:02}.jpg"
        im.save(DATA / file, quality=92)
        rows.append(
            {
                "file": file,
                "synthetic": 1,
                "brand": m["brand"],
                "model": model,
                "code": code,
                "effect": effect,
                "angle": angle,
                "blur": blur,
            }
        )
    write_csv(DATA / "images.csv", rows)


if __name__ == "__main__":
    main()
