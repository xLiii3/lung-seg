import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd

from config import ARTIFACT_DIR


def main():
    log = pd.read_csv(ARTIFACT_DIR / "train_log.csv")

    fig, axes = plt.subplots(1, 2, figsize=(10, 4))

    axes[0].plot(log["epoch"], log["train_loss"], marker="o")
    axes[0].set_title("Train loss")
    axes[0].set_xlabel("epoch")
    axes[0].grid(alpha=0.3)

    axes[1].plot(
        log["epoch"], log["val_dice"], marker="o", color="tab:green"
    )
    best = log.loc[log["val_dice"].idxmax()]
    axes[1].axvline(
        best["epoch"], color="gray", linestyle="--", linewidth=1
    )
    axes[1].set_title(
        f"Val Dice (best={best['val_dice']:.4f} @ epoch {int(best['epoch'])})"
    )
    axes[1].set_xlabel("epoch")
    axes[1].grid(alpha=0.3)

    plt.tight_layout()
    out_path = ARTIFACT_DIR / "train_curve.png"
    fig.savefig(out_path, dpi=150)
    plt.close(fig)
    print("saved:", out_path)


if __name__ == "__main__":
    main()
