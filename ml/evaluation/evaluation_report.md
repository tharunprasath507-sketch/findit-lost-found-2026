# FindIt AI - Phase 3 Model Testing & Evaluation Report

## 1. Executive Summary
- **Model Architecture**: MobileNetV2 with custom 8-class classification head
- **Unseen Test Set Size**: 24 images (3 per category across all 8 classes)
- **Overall Test Accuracy**: **70.83%** (17 / 24 correct)
- **Macro Precision**: 75.21% | **Weighted Precision**: 75.21%
- **Macro Recall**: 70.83% | **Weighted Recall**: 70.83%
- **Macro F1-Score**: 69.32% | **Weighted F1-Score**: 69.32%

---

## 2. Classification Metrics per Category

| Category | Precision | Recall | F1-Score | Support | Correct / Total |
|:---|:---:|:---:|:---:|:---:|:---:|
| **bags** | 66.7% | 66.7% | 0.6667 | 3 | 2/3 |
| **books** | 50.0% | 66.7% | 0.5714 | 3 | 2/3 |
| **bottles** | 75.0% | 100.0% | 0.8571 | 3 | 3/3 |
| **keys** | 100.0% | 33.3% | 0.5000 | 3 | 1/3 |
| **laptops** | 100.0% | 66.7% | 0.8000 | 3 | 2/3 |
| **mobile_phones** | 50.0% | 33.3% | 0.4000 | 3 | 1/3 |
| **wallets** | 100.0% | 100.0% | 1.0000 | 3 | 3/3 |
| **watches** | 60.0% | 100.0% | 0.7500 | 3 | 3/3 |

---

## 3. Visual Similarity Retrieval Evaluation (Cosine Similarity on 1280-dim Embeddings)

Without self-matching, query images were searched against candidate embeddings:
- **Precision@1**: 41.67%
- **Recall@1**: 20.83%
- **Precision@2**: 39.58%
- **Recall@2**: 39.58%
- **Precision@3**: 31.94%
- **Recall@3**: 47.92%

---

## 4. Overfitting & Generalization Diagnostics
- **Training Accuracy**: 99.11%
- **Validation Accuracy**: 75.00%
- **Unseen Test Accuracy**: 70.83%
- **Generalization Gap (Val - Test)**: **4.17%**
- **Assessment**: Moderate Overfitting (Expected with Small Sample Size)
