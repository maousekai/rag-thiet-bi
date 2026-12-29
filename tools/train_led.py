"""Huấn luyện bộ định vị và đọc bảy đoạn từ ảnh đã gắn nhãn hoặc tự sinh."""

import argparse
import copy
import json
import time
from pathlib import Path

import numpy as np
import torch
from torch import nn
from torch.nn import functional as fn

from .led_samples import ALPHABET, SIZE

STRIDE = 4
MEAN = 128.0
UNIT = 24.0


def layer(cin, cout, stride=1, k=3):
    return nn.Sequential(
        nn.Conv2d(cin, cout, k, stride, padding=k // 2, bias=False),
        nn.BatchNorm2d(cout),
        nn.ReLU(inplace=True),
    )


def detector():
    # Đầu ra tại mỗi vị trí gồm xác suất có ký tự, độ lệch tâm, chiều cao, rộng và phân bố lớp.
    return nn.Sequential(
        layer(1, 16, 2, 5),
        layer(16, 16),
        layer(16, 32, 2),
        layer(32, 32),
        layer(32, 48),
        layer(48, 64),
        layer(64, 64),
        layer(64, 64),
        layer(64, 64, 1, 1),
        nn.Conv2d(64, 5 + len(ALPHABET), 1),
    )


def dataset(folder, device):
    x = np.load(folder / "images.npy", allow_pickle=False)
    y = np.load(folder / "boxes.npy", allow_pickle=False)
    if len(x) != len(y) or x.shape[1:] != SIZE[::-1]:
        raise ValueError("Ảnh và nhãn không tương ứng.")
    return torch.from_numpy(x[:, None]).to(device), torch.from_numpy(y).to(device)


def targets(y):
    # Học cả các điểm gần biên ô để không bỏ sót ký tự mảnh nằm đúng giữa hai ô lưới.
    n = y.shape[0]
    width, height = SIZE[0] // STRIDE, SIZE[1] // STRIDE
    flat = y.view(-1, 5)
    xy = flat[:, 1:3] / STRIDE - 0.5
    idx = torch.arange(n, device=y.device).repeat_interleave(y.shape[1])
    around = xy.floor()[:, None, :] + xy.new_tensor([[0, 0], [0, 1], [1, 0], [1, 1]])
    dist = xy[:, None] - around
    valid = (
        (flat[:, None, 3] > 0)
        & (around[:, :, 0] >= 0)
        & (around[:, :, 0] < width)
        & (around[:, :, 1] >= 0)
        & (around[:, :, 1] < height)
    )
    target = xy.new_zeros((n * width * height, 6))
    peak = torch.exp(-2.2 * dist.square().sum(-1))
    # Cột 0 luôn để trống trên các ảnh có đủ viền. Vị trí giả bị xóa khi tạo nhãn.
    pos = (
        idx[:, None] * width * height
        + around[:, :, 1].long() * width
        + around[:, :, 0].long()
    ) * valid
    vals = torch.cat(
        (
            peak[..., None],
            dist,
            flat[:, None, 3:5].expand(-1, 4, -1) / UNIT,
            flat[:, None, 0:1].expand(-1, 4, -1),
        ),
        dim=2,
    )
    target[pos.reshape(-1)] = vals.reshape(-1, 6)
    target[0] = 0
    return target.view(n, height, width, 6)


def costs(pred, y):
    pred = pred.permute(0, 2, 3, 1).float()
    heat = y[:, :, :, 0]
    raw = pred[:, :, :, 0]
    pos = (heat > 0.16).float()
    importance = pos * heat.sqrt()
    total = importance.sum().clamp(min=1)
    prob = raw.sigmoid()
    loss_loc = (
        fn.softplus(-raw) * (1 - prob).pow(2) * importance * 2
        + fn.softplus(raw) * prob.pow(2) * (1 - pos) * (1 - heat).pow(4)
    ).sum() / total
    loss_pos = (
        fn.smooth_l1_loss(
            pred[:, :, :, 1:5], y[:, :, :, 1:5], reduction="none", beta=0.16
        ).sum(-1)
        * importance
    ).sum() / total
    cls = pred[:, :, :, 5:].log_softmax(-1)
    loss_cls = (
        -(cls.gather(-1, y[:, :, :, 5:6].long()).squeeze(-1) * importance).sum() / total
    )
    correct = ((cls.argmax(-1) == y[:, :, :, 5]) * importance).sum() / total
    return loss_loc + loss_pos * 1.7 + loss_cls, torch.stack(
        (loss_loc.detach(), loss_pos.detach(), loss_cls.detach(), correct.detach())
    )


def export(net, file):
    net = copy.deepcopy(net).cpu().eval()
    torch.onnx.export(
        net,
        torch.zeros(1, 1, 64, 128),
        str(file),
        input_names=["image"],
        output_names=["logits"],
        dynamic_axes={
            "image": {0: "n", 2: "h", 3: "w"},
            "logits": {0: "n", 2: "rows", 3: "cols"},
        },
        opset_version=17,
        dynamo=False,
    )


def train(folder, out, epochs, batch, device, seed, lr, init, extra, threads):
    out.mkdir(exist_ok=True, parents=True)
    torch.set_num_threads(threads)
    torch.manual_seed(seed)
    start = time.time()
    cuda = device == "cuda"
    if cuda:
        torch.backends.cudnn.allow_tf32 = True
        torch.backends.cuda.matmul.allow_tf32 = True
    net = detector().to(device, memory_format=torch.channels_last)
    if init:
        net.load_state_dict(torch.load(init, weights_only=True, map_location=device))
    x, y = dataset(folder, device)
    if extra:
        extra_x, extra_y = dataset(extra, device)
        x, y = torch.cat((x, extra_x)), torch.cat((y, extra_y))
        del extra_x, extra_y
    size = len(x)
    hold = min(1000, max(batch, round(size * 0.035)))
    train_size = size - hold
    opt = torch.optim.AdamW(net.parameters(), lr=lr, weight_decay=0.003)
    schedule = torch.optim.lr_scheduler.OneCycleLR(
        opt,
        lr,
        epochs=epochs,
        steps_per_epoch=(train_size + batch - 1) // batch,
        pct_start=0.13,
        div_factor=6.0,
        final_div_factor=15.0,
    )
    scaler = torch.amp.GradScaler("cuda", enabled=cuda)
    meta = {
        "source": folder.name,
        "extra": extra.name if extra else None,
        "device": device,
        "torch": torch.__version__,
        "train": train_size,
        "hold": hold,
        "batch": batch,
        "epochs": epochs,
        "lr": lr,
        "seed": seed,
        "parameters": sum(p.numel() for p in net.parameters()),
        "log": [],
    }
    print(meta, flush=True)
    for epoch in range(epochs):
        train_metrics = torch.zeros(4, device=device)
        net.train()
        steps = 0
        for ids in torch.randperm(train_size, device=device).split(batch):
            samples = (x[ids].float() - MEAN) / MEAN
            labels = targets(y[ids])
            # Ảnh thiếu sáng, nền đổi cực và phản sáng nhẹ.
            gain = torch.rand((len(ids), 1, 1, 1), device=device) * 0.65 + 0.70
            shift = torch.rand((len(ids), 1, 1, 1), device=device) * 0.33 - 0.165
            samples = (
                (samples * gain + shift)
                .clamp(-1, 1)
                .contiguous(memory_format=torch.channels_last)
            )
            opt.zero_grad(set_to_none=True)
            with torch.autocast(device_type=device, enabled=cuda):
                pred = net(samples)
                loss, measure = costs(pred, labels)
            scaler.scale(loss).backward()
            scaler.step(opt)
            scaler.update()
            schedule.step()
            train_metrics += measure
            steps += 1
        net.eval()
        with torch.inference_mode():
            valid = torch.zeros(4, device=device)
            for i in range(train_size, size, batch):
                samples = (x[i : i + batch].float() - MEAN) / MEAN
                valid += costs(net(samples), targets(y[i : i + batch]))[1] * len(
                    samples
                )
        report = {
            "epoch": epoch + 1,
            "elapsed": round(time.time() - start, 1),
            "learn": [round(v, 5) for v in (train_metrics / steps).tolist()],
            "valid": [round(v, 5) for v in (valid / hold).tolist()],
        }
        print(report, flush=True)
        meta["log"].append(report)
        (out / "metrics.json").write_text(
            json.dumps(meta, indent=2, allow_nan=False), "utf8"
        )
        torch.save(net.state_dict(), out / "run.pt")
        (out / "run.pt").replace(out / "checkpoint.pt")
        if epoch == 0 or (epoch + 1) % 3 == 0 or epoch + 1 == epochs:
            export(net, out / "export.onnx")
            (out / "export.onnx").replace(out / "led.onnx")


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("folder", type=Path)
    p.add_argument("out", type=Path)
    p.add_argument("--epochs", type=int, default=18)
    p.add_argument("--batch", type=int, default=96)
    p.add_argument(
        "--device",
        default="cuda" if torch.cuda.is_available() else "cpu",
        choices=("cuda", "cpu"),
    )
    p.add_argument("--seed", type=int, default=312071)
    p.add_argument("--lr", type=float, default=0.0035)
    p.add_argument("--init", type=Path)
    p.add_argument("--extra", type=Path)
    p.add_argument("--threads", type=int, default=4)
    train(**vars(p.parse_args()))
