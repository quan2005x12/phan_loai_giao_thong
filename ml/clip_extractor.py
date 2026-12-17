from typing import List, Set

import pandas as pd
import torch
from PIL import Image
from transformers import CLIPModel, CLIPProcessor

from ml.config import (
    CLIP_MODEL_ID,
    STRUCT_KEYS,
    STRUCT_PROMPTS,
    TYPE_KEYS,
    TYPE_PROMPTS,
)


def row_to_items(row: pd.Series) -> Set[str]:
    """
    Discretize CLIP probabilities into qualitative transaction items
    (matching Untitled6.ipynb Cell 4, excluding aspect_ratio to avoid camera-angle bias).
    """
    items: Set[str] = set()

    for grp in TYPE_KEYS:
        val = float(row[grp])
        if val >= 0.50:
            items.add(f"{grp}_Cao")
        elif val >= 0.20:
            items.add(f"{grp}_TrungBinh")

    top_type = max(TYPE_KEYS, key=lambda g: float(row[g]))
    items.add(f"NoiTroi_{top_type}")

    top_struct = max(STRUCT_KEYS, key=lambda g: float(row[g]))
    items.add(top_struct)

    return items


class CLIPFeatureExtractor:
    """Wrapper around OpenAI CLIP ViT-B/32 for semantic vehicle feature extraction."""

    def __init__(self, model_id: str = CLIP_MODEL_ID, device: str | None = None):
        self.model_id = model_id
        self.device = device or ("cuda" if torch.cuda.is_available() else "cpu")
        self.model = CLIPModel.from_pretrained(self.model_id).to(self.device).eval()
        self.processor = CLIPProcessor.from_pretrained(self.model_id)
        self.logit_scale = self.model.logit_scale.exp().item()

        self.text_type_embeds = self._encode_texts(list(TYPE_PROMPTS.values()))
        self.text_struct_embeds = self._encode_texts(list(STRUCT_PROMPTS.values()))

    def _encode_texts(self, prompt_list: List[str]) -> torch.Tensor:
        inputs = self.processor(
            text=prompt_list, return_tensors="pt", padding=True
        ).to(self.device)
        with torch.no_grad():
            feats = self.model.get_text_features(**inputs)
            if not isinstance(feats, torch.Tensor):
                feats = feats.pooler_output
            return feats / feats.norm(p=2, dim=-1, keepdim=True)

    def extract_batch(self, pil_images: List[Image.Image]) -> pd.DataFrame:
        """Compute CLIP type & structure probabilities for a batch of PIL images."""
        aspect_ratios = [img.size[0] / max(img.size[1], 1) for img in pil_images]
        inputs = self.processor(images=pil_images, return_tensors="pt").to(self.device)

        with torch.no_grad():
            img_feats = self.model.get_image_features(**inputs)
            if not isinstance(img_feats, torch.Tensor):
                img_feats = img_feats.pooler_output
            img_feats = img_feats / img_feats.norm(p=2, dim=-1, keepdim=True)

            probs_type = (
                torch.softmax(
                    self.logit_scale * (img_feats @ self.text_type_embeds.T), dim=-1
                )
                .cpu()
                .numpy()
            )
            probs_struct = (
                torch.softmax(
                    self.logit_scale * (img_feats @ self.text_struct_embeds.T), dim=-1
                )
                .cpu()
                .numpy()
            )

        df_t = pd.DataFrame(probs_type, columns=TYPE_KEYS)
        df_s = pd.DataFrame(probs_struct, columns=STRUCT_KEYS)
        df_out = pd.concat([df_t, df_s], axis=1)
        df_out["aspect_ratio"] = aspect_ratios
        return df_out

    def extract_dataset(self, df: pd.DataFrame, batch_size: int = 32) -> pd.DataFrame:
        """Extract CLIP features across a DataFrame containing a `filepath` column."""
        dfs = []
        paths = df["filepath"].tolist()
        total = len(paths)
        for i in range(0, total, batch_size):
            batch_imgs = []
            for p in paths[i : i + batch_size]:
                with Image.open(p) as im:
                    batch_imgs.append(im.convert("RGB"))
            dfs.append(self.extract_batch(batch_imgs))
            done = min(i + batch_size, total)
            if (i // batch_size) % 5 == 0 or done >= total:
                print(f"  Đã trích xuất CLIP: {done}/{total} ảnh...")
        return pd.concat(dfs, ignore_index=True)
