"""
FindIt AI - Data Augmentation Pipeline for Everyday Objects
Simulates diverse campus conditions (camera angles, lighting, reflections, rotations)
for lost and found items using pure Pillow and Python standard library (100% resilient).
"""

import os
import random
import math
import argparse
from PIL import Image, ImageEnhance, ImageFilter, ImageOps

class EverydayObjectAugmentor:
    """
    Configurable image augmentation pipeline tailored for everyday lost and found objects:
    - Orientation variations (horizontal flips, subtle rotations)
    - Lighting variations (brightness, contrast, and color saturation jitter)
    - Scale & position variations (random crop and resize)
    - Lens effects (subtle blur, sharpness adjustments)
    """

    def __init__(self, target_size=(224, 224), seed=None):
        self.target_size = target_size
        if seed is not None:
            random.seed(seed)

    def horizontal_flip(self, image, p=0.5):
        """Randomly flip image horizontally."""
        if random.random() < p:
            return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        return image

    def random_rotation(self, image, max_angle=20, fill_color=(128, 128, 128)):
        """Rotate image randomly between -max_angle and +max_angle degrees with neutral background."""
        angle = random.uniform(-max_angle, max_angle)
        return image.rotate(angle, resample=Image.Resampling.BILINEAR, expand=False, fillcolor=fill_color)

    def adjust_brightness(self, image, min_factor=0.8, max_factor=1.2):
        """Simulate day/indoor/shadow lighting variations."""
        factor = random.uniform(min_factor, max_factor)
        enhancer = ImageEnhance.Brightness(image)
        return enhancer.enhance(factor)

    def adjust_contrast(self, image, min_factor=0.8, max_factor=1.2):
        """Simulate high/low contrast scene lighting."""
        factor = random.uniform(min_factor, max_factor)
        enhancer = ImageEnhance.Contrast(image)
        return enhancer.enhance(factor)

    def adjust_color(self, image, min_factor=0.85, max_factor=1.15):
        """Simulate camera sensor color saturation variances."""
        factor = random.uniform(min_factor, max_factor)
        enhancer = ImageEnhance.Color(image)
        return enhancer.enhance(factor)

    def adjust_sharpness(self, image, min_factor=0.7, max_factor=1.4):
        """Simulate camera focus variances."""
        factor = random.uniform(min_factor, max_factor)
        enhancer = ImageEnhance.Sharpness(image)
        return enhancer.enhance(factor)

    def random_crop_and_resize(self, image, scale_range=(0.85, 1.0)):
        """Crop a random bounding box and resize back to target dimensions (simulates distance/zoom)."""
        scale = random.uniform(*scale_range)
        w, h = image.size
        crop_w = int(w * scale)
        crop_h = int(h * scale)

        max_x = w - crop_w
        max_y = h - crop_h

        left = random.randint(0, max_x) if max_x > 0 else 0
        top = random.randint(0, max_y) if max_y > 0 else 0
        right = left + crop_w
        bottom = top + crop_h

        cropped = image.crop((left, top, right, bottom))
        return cropped.resize(self.target_size, Image.Resampling.LANCZOS)

    def subtle_blur(self, image, p=0.25):
        """Simulate slight camera motion blur."""
        if random.random() < p:
            return image.filter(ImageFilter.GaussianBlur(radius=random.uniform(0.5, 1.0)))
        return image

    def transform(self, image):
        """Apply the full randomized augmentation pipeline to a PIL Image."""
        if image.mode != 'RGB':
            image = image.convert('RGB')

        # Sequential stochastic augmentations
        img = self.horizontal_flip(image, p=0.5)
        img = self.random_rotation(img, max_angle=20)
        img = self.adjust_brightness(img, min_factor=0.8, max_factor=1.2)
        img = self.adjust_contrast(img, min_factor=0.8, max_factor=1.2)
        img = self.adjust_color(img, min_factor=0.85, max_factor=1.15)
        img = self.adjust_sharpness(img, min_factor=0.7, max_factor=1.3)
        img = self.random_crop_and_resize(img, scale_range=(0.85, 1.0))
        img = self.subtle_blur(img, p=0.25)

        return img

def generate_augmented_dataset(input_dir, output_dir, multiplier=3, seed=42):
    """
    Takes an input dataset directory (e.g. train split) and creates 'multiplier' augmented copies.
    """
    augmentor = EverydayObjectAugmentor(seed=seed)
    os.makedirs(output_dir, exist_ok=True)
    generated_count = 0

    print("=" * 65)
    print("FindIt AI - Offline Training Set Augmentation Generator")
    print(f"Source:     {input_dir}")
    print(f"Output:     {output_dir}")
    print(f"Multiplier: {multiplier}x")
    print("=" * 65)

    for root, dirs, files in os.walk(input_dir):
        rel_path = os.path.relpath(root, input_dir)
        target_subdir = os.path.join(output_dir, rel_path)
        os.makedirs(target_subdir, exist_ok=True)

        image_files = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.webp'))]
        for fname in image_files:
            src_file = os.path.join(root, fname)
            base_name, ext = os.path.splitext(fname)

            try:
                with Image.open(src_file) as img:
                    img_rgb = img.convert('RGB')

                    # Save original copy
                    orig_dest = os.path.join(target_subdir, f"{base_name}_orig{ext}")
                    img_rgb.save(orig_dest, 'JPEG', quality=95)
                    generated_count += 1

                    # Generate augmented variants
                    for i in range(1, multiplier):
                        aug_img = augmentor.transform(img_rgb)
                        aug_dest = os.path.join(target_subdir, f"{base_name}_aug{i:02d}.jpg")
                        aug_img.save(aug_dest, 'JPEG', quality=95)
                        generated_count += 1

            except Exception as e:
                print(f"  [ERROR] Failed to augment {fname}: {e}")

    print(f"[COMPLETED] Generated {generated_count} augmented training samples in {output_dir}")
    return generated_count

def main():
    parser = argparse.ArgumentParser(description="Everyday objects augmentation utility.")
    parser.add_argument('--input', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'train'),
                        help="Input directory (usually train split)")
    parser.add_argument('--output', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'train_augmented'),
                        help="Output directory for augmented images")
    parser.add_argument('--multiplier', type=int, default=3, help="Total copies per image (default: 3)")
    parser.add_argument('--seed', type=int, default=42, help="Random seed")
    args = parser.parse_args()

    input_dir = os.path.abspath(args.input)
    output_dir = os.path.abspath(args.output)
    if os.path.exists(input_dir):
        generate_augmented_dataset(input_dir, output_dir, multiplier=args.multiplier, seed=args.seed)
    else:
        print(f"[WARN] Input directory not found: {input_dir}. Run preprocess.py first.")

if __name__ == '__main__':
    main()
