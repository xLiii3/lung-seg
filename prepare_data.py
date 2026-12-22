import csv
import random
from collections import defaultdict

from config import (
    IMAGE_DIR,
    MASK_DIR,
    ROOT,
    SEED,
    SPLITS_PATH,
    TRAIN_RATIO,
    VAL_RATIO,
)


def find_mask(image_path):
    """先找 <stem>_mask.png，再找和原图同名的 <stem>.png；两种命名数据里都出现过。"""
    for filename in (f"{image_path.stem}_mask.png", f"{image_path.stem}.png"):
        candidate = MASK_DIR / filename
        if candidate.exists():
            return candidate
    return None


def patient_id(stem):
    """取前两段当患者编号；同一患者的两次检查不能分到不同集合。"""
    parts = stem.split("_")
    if len(parts) >= 2:
        return f"{parts[0]}_{parts[1]}"
    return stem


def source_of(stem):
    if stem.startswith("MCUCXR"):
        return "montgomery"
    if stem.startswith("CHNCXR"):
        return "shenzhen"
    return "other"


def assign_groups(group_sizes, rng):
    """按病例组整体分配，每次补给离目标最远的集合；组大小不同，最后不会刚好是 70/15/15。"""
    group_ids = list(group_sizes)
    rng.shuffle(group_ids)

    total = sum(group_sizes.values())
    targets = {
        "train": int(total * TRAIN_RATIO),
        "val": int(total * VAL_RATIO),
    }
    targets["test"] = total - targets["train"] - targets["val"]

    counts = {"train": 0, "val": 0, "test": 0}
    assigned = {"train": [], "val": [], "test": []}

    for gid in group_ids:
        split = max(
            ("train", "val", "test"),
            key=lambda name: targets[name] - counts[name],
        )
        assigned[split].append(gid)
        counts[split] += group_sizes[gid]

    return assigned


def make_splits(items, seed):
    by_source = defaultdict(list)
    for item in items:
        by_source[item["source"]].append(item)

    rng = random.Random(seed)
    result = {"train": [], "val": [], "test": []}

    # 两个来源分别分层，避免某个来源整批落到同一个 split。
    for source in sorted(by_source):
        groups = defaultdict(list)
        for item in by_source[source]:
            groups[item["patient_id"]].append(item)

        group_sizes = {gid: len(rows) for gid, rows in groups.items()}
        assigned = assign_groups(group_sizes, rng)

        for split, group_ids in assigned.items():
            for gid in group_ids:
                for item in groups[gid]:
                    row = dict(item)
                    row["split"] = split
                    result[split].append(row)

    return result


def main():
    if not IMAGE_DIR.is_dir() or not MASK_DIR.is_dir():
        raise SystemExit(
            f"找不到 {IMAGE_DIR} 或 {MASK_DIR}，先看 config.py 里的路径"
        )

    items = []
    skipped = []

    for image_path in sorted(IMAGE_DIR.glob("*.png")):
        mask_path = find_mask(image_path)
        if mask_path is None:
            skipped.append(image_path.name)
            continue

        items.append(
            {
                "name": image_path.stem,
                "patient_id": patient_id(image_path.stem),
                "source": source_of(image_path.stem),
                "image": image_path.relative_to(ROOT).as_posix(),
                "mask": mask_path.relative_to(ROOT).as_posix(),
            }
        )

    if not items:
        raise SystemExit("没有找到任何配对的 image/mask，请检查文件名和目录")

    splits = make_splits(items, SEED)

    split_names = {
        split: {item["name"] for item in rows}
        for split, rows in splits.items()
    }
    for left in ("train", "val", "test"):
        for right in ("train", "val", "test"):
            if left < right:
                overlap = split_names[left] & split_names[right]
                assert not overlap, f"{left}/{right} 有重叠样本: {overlap}"

    patient_to_splits = defaultdict(set)
    for split, rows in splits.items():
        for item in rows:
            patient_to_splits[item["patient_id"]].add(split)
    assert all(
        len(split_set) == 1 for split_set in patient_to_splits.values()
    ), "同一个 patient_id 跨了多个 split"

    with open(SPLITS_PATH, "w", encoding="utf-8", newline="") as f:
        fieldnames = ["name", "patient_id", "source", "image", "mask", "split"]
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for split in ("train", "val", "test"):
            writer.writerows(splits[split])

    print(f"配对总数: {len(items)}，没有 mask 跳过: {len(skipped)}")
    for split in ("train", "val", "test"):
        rows = splits[split]
        counts = defaultdict(int)
        for item in rows:
            counts[item["source"]] += 1
        print(
            f"{split:5s}: {len(rows):3d} | "
            f"montgomery={counts['montgomery']:3d} | "
            f"shenzhen={counts['shenzhen']:3d} | "
            f"other={counts['other']:3d}"
        )
        if not rows:
            print(f"警告: {split} 为空，可能是数据太少或单个病例组过大")

    if skipped:
        print("前 10 张被跳过的图片:", skipped[:10])


if __name__ == "__main__":
    main()
