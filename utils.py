import numpy as np
import torch
from PIL import Image

from config import BASE_CH, IMG_SIZE
from model import UNet


def metrics_from_masks(pred, target, eps=1e-6):
    pred = pred.astype(bool)
    target = target.astype(bool)

    tp = int(np.logical_and(pred, target).sum())
    fp = int(np.logical_and(pred, ~target).sum())
    fn = int(np.logical_and(~pred, target).sum())

    dice = (2 * tp + eps) / (2 * tp + fp + fn + eps)
    iou = (tp + eps) / (tp + fp + fn + eps)
    precision = (tp + eps) / (tp + fp + eps)
    recall = (tp + eps) / (tp + fn + eps)

    return {
        "dice": float(dice),
        "iou": float(iou),
        "precision": float(precision),
        "recall": float(recall),
    }


def load_unet(ckpt_path, device):
    checkpoint = torch.load(
        ckpt_path, map_location=device, weights_only=True
    )

    # 新 checkpoint 里存了 base_ch；旧权重没有这个字段时退回 config 的值。
    if isinstance(checkpoint, dict) and "model" in checkpoint:
        state_dict = checkpoint["model"]
        base_ch = int(checkpoint.get("base_ch", BASE_CH))
    else:
        state_dict = checkpoint
        base_ch = BASE_CH

    model = UNet(base=base_ch).to(device)
    model.load_state_dict(state_dict)
    model.eval()
    return model, checkpoint


def to_tensor(image, img_size=IMG_SIZE):
    # 页面推理和训练用同一套预处理：灰度、256×256、[-1,1]。
    image = image.convert("L").resize(
        (img_size, img_size), Image.Resampling.BILINEAR
    )
    x = np.asarray(image, dtype=np.float32) / 255.0
    x = (x - 0.5) / 0.5
    return torch.from_numpy(x)[None, None, :, :]
