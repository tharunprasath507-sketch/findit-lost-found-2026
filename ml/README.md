# FindIt AI - Everyday Objects Machine Learning Dataset & Pipeline

This module provides the complete dataset preparation, image preprocessing, and data augmentation pipeline for **FindIt - Smart Lost & Found Portal**. It organizes everyday lost and found belongings into a structured dataset for image classification and matching.

---

## 1. ML Folder Structure

```text
findit-lost-found/
└── ml/
    ├── README.md                      # Complete dataset and ML documentation
    ├── requirements.txt               # Project dependencies (Pillow, NumPy, PyTorch, torchvision, Matplotlib)
    ├── data/
    │   ├── raw/                       # 160 original downloaded images across 8 categories
    │   │   ├── bags/ (20)
    │   │   ├── books/ (20)
    │   │   ├── bottles/ (20)
    │   │   ├── keys/ (20)
    │   │   ├── laptops/ (20)
    │   │   ├── mobile_phones/ (20)
    │   │   ├── wallets/ (20)
    │   │   └── watches/ (20)
    │   ├── processed/                 # Standardized 224x224 RGB letterboxed images
    │   │   ├── train/                 # 70% Training split (112 images - 14 per category)
    │   │   ├── val/                   # 15% Validation split (24 images - 3 per category)
    │   │   ├── test/                  # 15% Testing split (24 images - 3 per category)
    │   │   └── train_augmented/       # 3x Offline augmented training set (336 images)
    │   ├── dataset_summary.json       # Metadata, split counts & channel normalization stats
    │   ├── cleaning_report.json       # Deduplication and audit log (0 duplicates, 0 corrupt)
    │   └── raw_metadata.json          # Source image URLs, licensing, and titles
    └── src/
        ├── __init__.py
        ├── download_dataset.py        # Automated Wikimedia Commons downloader
        ├── clean_data.py              # File integrity check & SHA-256 deduplication
        ├── preprocess.py              # Letterbox resize (224x224), RGB conversion & 70/15/15 split
        ├── augmentation.py            # Augmentation pipeline (flips, rotations, jitter, crops)
        ├── model.py                   # MobileNetV2 architecture definition
        ├── train.py                   # PyTorch training pipeline with early stopping
        ├── test.py                    # Independent evaluation on unseen test dataset
        ├── metrics.py                 # Evaluation metrics and confusion matrix generator
        └── evaluate.py                # Model verification script
```

---

## 2. Supported Everyday Object Categories (8 Classes)

| Class ID | Category Name | Description | Campus Belongings Covered |
|:---:|:---|:---|:---|
| 0 | `bags` | Backpacks, school bags, handbags, tote bags | Student backpacks, laptop bags |
| 1 | `books` | Textbooks, lab records, notebooks, novels | Engineering textbooks, library books |
| 2 | `bottles` | Water bottles, reusable flasks, tumblers | Milton, Tupperware, steel bottles |
| 3 | `keys` | Door keys, bike keys, car keys, keychains | Hostel room keys, two-wheeler keys |
| 4 | `laptops` | Notebook computers, MacBooks, ThinkPads | Student laptops left in labs/library |
| 5 | `mobile_phones` | Smartphones, Android, iPhones | Phones left in classrooms/food court |
| 6 | `wallets` | Leather wallets, cardholders, money clips | Student ID wallets, pocket purses |
| 7 | `watches` | Analog wristwatches, digital watches, smartwatches | Fastrack, Casio, fitness bands |

---

## 3. Dataset Preparation & Split Verification

### A. Dataset Statistics

| Category | Raw Downloaded | Train Split (70%) | Validation Split (15%) | Test Split (15%) | Total Retained |
|:---|:---:|:---:|:---:|:---:|:---:|
| **bags** | 20 | 14 | 3 | 3 | 20 |
| **books** | 20 | 14 | 3 | 3 | 20 |
| **bottles** | 20 | 14 | 3 | 3 | 20 |
| **keys** | 20 | 14 | 3 | 3 | 20 |
| **laptops** | 20 | 14 | 3 | 3 | 20 |
| **mobile_phones** | 20 | 14 | 3 | 3 | 20 |
| **wallets** | 20 | 14 | 3 | 3 | 20 |
| **watches** | 20 | 14 | 3 | 3 | 20 |
| **TOTAL** | **160** | **112 (70.0%)** | **24 (15.0%)** | **24 (15.0%)** | **160 (100%)** |

### B. Preprocessing Specifications
- **Image Dimensions**: Exactly 224 x 224 pixels across all 160 processed images.
- **Color Format**: 3-channel standard RGB (8 bits per channel). Alpha channels in PNGs are composited over a clean neutral canvas.
- **Aspect Ratio Preservation**: High-quality Lanczos resampling with letterbox padding (`RGB(128, 128, 128)`) to preserve geometric object shapes.
- **Zero Cross-Split Duplicates**: Verified with cryptographic SHA-256 hashes (`Train ∩ Val = ∅`, `Train ∩ Test = ∅`, `Val ∩ Test = ∅`).
- **Calculated Normalization Parameters**:
  - RGB Channel Mean: `[0.5319, 0.4996, 0.4826]`
  - RGB Channel Std Dev: `[0.2129, 0.2119, 0.2210]`

---

## 4. Pipeline Execution Scripts

### Step 1: Install Dependencies
```bash
python -m pip install -r ml/requirements.txt
```

### Step 2: Download Raw Dataset (Public Domain & CC Licensed)
```bash
python ml/src/download_dataset.py --per_category 20
```

### Step 3: Clean & Deduplicate
```bash
python ml/src/clean_data.py
```

### Step 4: Preprocess, Resize (224x224), and Split (70/15/15)
```bash
python ml/src/preprocess.py --size 224 --seed 42
```

### Step 5: Generate Offline Augmented Training Set
```bash
python ml/src/augmentation.py --multiplier 3
```

---

## 5. Offline Data Augmentation

To simulate campus conditions (lighting, angles, camera distances), `augmentation.py` applies:
1. **Random Horizontal Flip** (p=0.5)
2. **Random Rotation** (-20 deg to +20 deg with neutral padding)
3. **Brightness Variations** (0.8x to 1.2x)
4. **Contrast Variations** (0.8x to 1.2x)
5. **Color Saturation Variations** (0.85x to 1.15x)
6. **Sharpness Variations** (0.7x to 1.3x)
7. **Random Crop & Zoom** (85% to 100% scale preserved to 224x224)
8. **Subtle Motion Blur** (p=0.25, Gaussian radius 0.5-1.0)

Generates 336 augmented samples in `ml/data/processed/train_augmented/` (3x expansion of training data).
