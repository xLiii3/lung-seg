import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from PIL import Image

from config import ARTIFACT_DIR, ROOT, SEED, SPLITS_PATH


def save_preview(df, n=4):
    sample = df.sample(n=min(n, len(df)), random_state=SEED)
    fig, axes = plt.subplots(len(sample), 2, figsize=(8, 4 * len(sample)))
    axes = axes.reshape(-1, 2)

    for row_idx, (_, row) in enumerate(sample.iterrows()):
        with Image.open(ROOT / row["image"]) as im:
            image = np.asarray(im.convert("L"))
        with Image.open(ROOT / row["mask"]) as mk:
            mask = np.asarray(mk.convert("L"))

        axes[row_idx, 0].imshow(image, cmap="gray")
        axes[row_idx, 0].set_title(f"image: {row['name']}", fontsize=8)
        axes[row_idx, 0].axis("off")

        axes[row_idx, 1].imshow(mask, cmap="gray")
        axes[row_idx, 1].set_title(f"mask: {row['name']}", fontsize=8)
        axes[row_idx, 1].axis("off")

    plt.tight_layout()
    out_path = ARTIFACT_DIR / "data_preview.png"
    plt.savefig(out_path, dpi=120, bbox_inches="tight")
    plt.close(fig)
    print("saved:", out_path)


def main():
    df = pd.read_csv(SPLITS_PATH)
    bad = []
    ratios = []

    for _, row in df.iterrows():
        image_path = ROOT / row["image"]
        mask_path = ROOT / row["mask"]

        if not image_path.exists() or not mask_path.exists():
            bad.append(f"{row['name']}: 文件不存在")
            continue

        with Image.open(image_path) as im, Image.open(mask_path) as mk:
            if im.size != mk.size:
                bad.append(
                    f"{row['name']}: 尺寸不一致 {im.size} vs {mk.size}"
                )
                continue

            mask = np.asarray(mk.convert("L"))
            # mask 有 0/1 和 0/255 两种存法；这里只查是不是二值，不强行改。
            unique = np.unique(mask)
            is_binary = np.all(np.isin(unique, [0, 255])) or np.all(
                np.isin(unique, [0, 1])
            )
            if not is_binary:
                bad.append(
                    f"{row['name']}: mask 不是 0/1 或 0/255，取值示例 {unique[:10]}"
                )

            ratio = float((mask > 0).mean())
            ratios.append(ratio)
            if ratio == 0.0:
                bad.append(f"{row['name']}: mask 全黑")
            elif ratio == 1.0:
                bad.append(f"{row['name']}: mask 全白")

    print("总样本数:", len(df))
    if ratios:
        print(
            "mask 前景占比 min/mean/max:",
            f"{min(ratios):.3f}",
            f"{np.mean(ratios):.3f}",
            f"{max(ratios):.3f}",
        )

    for source, sub in df.groupby("source"):
        print(f"{source}: {len(sub)} 张")

    print("问题数:", len(bad))
    for item in bad[:20]:
        print("  ", item)

    if bad:
        raise SystemExit("数据检查未通过，请先处理上面的问题")

    save_preview(df)
    print("数据检查通过")


if __name__ == "__main__":
    main()
