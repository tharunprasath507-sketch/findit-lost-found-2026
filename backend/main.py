"""
FindIt AI - FastAPI High-Performance Backend Service
Provides RESTful APIs for:
- Automatic image categorization (/predict)
- Deep feature embedding extraction (/extract-embedding)
- Visual similarity matching and candidate ranking (/similarity & /similarity-image)
- Two-image direct visual comparison (/compare-images)
- Supported categories taxonomy (/categories)
- Model architecture and performance metrics (/model-info)
- Service health status (/health)
"""

import os
import sys
import json
import logging
from typing import List, Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, File, UploadFile, Form, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from ml_service import FindItMLService
from schemas import (
    PredictionResponse,
    EmbeddingResponse,
    SimilarityRequest,
    SimilarityResponse,
    CategoriesResponse,
    HealthResponse,
    ModelInfoResponse
)

# Logging configuration
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("FindItBackend")

# Allowed MIME types and max payload limits
ALLOWED_MIME_TYPES = {"image/jpeg", "image/png", "image/webp", "image/jpg", "application/octet-stream"}
MAX_FILE_SIZE = 10 * 1024 * 1024  # 10 MB

# Global ML Service instance
ml_service: Optional[FindItMLService] = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initializes ML model on startup."""
    global ml_service
    logger.info("Initializing FindIt AI Model Service...")
    try:
        ml_service = FindItMLService()
        logger.info(f"Model successfully loaded on {ml_service.device}. Ready for requests.")
    except Exception as e:
        logger.error(f"Failed to initialize FindIt ML Service: {e}", exc_info=True)
    yield
    logger.info("FindIt Backend Service shutting down.")

app = FastAPI(
    title="FindIt AI - Smart Lost & Found Vision API",
    description="Transfer Learning & Visual Similarity Backend for Everyday Object Identification and Recovery.",
    version="1.0.0",
    lifespan=lifespan
)

# Enable CORS for Vite frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "*"
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

async def validate_image_file(file: UploadFile) -> bytes:
    """Validates file MIME type, size, and returns read bytes."""
    if file.content_type and file.content_type.lower() not in ALLOWED_MIME_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{file.content_type}'. Supported formats: JPEG, PNG, WEBP."
        )

    content = await file.read()
    if len(content) == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Uploaded file is empty."
        )

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE // (1024*1024)} MB."
        )

    return content

@app.get("/", summary="API Root")
async def root():
    return {
        "service": "FindIt AI Vision Service",
        "status": "operational",
        "version": "1.0.0",
        "endpoints": {
            "health": "/health",
            "categories": "/categories",
            "model_info": "/model-info",
            "predict": "POST /predict",
            "extract_embedding": "POST /extract-embedding",
            "similarity": "POST /similarity",
            "similarity_image": "POST /similarity-image",
            "compare_images": "POST /compare-images",
            "docs": "/docs"
        }
    }

@app.get("/health", response_model=HealthResponse, summary="Service Health & Status")
async def health_check():
    """Checks service and model operational readiness."""
    if ml_service is None or not ml_service.is_loaded:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="ML Model Service is not initialized or still loading."
        )
    return HealthResponse(
        status="healthy",
        model_loaded=ml_service.is_loaded,
        device=str(ml_service.device),
        num_classes=len(ml_service.categories),
        categories=ml_service.categories
    )

@app.get("/categories", response_model=CategoriesResponse, summary="Get Supported Object Categories")
async def get_categories():
    """Returns list of supported item categories and rich metadata."""
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")
    categories_list = ml_service.get_categories()
    return CategoriesResponse(
        count=len(categories_list),
        categories=categories_list
    )

@app.get("/model-info", response_model=ModelInfoResponse, summary="Model Architecture & Verified Performance")
async def get_model_info():
    """Returns model architecture parameters, training stats, and test evaluation metrics."""
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")
    return ml_service.get_model_info()

@app.post("/predict", response_model=PredictionResponse, summary="Classify Object Image")
async def predict_image(file: UploadFile = File(...)):
    """
    Accepts an uploaded image and runs inference through MobileNetV2.
    Returns:
    - predicted_category
    - confidence percentage
    - top-3 probabilities ranking
    - user-friendly category metadata
    """
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")

    image_bytes = await validate_image_file(file)

    try:
        result = ml_service.predict(image_bytes)
        return PredictionResponse(
            success=True,
            predicted_category=result["predicted_category"],
            display_name=result["display_name"],
            confidence=result["confidence"],
            confidence_percent=result["confidence_percent"],
            description=result["description"],
            icon=result["icon"],
            top_predictions=result["top_predictions"]
        )
    except ValueError as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(e))
    except Exception as e:
        logger.error(f"Inference error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=f"Inference failed: {str(e)}")

@app.post("/extract-embedding", response_model=EmbeddingResponse, summary="Extract 1280-dim Visual Embedding")
async def extract_embedding(file: UploadFile = File(...)):
    """
    Extracts L2-normalized 1280-dimensional feature embedding from MobileNetV2.
    Useful for indexing lost and found items in database.
    """
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")

    image_bytes = await validate_image_file(file)

    try:
        emb = ml_service.extract_embedding(image_bytes)
        return EmbeddingResponse(
            success=True,
            dimension=len(emb),
            embedding=emb
        )
    except Exception as e:
        logger.error(f"Embedding extraction error: {e}", exc_info=True)
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail=str(e))

@app.post("/similarity", response_model=SimilarityResponse, summary="Rank Candidates by Visual Similarity")
async def calculate_similarity(payload: SimilarityRequest):
    """
    Ranks a list of candidate items against a 1280-dim query embedding using Cosine Similarity.
    """
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")

    candidate_dicts = [c.model_dump() for c in payload.candidates]
    ranked = ml_service.rank_similar_candidates(
        query_embedding=payload.query_embedding,
        candidates=candidate_dicts,
        top_k=payload.top_k or 5,
        min_match_percent=payload.min_match_percent or 40.0
    )

    return SimilarityResponse(
        total_candidates_evaluated=len(payload.candidates),
        matches=ranked
    )

@app.post("/similarity-image", response_model=SimilarityResponse, summary="Upload Image & Rank Candidates")
async def similarity_from_image(
    file: UploadFile = File(...),
    candidates_json: str = Form(..., description="JSON serialized array of candidate items with embeddings")
):
    """
    Single-call convenience endpoint: uploads query image, extracts embedding,
    and returns ranked matching candidate items.
    """
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")

    image_bytes = await validate_image_file(file)

    try:
        candidates = json.loads(candidates_json)
        if not isinstance(candidates, list):
            raise ValueError("candidates_json must be a JSON array of items.")
    except Exception as e:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=f"Invalid candidates JSON: {str(e)}")

    query_emb = ml_service.extract_embedding(image_bytes)
    ranked = ml_service.rank_similar_candidates(
        query_embedding=query_emb,
        candidates=candidates,
        top_k=5,
        min_match_percent=40.0
    )

    return SimilarityResponse(
        total_candidates_evaluated=len(candidates),
        matches=ranked
    )

@app.post("/compare-images", summary="Direct Visual Similarity Between Two Images")
async def compare_images(
    file1: UploadFile = File(..., description="Query image"),
    file2: UploadFile = File(..., description="Target image to compare")
):
    """
    Compares two images directly: extracts embeddings and computes Cosine Similarity.
    """
    if ml_service is None:
        raise HTTPException(status_code=503, detail="ML Service unavailable")

    bytes1 = await validate_image_file(file1)
    bytes2 = await validate_image_file(file2)

    emb1 = ml_service.extract_embedding(bytes1)
    emb2 = ml_service.extract_embedding(bytes2)

    cos_sim, match_percent = ml_service.cosine_similarity(emb1, emb2)

    return {
        "success": True,
        "cosine_similarity": cos_sim,
        "similarity_percent": match_percent,
        "is_match": match_percent >= 70.0,
        "match_grade": "High Match" if match_percent >= 80.0 else ("Moderate Match" if match_percent >= 60.0 else "Low Match")
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
