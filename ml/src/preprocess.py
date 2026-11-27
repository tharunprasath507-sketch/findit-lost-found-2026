"""
FindIt AI - Image Preprocessing & Dataset Splitting Pipeline
Handles:
1. Aspect-ratio preserving resize (Letterbox / Center-crop) to target dimensions (e.g. 224x224).
2. RGB channel normalization calculation via PIL.ImageStat.
3. Stratified Train (70%) / Validation (15%) / Test (15%) splitting.
4. Strict duplicate prevention across splits using cryptographic SHA-256 verification.
5. Generation of comprehensive dataset summary report (JSON & console table).
"""

import os
import sys
import json
import random
import hashlib
import math
import argparse
from PIL import Image, ImageStat

CATEGORIES = ['bags', 'mobile_phones', 'laptops', 'books', 'watches', 'bottles', 'keys', 'wallets']

def compute_file_hash(filepath):
    """Compute SHA-256 hash of a file for integrity check."""
    h = hashlib.sha256()
    with open(filepath, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def resize_letterbox(img, target_size=(224, 224), fill_color=(128, 128, 128)):
    """
    Resize image to target_size preserving original aspect ratio by letterboxing.
    Avoids geometric distortion of everyday objects.
    """
    target_w, target_h = target_size
    orig_w, orig_h = img.size

    # Compute scale to fit inside target box
    scale = min(target_w / orig_w, target_h / orig_h)
    new_w = max(1, int(orig_w * scale))
    new_h = max(1, int(orig_h * scale))

    # High quality Lanczos resampling
    resized_img = img.resize((new_w, new_h), Image.Resampling.LANCZOS)

    # Paste onto canvas
    new_img = Image.new('RGB', target_size, fill_color)
    paste_x = (target_w - new_w) // 2
    paste_y = (target_h - new_h) // 2
    new_img.paste(resized_img, (paste_x, paste_y))

    return new_img

def process_single_image(input_path, output_path, target_size=(224, 224)):
    """
    Open an image, convert to standard RGB, resize with letterboxing, and save as JPEG.
    """
    with Image.open(input_path) as img:
        # Convert RGBA/P/L to RGB
        if img.mode in ('RGBA', 'LA'):
            # Composite onto neutral white background
            background = Image.new('RGB', img.size, (255, 255, 255))
            background.paste(img, mask=img.split()[-1])
            rgb_img = background
        else:
            rgb_img = img.convert('RGB')

        processed = resize_letterbox(rgb_img, target_size=target_size)
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        processed.save(output_path, 'JPEG', quality=95)

    return output_path

def compute_split_indices(total_count, train_ratio=0.70, val_ratio=0.15, test_ratio=0.15):
    """
    Compute count of images for train, val, test splits.
    Ensures at least 1 image in each split when total_count >= 3.
    """
    if total_count < 3:
        train_count = total_count
        val_count = 0
        test_count = 0
        return train_count, val_count, test_count

    val_count = max(1, int(round(total_count * val_ratio)))
    test_count = max(1, int(round(total_count * test_ratio)))
    train_count = total_count - val_count - test_count

    if train_count < 1:
        train_count = 1
        if val_count > test_count:
            val_count -= 1
        else:
            test_count -= 1

    return train_count, val_count, test_count

def run_preprocessing_pipeline(raw_dir, processed_dir, target_size=(224, 224), seed=42):
    """
    Execute full preprocessing and stratified splitting pipeline.
    """
    random.seed(seed)

    print("=" * 70)
    print("FindIt AI - Image Preprocessing & Stratified Splitting")
    print(f"Raw source:       {raw_dir}")
    print(f"Processed target: {processed_dir}")
    print(f"Target size:      {target_size[0]}x{target_size[1]}")
    print(f"Split ratio:      Train: 70% | Val: 15% | Test: 15% (seed={seed})")
    print("=" * 70)

    # Tracking sets for duplicate prevention across splits
    split_hashes = {
        'train': set(),
        'val': set(),
        'test': set()
    }

    summary_records = {}
    channel_means = []
    channel_stddevs = []

    for cat in CATEGORIES:
        cat_raw_dir = os.path.join(raw_dir, cat)
        if not os.path.exists(cat_raw_dir):
            print(f"[WARN] Raw directory for '{cat}' not found at {cat_raw_dir}")
            continue

        raw_files = [f for f in sorted(os.listdir(cat_raw_dir))
                     if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]

        total_cat_images = len(raw_files)
        if total_cat_images == 0:
            print(f"[WARN] No raw images found for category '{cat}'")
            continue

        # Shuffle deterministically
        shuffled_files = list(raw_files)
        random.shuffle(shuffled_files)

        n_train, n_val, n_test = compute_split_indices(total_cat_images, 0.70, 0.15, 0.15)
        train_files = shuffled_files[:n_train]
        val_files = shuffled_files[n_train:n_train + n_val]
        test_files = shuffled_files[n_train + n_val:n_train + n_val + n_test]

        splits_map = {
            'train': train_files,
            'val': val_files,
            'test': test_files
        }

        cat_summary = {
            'category': cat,
            'raw_count': total_cat_images,
            'train_count': len(train_files),
            'val_count': len(val_files),
            'test_count': len(test_files),
            'train_percent': round((len(train_files) / total_cat_images) * 100, 1),
            'val_percent': round((len(val_files) / total_cat_images) * 100, 1),
            'test_percent': round((len(test_files) / total_cat_images) * 100, 1)
        }

        print(f"\n[PROCESS] Category '{cat}' (Total: {total_cat_images})")
        print(f"  -> Train: {len(train_files)} ({cat_summary['train_percent']}%) | "
              f"Val: {len(val_files)} ({cat_summary['val_percent']}%) | "
              f"Test: {len(test_files)} ({cat_summary['test_percent']}%)")

        for split_name, files in splits_map.items():
            for idx, fname in enumerate(files, 1):
                src_path = os.path.join(cat_raw_dir, fname)
                out_name = f"{cat}_{split_name}_{idx:04d}.jpg"
                dst_path = os.path.join(processed_dir, split_name, cat, out_name)

                # Process, resize & save
                process_single_image(src_path, dst_path, target_size=target_size)

                # Compute content hash of the processed image
                img_hash = compute_file_hash(dst_path)

                # STRICT VERIFICATION: Image hash must NOT exist in another split
                for other_split, other_hashes in split_hashes.items():
                    if other_split != split_name and img_hash in other_hashes:
                        raise ValueError(
                            f"FATAL: Cross-split duplicate detected! Image '{out_name}' in '{split_name}' "
                            f"shares identical hash with an image in '{other_split}'. Split integrity violated!"
                        )

                split_hashes[split_name].add(img_hash)

                # Sample training images for normalization stats calculation
                if split_name == 'train':
                    with Image.open(dst_path) as sample_img:
                        stat = ImageStat.Stat(sample_img)
                        # Normalize 0..255 to 0..1
                        channel_means.append([m / 255.0 for m in stat.mean[:3]])
                        channel_stddevs.append([s / 255.0 for s in stat.stddev[:3]])

        summary_records[cat] = cat_summary

    # Verify cross-split isolation
    train_val_overlap = split_hashes['train'] & split_hashes['val']
    train_test_overlap = split_hashes['train'] & split_hashes['test']
    val_test_overlap = split_hashes['val'] & split_hashes['test']

    assert len(train_val_overlap) == 0, f"Overlap between Train and Val: {len(train_val_overlap)} images"
    assert len(train_test_overlap) == 0, f"Overlap between Train and Test: {len(train_test_overlap)} images"
    assert len(val_test_overlap) == 0, f"Overlap between Val and Test: {len(val_test_overlap)} images"

    # Compute normalization parameters (Mean & Std) from processed training images
    if channel_means:
        mean_rgb = [sum(m[i] for m in channel_means) / len(channel_means) for i in range(3)]
        std_rgb = [sum(s[i] for s in channel_stddevs) / len(channel_stddevs) for i in range(3)]
    else:
        mean_rgb = [0.485, 0.456, 0.406]  # Default ImageNet standard
        std_rgb = [0.229, 0.224, 0.225]

    total_train = sum(s['train_count'] for s in summary_records.values())
    total_val = sum(s['val_count'] for s in summary_records.values())
    total_test = sum(s['test_count'] for s in summary_records.values())
    grand_total = total_train + total_val + total_test

    summary_output = {
        'dataset_name': 'FindIt AI - Everyday Objects Dataset',
        'target_categories': CATEGORIES,
        'num_classes': len(CATEGORIES),
        'target_image_size': list(target_size),
        'color_channels': 3,
        'color_mode': 'RGB',
        'aspect_ratio_mode': 'letterbox_padding (128,128,128)',
        'split_ratio_target': {'train': 0.70, 'val': 0.15, 'test': 0.15},
        'random_seed': seed,
        'duplicate_prevention_verified': True,
        'cross_split_overlaps': {
            'train_val': len(train_val_overlap),
            'train_test': len(train_test_overlap),
            'val_test': len(val_test_overlap)
        },
        'dataset_totals': {
            'total_images': grand_total,
            'train_images': total_train,
            'val_images': total_val,
            'test_images': total_test,
            'train_percent': round((total_train / grand_total) * 100, 2) if grand_total else 0,
            'val_percent': round((total_val / grand_total) * 100, 2) if grand_total else 0,
            'test_percent': round((total_test / grand_total) * 100, 2) if grand_total else 0
        },
        'normalization': {
            'channel_mean_rgb': [round(x, 4) for x in mean_rgb],
            'channel_std_rgb': [round(x, 4) for x in std_rgb],
            'imagenet_comparison': {
                'mean': [0.485, 0.456, 0.406],
                'std': [0.229, 0.224, 0.225]
            }
        },
        'categories_summary': summary_records
    }

    summary_path = os.path.join(os.path.dirname(processed_dir), 'dataset_summary.json')
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary_output, f, indent=2)

    # Print clean Markdown summary table
    print("\n" + "=" * 70)
    print("DATASET PREPARATION & SPLIT SUMMARY")
    print("=" * 70)
    print(f"{'Category':<16} | {'Raw':<5} | {'Train (70%)':<11} | {'Val (15%)':<9} | {'Test (15%)':<10} | {'Total':<6}")
    print("-" * 70)
    for cat, s in summary_records.items():
        print(f"{cat:<16} | {s['raw_count']:<5} | {s['train_count']:<11} | {s['val_count']:<9} | {s['test_count']:<10} | {s['raw_count']:<6}")
    print("-" * 70)
    print(f"{'TOTALS':<16} | {grand_total:<5} | {total_train:<11} | {total_val:<9} | {total_test:<10} | {grand_total:<6}")
    print(f"Percentages:     Train={summary_output['dataset_totals']['train_percent']}% | "
          f"Val={summary_output['dataset_totals']['val_percent']}% | "
          f"Test={summary_output['dataset_totals']['test_percent']}%")
    print(f"Duplicate Isolation Check: PASS (0 overlaps detected)")
    print(f"Calculated Normalization RGB Mean: {[round(x, 3) for x in mean_rgb]}")
    print(f"Calculated Normalization RGB Std:  {[round(x, 3) for x in std_rgb]}")
    print(f"Summary JSON saved to: {summary_path}")
    print("=" * 70)

    return summary_output

def main():
    parser = argparse.ArgumentParser(description="Preprocess and split everyday objects dataset.")
    parser.add_argument('--raw_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'),
                        help="Path to raw dataset directory")
    parser.add_argument('--processed_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed'),
                        help="Path to processed output directory")
    parser.add_argument('--size', type=int, default=224, help="Target image dimension (default: 224 for 224x224)")
    parser.add_argument('--seed', type=int, default=42, help="Random seed for deterministic split")
    args = parser.parse_args()

    run_preprocessing_pipeline(
        raw_dir=os.path.abspath(args.raw_dir),
        processed_dir=os.path.abspath(args.processed_dir),
        target_size=(args.size, args.size),
        seed=args.seed
    )

if __name__ == '__main__':
    main()
