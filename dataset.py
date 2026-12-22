import random

import numpy as np
import torch
from PIL import Image, ImageEnhance, ImageOps
from torch.utils.data import Dataset

from config import IMG_SIZE, ROOT


class LungDataset(Dataset):
    def __init__(self, df, img_size=IMG_SIZE, augment=False):
        self.df = df.reset_index(drop=True)
        self.img_size = img_size
        self.augment = augment
        self._cache = {}

    def __len__(self):
        return len(self.df)

    def _load(self, idx):
        if idx not in self._cache:
            row = self.df.iloc[idx]

            # 图像用双线性，mask 用最近邻；mask 不能插出灰边。
            with Image.open(ROOT / row["image"]) as im:
                image = im.convert("L").resize(
                    (self.img_size, self.img_size),
                    Image.Resampling.BILINEAR,
                )
            with Image.open(ROOT / row["mask"]) as mk:
                mask = mk.convert("L").resize(
                    (self.img_size, self.img_size),
                    Image.Resampling.NEAREST,
                )

            # 原图 3000 多像素，第一次读就缩到 256 并留在内存；后面各轮直接用缓存。
            self._cache[idx] = (image.copy(), mask.copy())

        return self._cache[idx]

    def __getitem__(self, idx):
        image, mask = self._load(idx)

        if self.augment:
            # 左右翻转会交换左右肺，但这里只输出肺野，不分左右。
            if random.random() < 0.5:
                image = ImageOps.mirror(image)
                mask = ImageOps.mirror(mask)

            if random.random() < 0.5:
                # 角度只开 ±5°，胸片正面位很少歪得更多，旋转后边缘会补黑。
                angle = random.uniform(-5, 5)
                image = image.rotate(
                    angle,
                    resample=Image.Resampling.BILINEAR,
                    fillcolor=0,
                )
                mask = mask.rotate(
                    angle,
                    resample=Image.Resampling.NEAREST,
                    fillcolor=0,
                )

            if random.random() < 0.5:
                # 亮度只改图像，mask 不动。
                image = ImageEnhance.Brightness(image).enhance(
                    random.uniform(0.85, 1.15)
                )

        image_np = np.asarray(image, dtype=np.float32) / 255.0
        mask_np = np.asarray(mask, dtype=np.float32)

        # mask 有 0/255 和 0/1 两种存法，先统一到 0/1。
        if mask_np.max() > 1.0:
            mask_np = mask_np / 255.0
        mask_np = (mask_np > 0.5).astype(np.float32)

        image_np = (image_np - 0.5) / 0.5

        return (
            torch.from_numpy(image_np)[None, :, :],
            torch.from_numpy(mask_np)[None, :, :],
        )
