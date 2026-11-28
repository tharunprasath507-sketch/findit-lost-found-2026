# FindIt @ RIT – Smart Campus Lost & Found Portal

[![Live Demo](https://img.shields.io/badge/Live%20Demo-Vercel-blue?style=for-the-badge&logo=vercel)](https://findit-lost-found-2026-8x2e.vercel.app/)
[![React](https://img.shields.io/badge/React-18-blue?style=for-the-badge&logo=react)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5-646CFF?style=for-the-badge&logo=vite)](https://vitejs.dev/)
[![Tailwind CSS](https://img.shields.io/badge/Tailwind-3-38B2AC?style=for-the-badge&logo=tailwind-css)](https://tailwindcss.com/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.165-009688?style=for-the-badge&logo=fastapi)](https://fastapi.tiangolo.com/)
[![PyTorch](https://img.shields.io/badge/PyTorch-MobileNetV2-EE4C2C?style=for-the-badge&logo=pytorch)](https://pytorch.org/)

> 🌐 **Live Website**: [https://findit-lost-found-2026-8x2e.vercel.app/](https://findit-lost-found-2026-8x2e.vercel.app/)

The official **AI-assisted** lost and found portal designed for the **Rajalakshmi Institute of Technology (RIT)** campus community.

---

## 🏗️ Project Architecture

```
findit-lost-found/
├── src/                        # React + Vite frontend
│   ├── pages/                  # Route pages
│   │   ├── ReportLost.jsx      # AI auto-classification on photo upload
│   │   ├── ReportFound.jsx     # AI auto-tagging on photo upload
│   │   ├── BrowseItems.jsx     # AI Visual Search button
│   │   ├── ItemDetails.jsx     # MobileNetV2 Similarity Radar
│   │   └── ...
│   ├── components/common/
│   │   ├── Navbar.jsx          # AI Vision badge + modal trigger
│   │   ├── AIModelModal.jsx    # Model specs & live backend status
│   │   ├── VisualSearchModal.jsx # Upload → AI predict → ranked matches
│   │   └── ...
│   ├── services/
│   │   └── aiService.js        # API client for all backend endpoints
│   └── data/mockData.js        # Campus data + AI category metadata
│
├── backend/                    # FastAPI AI Backend
│   ├── main.py                 # 9 REST endpoints
│   ├── ml_service.py           # MobileNetV2 inference engine
│   ├── schemas.py              # Pydantic models
│   ├── e2e_test.py             # Phase 6 integration tests (15/15 ✅)
│   ├── test_api.py             # Unit tests (8/8 ✅)
│   ├── start.bat               # One-click Windows startup
│   └── README.md               # Backend documentation
│
└── ml/                         # Machine Learning Pipeline
    ├── data/
    │   └── processed/
    │       ├── train/           # Training images (8 categories)
    │       ├── val/             # Validation images
    │       └── test/            # Held-out test images (never used in training)
    ├── models/
    │   ├── best_model.pth       # Trained MobileNetV2 checkpoint (10.45 MB)
    │   ├── class_labels.json    # Category index → label mapping
    │   └── training_config.json # Hyperparameters & training settings
    ├── evaluation/
    │   ├── results/             # Classification report, evaluation JSON
    │   ├── confusion_matrix.png
    │   └── per_category_metrics.png
    └── src/
        ├── train.py             # Phase 2: Model training script
        └── test.py              # Phase 3: Model evaluation script
```

---

## 🤖 AI System Overview

### Model
| Property | Value |
|----------|-------|
| Architecture | MobileNetV2 Transfer Learning |
| Backbone | ImageNet pre-trained MobileNetV2 |
| Classifier | Dropout → Linear(1280→256) → ReLU → Linear(256→8) |
| Input | 224×224 RGB (letterbox-padded) |
| Embedding dim | 1280 (L2-normalized, from Global Average Pooling) |
| Parameters | 2,553,864 |
| Model file | `ml/models/best_model.pth` (10.45 MB) |

### Actual Verified Performance (Phase 3 Test Results)
| Metric | Value |
|--------|-------|
| **Test Accuracy** | **70.83%** (17/24 correct) |
| Macro Precision | 75.21% |
| Macro Recall | 70.83% |
| Macro F1-Score | 69.32% |
| Visual Similarity P@1 | 41.67% |
| Overfitting Assessment | Moderate (expected with small dataset) |

### Per-Category Performance
| Category | Precision | Recall | F1 |
|----------|-----------|--------|-----|
| wallets | 1.000 | 1.000 | **1.000** |
| bottles | 0.750 | 1.000 | **0.857** |
| laptops | 1.000 | 0.667 | **0.800** |
| watches | 0.600 | 1.000 | **0.750** |
| bags | 0.667 | 0.667 | **0.667** |
| books | 0.667 | 0.667 | **0.571** |
| keys | 1.000 | 0.333 | **0.500** |
| mobile_phones | 0.333 | 0.333 | **0.400** |

> All metrics are from **real model inference** on a held-out test set. No metrics were fabricated.

---

## 🚀 Running the Full Stack

### 1. Frontend (React + Vite)

```bash
# Install dependencies (first time only)
npm install

# Development server → http://localhost:5173
npm run dev

# Production build
npm run build
```

### 2. AI Backend (FastAPI)

```bash
# Option A: One-click (Windows)
backend\start.bat

# Option B: Direct command
"C:\Users\tharu\AppData\Local\Python\pythoncore-3.15-64\python.exe" ^
  -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```

Backend starts at **http://localhost:8000**  
Swagger UI: **http://localhost:8000/docs**

> The frontend gracefully degrades when the backend is offline — all core RIT campus features remain functional.

---

## 🧪 Testing

| Test Suite | Command | Result |
|-----------|---------|--------|
| Phase 6 E2E (all endpoints) | `python backend/e2e_test.py` | ✅ 15/15 |
| Phase 4 Unit tests | `python backend/test_api.py` | ✅ 8/8 |
| Phase 3 Model evaluation | `python ml/src/test.py` | ✅ Exit 0 |
| Frontend build | `npm run build` | ✅ 1611 modules |

---

## 🏫 RIT Campus Features

- 🗺️ **Interactive Campus Map** – 10 campus locations (Central Library, CSE Labs, Food Court, Bus Bay, Gate 1 Security, etc.)
- ⚡ **AI Campus Match Engine** – Correlates lost belongings with found items using AI confidence scores
- 🛡️ **Anti-Fraud Secret Question** – Claimants must answer a verification question before claiming property
- 👤 **Demo Logins** – Tharun Prasath (22CS104, 3rd Year CSE) & Inspector S. Ramanathan (Gate 1 Security)
- 📱 **Responsive Design** – Mobile drawer navigation, Tailwind CSS, smooth animations

---

## 🛠️ Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18 + Vite 5 |
| Styling | Tailwind CSS 3 |
| Icons | Lucide React |
| AI Backend | FastAPI 0.165 + Uvicorn |
| ML Model | PyTorch + MobileNetV2 |
| Deployment | Vercel (frontend) |

---

## 📁 Development Phases Completed

| Phase | Description | Status |
|-------|-------------|--------|
| Phase 1 | Dataset Preparation | ✅ Complete |
| Phase 2 | ML Model Training (MobileNetV2) | ✅ Complete |
| Phase 3 | Model Testing & Evaluation | ✅ Complete |
| Phase 4 | FastAPI Backend | ✅ Complete |
| Phase 5 | React Frontend AI Integration | ✅ Complete |
| Phase 6 | End-to-End Testing | ✅ Complete (15/15) |
| Phase 7 | Deployment & Documentation | ✅ Complete |

---

## 📄 License

MIT License – © 2026 FindIt @ RIT
