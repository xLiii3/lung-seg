import io
import time

import numpy as np
import streamlit as st
import torch
from PIL import Image

from config import ARTIFACT_DIR, IMG_SIZE, THRESHOLD
from utils import load_unet, to_tensor

st.set_page_config(
    page_title="胸片肺野分割",
    layout="wide",
)

st.markdown(
    """
<style>
[data-testid="stToolbar"] {visibility: hidden;}
</style>
""",
    unsafe_allow_html=True,
)


@st.cache_resource
def get_model():
    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    ckpt_path = ARTIFACT_DIR / "unet_best.pth"
    if not ckpt_path.exists():
        st.error("还没有训练好的模型，请先运行 train.py。")
        st.stop()

    model, checkpoint = load_unet(ckpt_path, device)
    threshold = float(
        checkpoint.get("threshold", THRESHOLD)
        if isinstance(checkpoint, dict)
        else THRESHOLD
    )
    img_size = int(
        checkpoint.get("img_size", IMG_SIZE)
        if isinstance(checkpoint, dict)
        else IMG_SIZE
    )

    # 第一次 CUDA 前向会初始化内核；先空跑一次，省得把启动耗时算到用户头上。
    with torch.no_grad():
        logits = model(torch.zeros(1, 1, img_size, img_size, device=device))
        _ = torch.sigmoid(logits)[0, 0].cpu().numpy()
    if device.type == "cuda":
        torch.cuda.synchronize()

    return model, device, threshold, img_size


def make_overlay(image, mask, img_size):
    base = image.convert("L").resize(
        (img_size, img_size), Image.Resampling.BILINEAR
    )
    rgb = np.asarray(base.convert("RGB"), dtype=np.float32) / 255.0

    # 红色叠在预测肺野上；页面是推理场景，不显示 GT。
    fg = mask > 0.5
    color = np.array([1.0, 0.2, 0.15], dtype=np.float32)
    rgb[fg] = rgb[fg] * 0.55 + color * 0.45
    return np.clip(rgb, 0, 1)


def main():
    model, device, threshold, img_size = get_model()

    st.title("胸片肺野分割")
    st.caption(
        "上传一张正面胸片，模型会给出左右肺野的掩码。"
        "这是一个课程项目，不作为临床诊断依据。"
    )

    st.sidebar.header("输入")
    uploaded = st.sidebar.file_uploader(
        "选择胸片图片", type=["png", "jpg", "jpeg"]
    )

    if uploaded is None:
        st.info("在左侧上传胸片后开始预测。")
        return

    try:
        image = Image.open(uploaded).convert("L")
    except Exception as exc:
        st.error(f"图片读取失败：{exc}")
        return

    x = to_tensor(image, img_size).to(device)

    with torch.no_grad():
        if device.type == "cuda":
            torch.cuda.synchronize()
        start = time.perf_counter()
        logits = model(x)
        probs = torch.sigmoid(logits)[0, 0].cpu().numpy()
        if device.type == "cuda":
            torch.cuda.synchronize()
        elapsed_ms = (time.perf_counter() - start) * 1000

    mask = (probs > threshold).astype(np.uint8)

    col1, col2 = st.columns(2)
    with col1:
        st.subheader("原图")
        st.image(
            image,
            caption=f"{image.width} × {image.height}",
            use_container_width=True,
        )
    with col2:
        st.subheader("分割结果")
        st.image(
            make_overlay(image, mask, img_size),
            caption=f"红色为预测肺野，阈值 {threshold:g}",
            use_container_width=True,
        )

    # 页面计时只算模型前向和结果回传；读图、缩放、渲染不算。
    m1, m2, m3 = st.columns(3)
    m1.metric("前景占比", f"{mask.mean():.1%}")
    m2.metric("模型前向", f"{elapsed_ms:.1f} ms")
    m3.metric("输入尺寸", f"{img_size} × {img_size}")
    st.caption("耗时统计模型前向与结果回传，不含图片读取、缩放和界面渲染。")

    mask_img = Image.fromarray(mask * 255)
    buffer = io.BytesIO()
    mask_img.save(buffer, format="PNG")
    st.download_button(
        "下载二值掩码 PNG",
        data=buffer.getvalue(),
        file_name="lung_mask.png",
        mime="image/png",
    )

    with st.expander("模型说明"):
        st.write(
            "U-Net 在 256×256 灰度图上做二值分割，输出每个像素属于肺野的概率。"
            "训练损失为 0.5×BCE + 0.5×Dice，以 0.5 为阈值得到最终掩码。"
        )
        st.write(f"当前推理设备：{device}")


if __name__ == "__main__":
    main()
