# FindIt AI – FastAPI Backend

The machine-learning inference server for the **FindIt @ RIT Smart Lost & Found Portal**.  
Powered by a fine-tuned MobileNetV2 model trained on 8 everyday object categories.

---

## Quick Start

```bash
# From the project root (findit-lost-found/)
backend\start.bat
```

Or run directly:

```bash
"C:\Users\tharu\AppData\Local\Python\pythoncore-3.15-64\python.exe" ^
  -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

The server starts at **http://localhost:8000**  
Interactive API docs: **http://localhost:8000/docs**

---

## Install Dependencies

```bash
pip install -r backend/requirements.txt
```

---

## Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `GET` | `/` | API root – service overview |
| `GET` | `/health` | Service health & model status |
| `GET` | `/categories` | Supported object categories |
| `GET` | `/model-info` | Model architecture & performance metrics |
| `POST` | `/predict` | Classify an uploaded image |
| `POST` | `/extract-embedding` | Extract 1280-dim visual feature embedding |
| `POST` | `/similarity` | Rank candidates by cosine similarity |
| `POST` | `/similarity-image` | Upload image → rank candidates |
| `POST` | `/compare-images` | Direct visual comparison of two images |

---

## Supported Categories

| ID | Display Name |
|----|-------------|
| `bags` | Bags & Backpacks |
| `books` | Books & Notebooks |
| `bottles` | Water Bottles & Flasks |
| `keys` | Keys & Keychains |
| `laptops` | Laptops & Tablets |
| `mobile_phones` | Mobile Phones |
| `wallets` | Wallets & Cardholders |
| `watches` | Watches & Wristbands |

---

## Model Architecture

- **Backbone**: MobileNetV2 (ImageNet pre-trained, fine-tuned)
- **Classifier Head**: `Dropout(0.3) → Linear(1280, 256) → ReLU → Dropout(0.2) → Linear(256, 8)`
- **Input**: 224×224 RGB (letterbox-padded)
- **Embedding**: 1280-dim L2-normalized vector from Global Average Pooling
- **Parameters**: 2,553,864 total

---

## Actual Verified Performance

| Metric | Value |
|--------|-------|
| Test Accuracy | 70.83% (17/24) |
| Macro Precision | 75.21% |
| Macro Recall | 70.83% |
| Macro F1-Score | 69.32% |
| Visual Similarity P@1 | 41.67% |
| Overfitting | Moderate (expected with small dataset) |

> **Note**: All metrics are from real model inference on the held-out test set. No metrics were fabricated.

---

## Running Tests

**Phase 6 End-to-End integration test:**
```bash
"C:\Users\tharu\AppData\Local\Python\pythoncore-3.15-64\python.exe" backend/e2e_test.py
```

**Previous unit tests (direct handler calls):**
```bash
"C:\Users\tharu\AppData\Local\Python\pythoncore-3.15-64\python.exe" backend/test_api.py
```

---

## File Structure

```
backend/
├── main.py          # FastAPI app with all endpoints
├── ml_service.py    # FindItMLService – model loading & inference
├── schemas.py       # Pydantic request/response models
├── e2e_test.py      # Phase 6 end-to-end integration tests
├── test_api.py      # Unit tests (direct handler calls)
├── requirements.txt # Python dependencies
└── start.bat        # One-click Windows startup script
```

---

## CORS

The backend allows requests from `http://localhost:5173` (Vite dev server).  
For production, update the `origins` list in `backend/main.py`.
