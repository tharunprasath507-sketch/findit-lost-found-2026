"""
FindIt AI - Visual Similarity Matching & Embedding Engine
Extracts deep feature embeddings from MobileNetV2,
computes Cosine Similarity, ranks matches, and evaluates Precision@K and Recall@K.
"""

import os
import sys
import torch
import torch.nn as nn
import numpy as np
from PIL import Image
import torchvision.transforms as transforms

sys.path.insert(0, os.path.dirname(__file__))
from model import FindItClassifier

def get_inference_transform():
    """Standard normalization transform matching training pipeline."""
    mean = [0.5319, 0.4996, 0.4826]
    std = [0.2129, 0.2119, 0.2210]
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

class FeatureExtractor:
    """
    Extracts L2-normalized 1280-dimensional feature embeddings from MobileNetV2.
    """
    def __init__(self, model_path=None, device='cpu'):
        self.device = device
        self.transform = get_inference_transform()
        
        # Build model and load trained weights if provided
        self.model = FindItClassifier(num_classes=8, pretrained=False)
        if model_path and os.path.exists(model_path):
            state_dict = torch.load(model_path, map_location=device)
            self.model.load_state_dict(state_dict)
        self.model.to(device)
        self.model.eval()

    def extract_embedding(self, image_input):
        """
        Extracts 1280-dim L2-normalized embedding from PIL Image or file path.
        """
        if isinstance(image_input, str):
            with Image.open(image_input) as img:
                img_rgb = img.convert('RGB')
        elif isinstance(image_input, Image.Image):
            img_rgb = image_input.convert('RGB')
        else:
            raise ValueError("Input must be a file path string or PIL.Image instance")

        tensor = self.transform(img_rgb).unsqueeze(0).to(self.device)

        with torch.no_grad():
            # Pass through MobileNetV2 feature backbone
            feat = self.model.features(tensor)
            feat = nn.functional.adaptive_avg_pool2d(feat, (1, 1))
            feat = torch.flatten(feat, 1)  # Shape: (1, 1280)
            
            # L2 Normalize
            norm_feat = nn.functional.normalize(feat, p=2, dim=1)
            return norm_feat.squeeze(0).cpu().numpy()

def cosine_similarity(vec1, vec2):
    """
    Computes cosine similarity between two 1D normalized vectors:
    sim(u, v) = (u . v) / (||u|| * ||v||)
    Returns float in range [-1.0, 1.0] (typically 0.0 to 1.0 for image features).
    """
    dot_product = np.dot(vec1, vec2)
    norm1 = np.linalg.norm(vec1)
    norm2 = np.linalg.norm(vec2)
    if norm1 == 0 or norm2 == 0:
        return 0.0
    return float(dot_product / (norm1 * norm2))

def rank_similar_items(query_embedding, item_database, top_k=5, exclude_ids=None):
    """
    Ranks items in database by cosine similarity to query embedding.
    item_database format:
    [
        {'id': 'item_1', 'category': 'watches', 'embedding': np.array(...), 'metadata': {...}},
        ...
    ]
    """
    if exclude_ids is None:
        exclude_ids = set()
    else:
        exclude_ids = set(exclude_ids)

    ranked = []
    for item in item_database:
        if item['id'] in exclude_ids:
            continue

        sim = cosine_similarity(query_embedding, item['embedding'])
        # Convert [-1, 1] to percentage [0%, 100%]
        sim_percent = max(0.0, min(100.0, ((sim + 1.0) / 2.0) * 100.0))

        ranked.append({
            'id': item['id'],
            'category': item.get('category', 'unknown'),
            'similarity_score': round(float(sim), 4),
            'similarity_percent': round(sim_percent, 2),
            'metadata': item.get('metadata', {})
        })

    # Sort descending by similarity
    ranked.sort(key=lambda x: x['similarity_score'], reverse=True)
    return ranked[:top_k]

def evaluate_retrieval_at_k(extractor, dataset_dir, k_values=[1, 3, 5]):
    """
    Evaluates visual similarity retrieval accuracy (Precision@K and Recall@K)
    across all categories without self-matching.
    """
    items_gallery = []
    cat_items = {}

    # 1. Build index from all images in dataset_dir
    item_counter = 0
    for cat in sorted(os.listdir(dataset_dir)):
        cat_dir = os.path.join(dataset_dir, cat)
        if not os.path.isdir(cat_dir):
            continue
        cat_items[cat] = []
        for fname in sorted(os.listdir(cat_dir)):
            if fname.lower().endswith(('.jpg', '.jpeg', '.png')):
                fpath = os.path.join(cat_dir, fname)
                emb = extractor.extract_embedding(fpath)
                item_info = {
                    'id': f"item_{item_counter}",
                    'filename': fname,
                    'category': cat,
                    'embedding': emb
                }
                items_gallery.append(item_info)
                cat_items[cat].append(item_info)
                item_counter += 1

    total_queries = len(items_gallery)
    precision_at_k = {k: [] for k in k_values}
    recall_at_k = {k: [] for k in k_values}

    # 2. Evaluate each image as query against remaining database (exclude self)
    for query_item in items_gallery:
        q_id = query_item['id']
        q_cat = query_item['category']
        q_emb = query_item['embedding']

        # Total relevant items in gallery (excluding self)
        total_relevant = len(cat_items[q_cat]) - 1
        if total_relevant <= 0:
            continue

        ranked_results = rank_similar_items(q_emb, items_gallery, top_k=max(k_values), exclude_ids=[q_id])

        for k in k_values:
            top_k_results = ranked_results[:k]
            relevant_in_top_k = sum(1 for r in top_k_results if r['category'] == q_cat)
            
            prec = relevant_in_top_k / k
            rec = relevant_in_top_k / total_relevant

            precision_at_k[k].append(prec)
            recall_at_k[k].append(rec)

    summary_metrics = {
        'total_queries_evaluated': total_queries,
        'k_metrics': {}
    }

    for k in k_values:
        mean_prec = float(np.mean(precision_at_k[k])) if precision_at_k[k] else 0.0
        mean_rec = float(np.mean(recall_at_k[k])) if recall_at_k[k] else 0.0
        summary_metrics['k_metrics'][f'P@{k}'] = round(mean_prec * 100, 2)
        summary_metrics['k_metrics'][f'R@{k}'] = round(mean_rec * 100, 2)

    return summary_metrics
