/**
 * FindIt AI - Frontend AI Vision Service
 * Communicates with the FastAPI MobileNetV2 backend service.
 */

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';

/**
 * Checks backend health and model load state.
 */
export async function checkBackendHealth() {
  try {
    const res = await fetch(`${API_BASE_URL}/health`, { method: 'GET' });
    if (!res.ok) return { healthy: false, error: `HTTP ${res.status}` };
    const data = await res.json();
    return { healthy: true, data };
  } catch (err) {
    return { healthy: false, error: err.message };
  }
}

/**
 * Fetches supported categories taxonomy from backend.
 */
export async function fetchAiCategories() {
  try {
    const res = await fetch(`${API_BASE_URL}/categories`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Could not fetch AI categories from backend:', err);
    return null;
  }
}

/**
 * Fetches model architecture and verified training/test metrics.
 */
export async function fetchModelInfo() {
  try {
    const res = await fetch(`${API_BASE_URL}/model-info`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    console.warn('Could not fetch model info:', err);
    return null;
  }
}

/**
 * Sends image file/blob to /predict for category classification.
 * Returns predicted category, confidence, and top-3 probabilities.
 */
export async function predictImageCategory(fileOrBlob) {
  try {
    const formData = new FormData();
    const filename = fileOrBlob.name || 'image.jpg';
    formData.append('file', fileOrBlob, filename);

    const res = await fetch(`${API_BASE_URL}/predict`, {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) {
      const errJson = await res.json().catch(() => ({}));
      throw new Error(errJson.detail || `Prediction failed with status ${res.status}`);
    }

    const data = await res.json();
    return { success: true, ...data };
  } catch (err) {
    console.error('AI Prediction error:', err);
    return { success: false, error: err.message };
  }
}

/**
 * Extracts 1280-dimensional feature embedding vector from MobileNetV2.
 */
export async function extractImageEmbedding(fileOrBlob) {
  try {
    const formData = new FormData();
    const filename = fileOrBlob.name || 'image.jpg';
    formData.append('file', fileOrBlob, filename);

    const res = await fetch(`${API_BASE_URL}/extract-embedding`, {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return { success: true, embedding: data.embedding };
  } catch (err) {
    console.warn('Embedding extraction error:', err);
    return { success: false, error: err.message };
  }
}

/**
 * Ranks candidate items against a query embedding using Cosine Similarity.
 */
export async function rankCandidatesBySimilarity(queryEmbedding, candidates, topK = 6) {
  try {
    const validCandidates = candidates.filter(
      c => Array.isArray(c.embedding) && c.embedding.length === 1280
    );

    if (validCandidates.length === 0) {
      return { success: true, matches: [] };
    }

    const payload = {
      query_embedding: queryEmbedding,
      candidates: validCandidates.map(c => ({
        id: c.id,
        title: c.title || 'Item',
        category: c.category || 'general',
        type: c.type || 'lost',
        location: c.location || '',
        date: c.date || '',
        image: c.image || '',
        embedding: c.embedding,
      })),
      top_k: topK,
      min_match_percent: 25.0,
    };

    const res = await fetch(`${API_BASE_URL}/similarity`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    const data = await res.json();
    return { success: true, matches: data.matches };
  } catch (err) {
    console.warn('Similarity ranking error:', err);
    return { success: false, error: err.message, matches: [] };
  }
}

/**
 * Single-step Visual Search: Uploads query image, compares against candidate items with embeddings.
 */
export async function searchByImage(imageFile, candidates) {
  try {
    // 1. Extract embedding from image
    const embResult = await extractImageEmbedding(imageFile);
    if (!embResult.success || !embResult.embedding) {
      throw new Error(embResult.error || 'Failed to extract image features.');
    }

    // 2. Rank candidates
    const simResult = await rankCandidatesBySimilarity(embResult.embedding, candidates);
    return {
      success: true,
      queryEmbedding: embResult.embedding,
      matches: simResult.matches || [],
    };
  } catch (err) {
    return { success: false, error: err.message, matches: [] };
  }
}

/**
 * Compares two images directly: returns cosine similarity and match percentage.
 */
export async function compareTwoImages(file1, file2) {
  try {
    const formData = new FormData();
    formData.append('file1', file1, file1.name || 'image1.jpg');
    formData.append('file2', file2, file2.name || 'image2.jpg');

    const res = await fetch(`${API_BASE_URL}/compare-images`, {
      method: 'POST',
      body: formData,
    });

    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (err) {
    return { success: false, error: err.message };
  }
}
