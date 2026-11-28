"""
FindIt AI - Backend API Schemas (Pydantic models)
Provides type annotations, data validation, and OpenAPI documentation schemas.
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field

class PredictionTopItem(BaseModel):
    category: str
    display_name: str
    confidence: float
    confidence_percent: float
    icon: str

class PredictionResponse(BaseModel):
    success: bool = True
    predicted_category: str
    display_name: str
    confidence: float
    confidence_percent: float
    description: str
    icon: str
    top_predictions: List[PredictionTopItem]

class EmbeddingResponse(BaseModel):
    success: bool = True
    dimension: int = 1280
    embedding: List[float]

class CandidateItem(BaseModel):
    id: str
    title: Optional[str] = "Item"
    category: Optional[str] = "general"
    type: Optional[str] = "lost"
    location: Optional[str] = ""
    date: Optional[str] = ""
    image: Optional[str] = ""
    embedding: List[float]

class SimilarityRequest(BaseModel):
    query_embedding: List[float] = Field(..., description="1280-dim query vector")
    candidates: List[CandidateItem] = Field(..., description="List of candidate items with embeddings")
    top_k: Optional[int] = Field(default=5, ge=1, le=20)
    min_match_percent: Optional[float] = Field(default=40.0, ge=0.0, le=100.0)

class RankedMatch(BaseModel):
    item_id: str
    title: str
    category: str
    type: str
    location: str
    date: str
    image: str
    cosine_similarity: float
    similarity_percent: float
    is_strong_match: bool
    is_possible_match: bool

class SimilarityResponse(BaseModel):
    success: bool = True
    total_candidates_evaluated: int
    matches: List[RankedMatch]

class CategoryMetadata(BaseModel):
    id: str
    category: str
    display_name: str
    description: str
    icon: str
    keywords: List[str]

class CategoriesResponse(BaseModel):
    success: bool = True
    count: int
    categories: List[CategoryMetadata]

class HealthResponse(BaseModel):
    status: str
    service: str = "FindIt AI Vision Service"
    version: str = "1.0.0"
    model_loaded: bool
    device: str
    num_classes: int
    categories: List[str]

class ModelInfoResponse(BaseModel):
    model_name: str
    architecture: str
    device: str
    input_resolution: str
    total_parameters: int
    trainable_parameters: int
    num_classes: int
    categories: List[str]
    performance: Dict[str, Any]
    visual_similarity_retrieval: Dict[str, Any]
    generalization_diagnostics: Dict[str, Any]
