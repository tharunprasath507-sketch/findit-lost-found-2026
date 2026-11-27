"""
FindIt AI - Dataset Downloader for Everyday Objects
Fetches public domain and Creative Commons licensed images of everyday objects
from Wikimedia Commons across the 8 required categories for FindIt Lost & Found.
"""

import os
import sys
import json
import time
import argparse
import urllib.request
import urllib.parse
from io import BytesIO
from PIL import Image

CATEGORIES = {
    'bags': [
        'backpack', 'school backpack', 'handbag', 'messenger bag', 'tote bag'
    ],
    'mobile_phones': [
        'smartphone', 'mobile phone', 'cellphone', 'android smartphone', 'iphone smartphone'
    ],
    'laptops': [
        'laptop computer', 'notebook computer', 'thinkpad laptop', 'macbook computer'
    ],
    'books': [
        'hardcover book', 'paperback book', 'open textbook', 'closed novel book'
    ],
    'watches': [
        'wristwatch', 'wrist watch', 'analog wristwatch', 'smartwatch'
    ],
    'bottles': [
        'water bottle', 'reusable bottle', 'metal water bottle', 'plastic drinking bottle'
    ],
    'keys': [
        'door key', 'house key', 'car key', 'bunch of keys', 'keychain keys'
    ],
    'wallets': [
        'leather wallet', 'bifold wallet', 'money wallet', 'pocket wallet'
    ]
}

USER_AGENT = 'FindItAI-EverydayObjectsDataset/1.0 (Academic Lost & Found Project; contact: support@findit-portal.local)'

def fetch_category_images(category, queries, target_dir, max_images=20):
    """Fetch images for a category from Wikimedia Commons API."""
    os.makedirs(target_dir, exist_ok=True)
    downloaded = 0
    seen_urls = set()
    metadata_list = []

    print(f"\n[INFO] Fetching category: '{category}' (Target: {max_images} images)...")

    for query in queries:
        if downloaded >= max_images:
            break

        needed = max_images - downloaded
        limit = min(needed + 5, 20)
        
        api_url = (
            f"https://commons.wikimedia.org/w/api.php?action=query&format=json"
            f"&generator=search&gsrnamespace=6"
            f"&gsrsearch=filetype:bitmap+{urllib.parse.quote(query)}"
            f"&gsrlimit={limit}&prop=imageinfo&iiprop=url|mime|size|extmetadata"
        )

        try:
            req = urllib.request.Request(api_url, headers={'User-Agent': USER_AGENT})
            with urllib.request.urlopen(req, timeout=15) as response:
                payload = json.loads(response.read().decode('utf-8'))
        except Exception as e:
            print(f"  [WARN] Failed to query Wikimedia API for '{query}': {e}")
            continue

        pages = payload.get('query', {}).get('pages', {})
        for page_id, page in pages.items():
            if downloaded >= max_images:
                break

            imageinfo = page.get('imageinfo', [])
            if not imageinfo:
                continue

            info = imageinfo[0]
            url = info.get('url')
            mime = info.get('mime', '')
            title = page.get('title', f"file_{page_id}")

            if not url or url in seen_urls:
                continue
            if mime not in ['image/jpeg', 'image/png', 'image/webp']:
                continue

            # Skip huge files (>10MB) to conserve bandwidth & time
            size_bytes = info.get('size', 0)
            if size_bytes > 12 * 1024 * 1024:
                continue

            seen_urls.add(url)

            # Download and verify image in-memory
            try:
                img_req = urllib.request.Request(url, headers={'User-Agent': USER_AGENT})
                with urllib.request.urlopen(img_req, timeout=20) as img_resp:
                    img_data = img_resp.read()

                # Integrity check with Pillow
                with Image.open(BytesIO(img_data)) as test_img:
                    test_img.verify()

                # Determine extension
                ext = '.jpg' if 'jpeg' in mime or 'jpg' in url.lower() else ('.png' if 'png' in mime else '.webp')
                filename = f"{category}_{downloaded + 1:04d}{ext}"
                filepath = os.path.join(target_dir, filename)

                with open(filepath, 'wb') as f:
                    f.write(img_data)

                downloaded += 1
                metadata_list.append({
                    'filename': filename,
                    'category': category,
                    'source_title': title,
                    'source_url': url,
                    'mime': mime,
                    'file_size_bytes': len(img_data)
                })
                print(f"  [{downloaded}/{max_images}] Saved {filename} ({len(img_data)//1024} KB) - {title[:40]}...")

                # Respectful delay between requests
                time.sleep(0.3)

            except Exception as e:
                print(f"  [DEBUG] Skipped '{title[:30]}': {e}")
                continue

    print(f"[COMPLETED] Category '{category}': {downloaded} images downloaded.")
    return metadata_list

def main():
    parser = argparse.ArgumentParser(description="Download public domain everyday object dataset for FindIt AI.")
    parser.add_argument('--output_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'raw'),
                        help="Target directory for raw images")
    parser.add_argument('--per_category', type=int, default=20,
                        help="Number of images to fetch per category (default: 20)")
    parser.add_argument('--category', type=str, choices=list(CATEGORIES.keys()) + ['all'], default='all',
                        help="Category to download, or 'all'")
    args = parser.parse_args()

    raw_dir = os.path.abspath(args.output_dir)
    print("=" * 65)
    print("FindIt AI - Everyday Objects Dataset Downloader")
    print(f"Destination: {raw_dir}")
    print(f"Target count: {args.per_category} per category")
    print("=" * 65)

    all_metadata = []
    targets = CATEGORIES.items() if args.category == 'all' else [(args.category, CATEGORIES[args.category])]

    for cat_name, queries in targets:
        cat_dir = os.path.join(raw_dir, cat_name)
        meta = fetch_category_images(cat_name, queries, cat_dir, max_images=args.per_category)
        all_metadata.extend(meta)

    # Save metadata log
    meta_path = os.path.join(os.path.dirname(raw_dir), 'raw_metadata.json')
    with open(meta_path, 'w', encoding='utf-8') as f:
        json.dump(all_metadata, f, indent=2)
    print(f"\n[INFO] Saved download metadata ({len(all_metadata)} items) to {meta_path}")

if __name__ == '__main__':
    main()
