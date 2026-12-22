import csv
import random
import time

import numpy as np
import pandas as pd
import torch
from torch.utils.data import DataLoader

from config import (
    ARTIFACT_DIR,
    BASE_CH,
    BATCH_SIZE,
    EPOCHS,
    IMG_SIZE,
    LR,
    SEED,
    SPLITS_PATH,
    THRESHOLD,
)
from dataset import LungDataset
from model import BCEDiceLoss, UNet


def seed_everything(seed):
    # 固定种子，划分和 batch 顺序都按同一套来；cudnn 的 benchmark 关掉。
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
    torch.backends.cudnn.deterministic = True
    torch.backends.cudnn.benchmark = False


def dice_from_logits(logits, targets, eps=1e-6):
    probs = torch.sigmoid(logits)
    preds = (probs > THRESHOLD).float()

    intersection = (preds * targets).sum(dim=(1, 2, 3))
    denominator = (
        preds.sum(dim=(1, 2, 3))
        + targets.sum(dim=(1, 2, 3))
        + eps
    )
    return ((2 * intersection + eps) / denominator).mean().item()


def validate(model, loader, device):
    model.eval()
    total_dice = 0.0
    total_count = 0

    with torch.no_grad():
        for images, masks in loader:
            images = images.to(device)
            masks = masks.to(device)
            logits = model(images)
            total_dice += dice_from_logits(logits, masks) * images.size(0)
            total_count += images.size(0)

    return total_dice / max(total_count, 1)


def main():
    seed_everything(SEED)

    df = pd.read_csv(SPLITS_PATH)
    train_df = df[df["split"] == "train"].reset_index(drop=True)
    val_df = df[df["split"] == "val"].reset_index(drop=True)

    if train_df.empty or val_df.empty:
        raise SystemExit("train 或 val 为空，请先检查 data/splits.csv")

    train_ds = LungDataset(train_df, augment=True)
    val_ds = LungDataset(val_df, augment=False)

    train_loader = DataLoader(
        train_ds,
        batch_size=BATCH_SIZE,
        shuffle=True,
        num_workers=0,
        pin_memory=torch.cuda.is_available(),
    )
    val_loader = DataLoader(
        val_ds,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
        pin_memory=torch.cuda.is_available(),
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print("device:", device)
    print("train:", len(train_ds), "val:", len(val_ds))

    model = UNet(base=BASE_CH).to(device)
    loss_fn = BCEDiceLoss()
    optimizer = torch.optim.Adam(model.parameters(), lr=LR)

    # 只按验证集 Dice 保存；测试集不参与选模型。
    best_val_dice = -1.0
    best_epoch = 0
    best_path = ARTIFACT_DIR / "unet_best.pth"
    log_path = ARTIFACT_DIR / "train_log.csv"

    with open(log_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["epoch", "train_loss", "val_dice", "epoch_time"])

        for epoch in range(1, EPOCHS + 1):
            start = time.perf_counter()
            model.train()
            running_loss = 0.0

            for images, masks in train_loader:
                images = images.to(device)
                masks = masks.to(device)

                optimizer.zero_grad()
                logits = model(images)
                loss = loss_fn(logits, masks)
                loss.backward()
                optimizer.step()

                running_loss += loss.item() * images.size(0)

            train_loss = running_loss / len(train_ds)
            val_dice = validate(model, val_loader, device)
            elapsed = time.perf_counter() - start

            writer.writerow(
                [
                    epoch,
                    f"{train_loss:.6f}",
                    f"{val_dice:.6f}",
                    f"{elapsed:.3f}",
                ]
            )
            f.flush()

            status = ""
            if val_dice > best_val_dice:
                best_val_dice = val_dice
                best_epoch = epoch
                torch.save(
                    {
                        "model": model.state_dict(),
                        "epoch": epoch,
                        "val_dice": val_dice,
                        "base_ch": BASE_CH,
                        "img_size": IMG_SIZE,
                        "threshold": THRESHOLD,
                    },
                    best_path,
                )
                status = " *best*"

            print(
                f"epoch {epoch:02d}/{EPOCHS} "
                f"train_loss={train_loss:.4f} "
                f"val_dice={val_dice:.4f} "
                f"time={elapsed:.1f}s{status}"
            )

    print(f"best val dice={best_val_dice:.4f} (epoch {best_epoch})")
    print("saved:", best_path)


if __name__ == "__main__":
    main()
