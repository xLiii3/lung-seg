import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import torch
from matplotlib.patches import Patch
from scipy import ndimage
from skimage.filters import threshold_otsu
from torch.utils.data import DataLoader

from config import (
    ARTIFACT_DIR,
    BATCH_SIZE,
    SPLITS_PATH,
    THRESHOLD,
)
from dataset import LungDataset
from utils import load_unet, metrics_from_masks


def otsu_mask(image):
    """全局 Otsu 取最暗的一类，留作参照；不针对测试集调参数。"""
    threshold = threshold_otsu(image)
    dark = image < threshold

    labels, num = ndimage.label(dark)
    out = np.zeros(dark.shape, dtype=np.uint8)

    if num == 0:
        return out

    # 碰到边界的连通域多半是背景黑边，先去掉。
    border = np.unique(
        np.concatenate(
            [
                labels[0, :],
                labels[-1, :],
                labels[:, 0],
                labels[:, -1],
            ]
        )
    )
    border_ids = {int(x) for x in border if x != 0}
    total = image.size

    for i in range(1, num + 1):
        if i in border_ids:
            continue
        comp = labels == i
        area = int(comp.sum())
        # 只留 1%–45% 的连通域，太小是碎片，太大是背景。
        if 0.01 * total <= area <= 0.45 * total:
            out[comp] = 1

    return out


def predict_one(model, image, device, threshold):
    with torch.no_grad():
        logits = model(image.unsqueeze(0).to(device))
        probs = torch.sigmoid(logits)[0, 0].cpu().numpy()
    return (probs > threshold).astype(np.uint8)


def overlay(image, pred, gt):
    img = image[0].numpy() * 0.5 + 0.5
    rgb = np.stack([img, img, img], axis=-1)

    rgb[..., 0] = np.where(
        pred > 0, np.minimum(1.0, rgb[..., 0] + 0.45), rgb[..., 0]
    )
    rgb[..., 1] = np.where(
        gt > 0, np.minimum(1.0, rgb[..., 1] + 0.45), rgb[..., 1]
    )
    return np.clip(rgb, 0, 1)


def add_legend(fig):
    handles = [
        Patch(facecolor="#ff5a48", label="predicted only"),
        Patch(facecolor="#5dbb63", label="ground truth only"),
        Patch(facecolor="#e6d14a", label="overlap"),
    ]
    fig.legend(
        handles=handles,
        loc="lower center",
        ncol=3,
        frameon=False,
        fontsize=8,
    )


def save_worst_cases(df, test_df, ds, model, device, threshold):
    n = min(10, len(df))
    worst = df.nsmallest(n, "dice")
    fig, axes = plt.subplots(2, 5, figsize=(15, 6))
    axes = axes.ravel()

    for ax in axes:
        ax.axis("off")

    for ax, (_, row) in zip(axes, worst.iterrows()):
        matches = test_df.index[test_df["name"] == row["name"]]
        if len(matches) == 0:
            continue
        idx = int(matches[0])
        image, mask = ds[idx]
        pred = predict_one(model, image, device, threshold)
        gt = mask[0].numpy().astype(np.uint8)

        ax.imshow(overlay(image, pred, gt))
        ax.set_title(
            f"{row['name']}\nDice={row['dice']:.3f}", fontsize=8
        )
        ax.axis("off")

    add_legend(fig)
    plt.tight_layout(rect=(0, 0.07, 1, 1))
    out_path = ARTIFACT_DIR / "worst_cases.png"
    plt.savefig(out_path, dpi=150)
    plt.close(fig)
    print("worst cases saved:", out_path)


def save_qualitative(df, test_df, ds, model, device, threshold):
    ordered = df.sort_values("dice").reset_index(drop=True)
    picks = [0, len(ordered) // 2, len(ordered) - 1]

    fig, axes = plt.subplots(3, 3, figsize=(10, 10))
    for row_idx, pos in enumerate(picks):
        row = ordered.iloc[pos]
        matches = test_df.index[test_df["name"] == row["name"]]
        idx = int(matches[0])
        image, mask = ds[idx]
        pred = predict_one(model, image, device, threshold)

        img = image[0].numpy() * 0.5 + 0.5
        gt = mask[0].numpy().astype(np.uint8)

        axes[row_idx, 0].imshow(img, cmap="gray")
        axes[row_idx, 0].set_title(
            f"{row['name']} ({row['source']})", fontsize=8
        )
        axes[row_idx, 1].imshow(gt, cmap="gray")
        axes[row_idx, 1].set_title("ground truth", fontsize=8)
        axes[row_idx, 2].imshow(overlay(image, pred, gt))
        axes[row_idx, 2].set_title(
            f"U-Net overlay, Dice={row['dice']:.3f}", fontsize=8
        )

        for ax in axes[row_idx]:
            ax.axis("off")

    add_legend(fig)
    plt.tight_layout(rect=(0, 0.05, 1, 1))
    out_path = ARTIFACT_DIR / "test_samples.png"
    plt.savefig(out_path, dpi=150)
    plt.close(fig)
    print("samples saved:", out_path)


def main():
    df_all = pd.read_csv(SPLITS_PATH)
    test_df = df_all[df_all["split"] == "test"].reset_index(drop=True)
    if test_df.empty:
        raise SystemExit("test 为空，请先检查 data/splits.csv")

    ds = LungDataset(test_df, augment=False)
    loader = DataLoader(
        ds,
        batch_size=BATCH_SIZE,
        shuffle=False,
        num_workers=0,
    )

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_path = ARTIFACT_DIR / "unet_best.pth"
    if not ckpt_path.exists():
        raise SystemExit(f"找不到 {ckpt_path}，请先运行 train.py")

    model, checkpoint = load_unet(ckpt_path, device)
    threshold = float(
        checkpoint.get("threshold", THRESHOLD)
        if isinstance(checkpoint, dict)
        else THRESHOLD
    )

    rows = []
    offset = 0

    with torch.no_grad():
        for images, masks in loader:
            images = images.to(device)
            logits = model(images)
            preds = (
                (torch.sigmoid(logits) > threshold)
                .float()
                .cpu()
                .numpy()
            )
            masks_np = masks.cpu().numpy()

            for j in range(images.size(0)):
                row = test_df.iloc[offset + j]
                pred = preds[j, 0].astype(np.uint8)
                target = masks_np[j, 0].astype(np.uint8)

                metric = metrics_from_masks(pred, target)

                image01 = images[j, 0].cpu().numpy() * 0.5 + 0.5
                otsu = otsu_mask(image01)
                otsu_metric = metrics_from_masks(otsu, target)

                rows.append(
                    {
                        "name": row["name"],
                        "source": row["source"],
                        "dice": metric["dice"],
                        "iou": metric["iou"],
                        "precision": metric["precision"],
                        "recall": metric["recall"],
                        "otsu_dice": otsu_metric["dice"],
                        "otsu_iou": otsu_metric["iou"],
                        "otsu_precision": otsu_metric["precision"],
                        "otsu_recall": otsu_metric["recall"],
                        "pred_fg_ratio": float(pred.mean()),
                        "gt_fg_ratio": float(target.mean()),
                    }
                )

            offset += images.size(0)

    df = pd.DataFrame(rows)
    df.to_csv(ARTIFACT_DIR / "test_metrics.csv", index=False)

    summary_rows = []
    for method, prefix in (("unet", ""), ("otsu", "otsu_")):
        for source in ["all"] + sorted(df["source"].unique()):
            sub = df if source == "all" else df[df["source"] == source]
            summary_rows.append(
                {
                    "method": method,
                    "source": source,
                    "n": len(sub),
                    "dice_mean": sub[prefix + "dice"].mean(),
                    "dice_std": sub[prefix + "dice"].std(),
                    "dice_min": sub[prefix + "dice"].min(),
                    "iou_mean": sub[prefix + "iou"].mean(),
                    "precision_mean": sub[prefix + "precision"].mean(),
                    "recall_mean": sub[prefix + "recall"].mean(),
                }
            )

    summary = pd.DataFrame(summary_rows)
    summary.to_csv(ARTIFACT_DIR / "summary.csv", index=False)

    print(
        summary.to_string(
            index=False, float_format=lambda x: f"{x:.4f}"
        )
    )
    print("test n:", len(df))
    print(
        "saved:",
        ARTIFACT_DIR / "test_metrics.csv",
        ARTIFACT_DIR / "summary.csv",
    )

    save_worst_cases(
        df, test_df, ds, model, device, threshold
    )
    save_qualitative(
        df, test_df, ds, model, device, threshold
    )


if __name__ == "__main__":
    main()
