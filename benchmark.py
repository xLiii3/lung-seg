import csv
import time

import torch

from config import ARTIFACT_DIR, IMG_SIZE
from utils import load_unet


def measure(model, device, batch_size, img_size, repeats):
    x = torch.randn(batch_size, 1, img_size, img_size, device=device)

    # 先热身 5 次，把 CUDA 初始化和缓存算力排掉再计时。
    with torch.no_grad():
        for _ in range(5):
            logits = model(x)
            torch.sigmoid(logits).cpu()

        if device.type == "cuda":
            torch.cuda.synchronize()

        start = time.perf_counter()
        for _ in range(repeats):
            logits = model(x)
            torch.sigmoid(logits).cpu()
        if device.type == "cuda":
            torch.cuda.synchronize()

        elapsed = time.perf_counter() - start

    return elapsed * 1000 / (repeats * batch_size)


def main():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    model, checkpoint = load_unet(ARTIFACT_DIR / "unet_best.pth", device)
    img_size = int(
        checkpoint.get("img_size", IMG_SIZE)
        if isinstance(checkpoint, dict)
        else IMG_SIZE
    )

    rows = []
    for batch_size, repeats in ((1, 50), (8, 20)):
        ms = measure(model, device, batch_size, img_size, repeats)
        rows.append(
            {
                "batch_size": batch_size,
                "repeats": repeats,
                "ms_per_image": f"{ms:.3f}",
            }
        )
        print(f"batch={batch_size}: {ms:.3f} ms/image")

    out_path = ARTIFACT_DIR / "inference_time.csv"
    with open(out_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f, fieldnames=["batch_size", "repeats", "ms_per_image"]
        )
        writer.writeheader()
        writer.writerows(rows)

    print("saved:", out_path)


if __name__ == "__main__":
    main()
