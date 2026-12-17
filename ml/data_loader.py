import os
import random
from typing import Tuple

import cv2
import kagglehub
import numpy as np
import pandas as pd
from PIL import Image
from sklearn.model_selection import train_test_split

from ml.config import (
    BLUR_DROP_RATIO,
    KAGGLE_DATASET_SLUG,
    MIN_IMAGE_SIZE,
    SEED,
    TARGET_CLASSES,
    VALID_IMAGE_EXTS,
)


def find_dataset_base_dir(dataset_path: str) -> str:
    """Locate the folder containing all 5 target vehicle class directories."""
    for root, dirs, _ in os.walk(dataset_path):
        lower_dirs = [d.lower() for d in dirs]
        if all(cls in lower_dirs for cls in TARGET_CLASSES):
            return root
    raise FileNotFoundError(
        f"Không tìm thấy đủ {len(TARGET_CLASSES)} lớp mục tiêu trong {dataset_path}"
    )


def load_and_clean_dataset(
    max_per_class: int = 200,
    test_size: float = 0.20,
    seed: int = SEED,
) -> Tuple[pd.DataFrame, pd.DataFrame, dict]:
    """
    Download MIO-TCD subset from KaggleHub, filter corrupted / tiny / blurry images,
    balance classes to `max_per_class`, and perform stratified train/test split.
    """
    print(f"Đang tải/kiểm tra dataset MIO-TCD từ KaggleHub ({KAGGLE_DATASET_SLUG})...")
    dataset_path = kagglehub.dataset_download(KAGGLE_DATASET_SLUG)
    base_dir = find_dataset_base_dir(dataset_path)
    print(f"Thư mục dữ liệu: {base_dir}")

    cleaned_by_class = {}
    cleaning_stats = {}

    print("Đang làm sạch dữ liệu (lọc ảnh lỗi, quá nhỏ < 64px, loại 15% ảnh mờ nhất)...")
    for cls in TARGET_CLASSES:
        actual_folder = [d for d in os.listdir(base_dir) if d.lower() == cls][0]
        cls_path = os.path.join(base_dir, actual_folder)

        valid_images = []
        total_raw = 0
        for fname in os.listdir(cls_path):
            if not fname.lower().endswith(VALID_IMAGE_EXTS):
                continue
            total_raw += 1
            fpath = os.path.join(cls_path, fname)
            try:
                with Image.open(fpath) as img:
                    w, h = img.size
                    if w < MIN_IMAGE_SIZE or h < MIN_IMAGE_SIZE:
                        continue
                    gray = cv2.cvtColor(np.array(img.convert("RGB")), cv2.COLOR_RGB2GRAY)
                    sharpness = float(cv2.Laplacian(gray, cv2.CV_64F).var())
                    valid_images.append((fpath, sharpness))
            except Exception:
                continue

        valid_images.sort(key=lambda x: x[1])
        cut_idx = int(len(valid_images) * BLUR_DROP_RATIO)
        kept = [item[0] for item in valid_images[cut_idx:]]
        cleaned_by_class[cls] = kept
        cleaning_stats[cls] = {
            "raw_count": total_raw,
            "valid_after_clean": len(kept),
        }
        print(f"  - Lớp '{cls}': giữ lại {len(kept)}/{total_raw} ảnh đạt chuẩn")

    n_samples = min(max_per_class, min(len(v) for v in cleaned_by_class.values()))
    print(
        f"Cân bằng dữ liệu: {n_samples} ảnh/lớp (Tổng = {n_samples * len(TARGET_CLASSES)} ảnh)"
    )

    filepaths, labels = [], []
    rng = random.Random(seed)
    for cls in TARGET_CLASSES:
        sampled = rng.sample(cleaned_by_class[cls], n_samples)
        filepaths.extend(sampled)
        labels.extend([cls] * n_samples)

    df_data = pd.DataFrame({"filepath": filepaths, "label": labels})
    train_df, test_df = train_test_split(
        df_data,
        test_size=test_size,
        random_state=seed,
        stratify=df_data["label"],
    )
    train_df = train_df.reset_index(drop=True)
    test_df = test_df.reset_index(drop=True)

    summary = {
        "n_per_class": n_samples,
        "total_images": len(df_data),
        "train_images": len(train_df),
        "test_images": len(test_df),
        "per_class_cleaning": cleaning_stats,
    }
    print(f"Sẵn sàng: Train = {len(train_df)} ảnh | Test = {len(test_df)} ảnh")
    return train_df, test_df, summary
