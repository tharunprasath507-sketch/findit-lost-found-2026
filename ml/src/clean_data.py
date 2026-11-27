"""
FindIt AI - Data Cleaning & Deduplication Module
Scans raw image directories, removes corrupt or unreadable files,
and eliminates duplicate images using cryptographic SHA-256 and MD5 hashing.
"""

import os
import sys
import hashlib
import json
import argparse
from PIL import Image

CATEGORIES = ['bags', 'mobile_phones', 'laptops', 'books', 'watches', 'bottles', 'keys', 'wallets']

def compute_file_hash(filepath, algorithm='sha256'):
    """Compute cryptographic hash of a file."""
    h = hashlib.sha256() if algorithm == 'sha256' else hashlib.md5()
    with open(filepath, 'rb') as f:
        while chunk := f.read(65536):
            h.update(chunk)
    return h.hexdigest()

def verify_image_integrity(filepath):
    """
    Verify image is readable, uncorrupted, and has valid dimensions.
    Returns (is_valid, error_reason)
    """
    try:
        # First check: Image.verify checks file structure/headers
        with Image.open(filepath) as img:
            img.verify()
        
        # Second check: Re-open and load pixel data (catches truncated JPEGs)
        with Image.open(filepath) as img:
            img.load()
            width, height = img.size
            if width < 32 or height < 32:
                return False, f"Resolution too small ({width}x{height})"
            if img.mode not in ['RGB', 'RGBA', 'L', 'P', 'CMYK']:
                return False, f"Unsupported color mode ({img.mode})"
        return True, None
    except Exception as e:
        return False, str(e)

def clean_category_images(category_dir, category_name):
    """
    Cleans a single category directory of corrupt and duplicate images.
    Returns stats dictionary and dict of clean file hashes.
    """
    stats = {
        'category': category_name,
        'total_scanned': 0,
        'corrupted_removed': 0,
        'duplicates_removed': 0,
        'valid_retained': 0,
        'retained_files': []
    }

    if not os.path.exists(category_dir):
        return stats, {}

    seen_hashes = {}
    files = sorted(os.listdir(category_dir))

    for fname in files:
        fpath = os.path.join(category_dir, fname)
        if not os.path.isfile(fpath):
            continue

        ext = os.path.splitext(fname)[1].lower()
        if ext not in ['.jpg', '.jpeg', '.png', '.webp', '.bmp']:
            continue

        stats['total_scanned'] += 1

        # Check 1: Integrity
        is_valid, error_reason = verify_image_integrity(fpath)
        if not is_valid:
            print(f"  [CORRUPT] Removing {fname}: {error_reason}")
            try:
                os.remove(fpath)
            except OSError as e:
                print(f"    Failed to remove: {e}")
            stats['corrupted_removed'] += 1
            continue

        # Check 2: Deduplication via SHA-256
        file_hash = compute_file_hash(fpath, 'sha256')
        if file_hash in seen_hashes:
            print(f"  [DUPLICATE] Removing {fname} (identical to {seen_hashes[file_hash]})")
            try:
                os.remove(fpath)
            except OSError as e:
                print(f"    Failed to remove: {e}")
            stats['duplicates_removed'] += 1
            continue

        # Valid & Unique
        seen_hashes[file_hash] = fname
        stats['valid_retained'] += 1
        stats['retained_files'].append(fname)

    return stats, seen_hashes

def run_cleaning_pipeline(raw_dir):
    """Run cleaning on all categories in the raw directory."""
    print("=" * 65)
    print("FindIt AI - Image Cleaning & Deduplication Pipeline")
    print(f"Target directory: {raw_dir}")
    print("=" * 65)

    all_stats = []
    global_hashes = {}
    cross_category_duplicates = 0

    for cat in CATEGORIES:
        cat_dir = os.path.join(raw_dir, cat)
        print(f"\n[SCAN] Checking category: '{cat}'...")
        cat_stats, cat_hashes = clean_category_images(cat_dir, cat)

        # Cross-category duplicate check
        for h, fname in list(cat_hashes.items()):
            if h in global_hashes:
                other_cat, other_fname = global_hashes[h]
                print(f"  [CROSS-CAT DUPLICATE] {fname} in '{cat}' matches {other_fname} in '{other_cat}'! Removing.")
                try:
                    os.remove(os.path.join(cat_dir, fname))
                    cat_stats['duplicates_removed'] += 1
                    cat_stats['valid_retained'] -= 1
                    cat_stats['retained_files'].remove(fname)
                    cross_category_duplicates += 1
                except Exception as e:
                    print(f"    Failed to remove cross-category duplicate: {e}")
            else:
                global_hashes[h] = (cat, fname)

        all_stats.append(cat_stats)
        print(f"  Summary for '{cat}': Scanned={cat_stats['total_scanned']}, "
              f"Corrupt={cat_stats['corrupted_removed']}, "
              f"Duplicates={cat_stats['duplicates_removed']}, "
              f"Valid Retained={cat_stats['valid_retained']}")

    report_path = os.path.join(os.path.dirname(raw_dir), 'cleaning_report.json')
    with open(report_path, 'w', encoding='utf-8') as f:
        json.dump(all_stats, f, indent=2)

    total_scanned = sum(s['total_scanned'] for s in all_stats)
    total_corrupt = sum(s['corrupted_removed'] for s in all_stats)
    total_dupes = sum(s['duplicates_removed'] for s in all_stats)
    total_valid = sum(s['valid_retained'] for s in all_stats)

    print("\n" + "=" * 65)
    print(f"CLEANING COMPLETE:")
    print(f"  Total Scanned:            {total_scanned}")
    print(f"  Corrupted Removed:        {total_corrupt}")
    print(f"  Duplicates Removed:       {total_dupes}")
    print(f"  Valid Unique Retained:    {total_valid}")
    print(f"  Cleaning report saved:    {report_path}")
    print("=" * 65)

    return all_stats

def main():
    parser = argparse.ArgumentParser(description="Clean and deduplicate everyday object images.")
    parser.add_argument('--raw_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'),
                        help="Path to raw dataset directory")
    args = parser.parse_args()
    raw_dir = os.path.abspath(args.raw_dir)
    run_cleaning_pipeline(raw_dir)

if __name__ == '__main__':
    main()
