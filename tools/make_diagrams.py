from pathlib import Path

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch

plt.rcParams["font.sans-serif"] = ["SimHei"]
plt.rcParams["axes.unicode_minus"] = False

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "artifacts"
OUT.mkdir(exist_ok=True)


def box(ax, x, y, w, h, title, detail="", color="#e8f1fb"):
    patch = FancyBboxPatch(
        (x - w / 2, y - h / 2),
        w,
        h,
        boxstyle="round,pad=0.02,rounding_size=0.12",
        linewidth=1.2,
        edgecolor="#3c5a78",
        facecolor=color,
    )
    ax.add_patch(patch)
    ax.text(
        x,
        y + (0.13 if detail else 0),
        title,
        ha="center",
        va="center",
        fontsize=12,
        color="#1f2d3d",
    )
    if detail:
        ax.text(
            x,
            y - 0.18,
            detail,
            ha="center",
            va="center",
            fontsize=9,
            color="#354b60",
            wrap=True,
        )


def arrow(ax, start, end, dashed=False, rad=0.0):
    patch = FancyArrowPatch(
        start,
        end,
        arrowstyle="-|>",
        mutation_scale=14,
        linewidth=1.4,
        color="#4a657f",
        linestyle="--" if dashed else "-",
        connectionstyle=f"arc3,rad={rad}",
    )
    ax.add_patch(patch)


def workflow():
    fig, ax = plt.subplots(figsize=(9.2, 10.2))
    ax.set_xlim(0, 10)
    ax.set_ylim(0, 11.2)
    ax.axis("off")

    steps = [
        (
            "01  原始数据",
            "800 张 PNG + 704 张 mask\n96 张 Shenzhen 图片没有对应 mask",
            "#f6efe4",
        ),
        (
            "02  划分数据",
            "prepare_data.py：按 source 分层、按 patient_id 分组\nseed=42，train/val/test = 492/104/108",
            "#e9f2f9",
        ),
        (
            "03  检查数据",
            "check_data.py：尺寸、mask 二值性、全黑/全白\n前景占比 0.084～0.433，均值 0.253",
            "#eaf4ec",
        ),
        (
            "04  读取与增强",
            "dataset.py：256x256、图像 [-1,1]、mask 0/1\n缓存缩放后的图像；翻转、±5 度旋转、亮度扰动",
            "#f3ecf7",
        ),
        (
            "05  模型与训练",
            "UNet(base=32)，7,762,465 参数\n0.5 BCE + 0.5 Dice，30 epoch，保存验证集最优",
            "#fff2e8",
        ),
        (
            "06  评估与演示",
            "evaluate.py：108 张测试图，U-Net 对比 Otsu\napp.py：上传胸片，输出掩码、前景占比和推理耗时",
            "#e9f6f6",
        ),
    ]

    y = 10.3
    for i, (title, detail, color) in enumerate(steps):
        box(ax, 5, y, 8.2, 1.25, title, detail, color)
        if i < len(steps) - 1:
            arrow(ax, (5, y - 0.66), (5, y - 1.33))
        y -= 1.72

    ax.text(
        5,
        0.25,
        "所有步骤都从项目根目录执行：python <脚本名>.py",
        ha="center",
        fontsize=9,
        color="#666666",
    )

    plt.tight_layout()
    out_path = OUT / "workflow.png"
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("saved:", out_path)


def architecture():
    fig, ax = plt.subplots(figsize=(11.5, 8.2))
    ax.set_xlim(0, 11)
    ax.set_ylim(0, 9.6)
    ax.axis("off")

    enc_x = 2.1
    dec_x = 8.4
    boxes = [
        (enc_x, 7.6, "256x256x32", "DoubleConv", "#e8f1fb"),
        (enc_x, 6.0, "128x128x64", "DoubleConv", "#e1edf8"),
        (enc_x, 4.4, "64x64x128", "DoubleConv", "#dae8f6"),
        (enc_x, 2.8, "32x32x256", "DoubleConv", "#d3e3f4"),
        (5.25, 1.2, "16x16x512", "DoubleConv", "#f5e3cc"),
        (dec_x, 2.8, "32x32x256", "DoubleConv", "#f7e6d8"),
        (dec_x, 4.4, "64x64x128", "DoubleConv", "#f8ebdf"),
        (dec_x, 6.0, "128x128x64", "DoubleConv", "#f9efe6"),
        (dec_x, 7.6, "256x256x32", "DoubleConv", "#faf3ec"),
    ]

    for i, (x, y, title, detail, color) in enumerate(boxes):
        box(ax, x, y, 2.2, 0.88, title, detail, color)

    for i in range(3):
        arrow(ax, (enc_x, 7.16 - i * 1.6), (enc_x, 6.44 - i * 1.6))
        ax.text(
            enc_x + 0.62,
            6.75 - i * 1.6,
            "2x2 pool",
            fontsize=8,
            color="#666666",
        )

    arrow(ax, (enc_x, 2.36), (5.25 - 1.1, 1.2))
    arrow(ax, (5.25 + 1.1, 1.2), (dec_x, 2.36))

    arrow(ax, (dec_x, 2.36), (dec_x, 4.04))
    arrow(ax, (dec_x, 4.04), (dec_x, 5.64))
    arrow(ax, (dec_x, 5.64), (dec_x, 7.24))

    skip_pairs = [(2.8, "32x32"), (4.4, "64x64"), (6.0, "128x128"), (7.6, "256x256")]
    for y, label in skip_pairs:
        arrow(
            ax,
            (enc_x + 1.1, y + 0.22),
            (dec_x - 1.1, y + 0.22),
            dashed=True,
        )

    box(ax, dec_x, 8.9, 2.2, 0.62, "1x256x256", "", "#e6e6e6")
    arrow(ax, (dec_x, 7.96), (dec_x, 8.59))
    ax.text(
        dec_x + 1.35,
        9.0,
        "1x1 Conv",
        fontsize=8,
        color="#666666",
    )

    ax.text(
        0.45,
        9.35,
        "U-Net (base=32)",
        fontsize=15,
        color="#1f2d3d",
    )
    ax.text(
        0.45,
        9.0,
        "实线：下采样 / 上采样；虚线：skip connection",
        fontsize=9,
        color="#555555",
    )
    ax.text(
        0.45,
        0.35,
        "蓝色：编码器；橙色：bottleneck；米色：解码器",
        fontsize=9,
        color="#555555",
    )

    plt.tight_layout()
    out_path = OUT / "architecture.png"
    fig.savefig(out_path, dpi=180, bbox_inches="tight")
    plt.close(fig)
    print("saved:", out_path)


if __name__ == "__main__":
    workflow()
    architecture()
