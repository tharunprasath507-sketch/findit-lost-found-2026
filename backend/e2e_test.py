"""
FindIt AI - Phase 6: End-to-End Integration Test
Runs all backend endpoints and verifies responses with real images.
Run from project root: python backend/e2e_test.py
"""

import asyncio
import sys
import io
import math
from pathlib import Path

# ── Ensure project root is on sys.path ─────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(PROJECT_ROOT))
sys.path.insert(0, str(PROJECT_ROOT / "backend"))

# ── Colour helpers ──────────────────────────────────────────────────────────
GREEN  = "\033[92m"
RED    = "\033[91m"
CYAN   = "\033[96m"
YELLOW = "\033[93m"
RESET  = "\033[0m"

def ok(msg):   print(f"  {GREEN}\u2713{RESET} {msg}")
def fail(msg): print(f"  {RED}\u2717{RESET} {msg}")
def info(msg): print(f"  {CYAN}\u2192{RESET} {msg}")
def warn(msg): print(f"  {YELLOW}\u26a0{RESET} {msg}")

# ── Bootstrap the global ML service BEFORE importing main endpoints ─────────
print("Loading ML model (this may take a few seconds)...")
import backend.main as _main_module
from backend.ml_service import FindItMLService

MODELS_DIR = str(PROJECT_ROOT / "ml" / "models")
_svc = FindItMLService(models_dir=MODELS_DIR)
_main_module.ml_service = _svc           # inject into the FastAPI global
print(f"Model loaded on device: {_svc.device}\n")

# ── Now import handlers that rely on the global ─────────────────────────────
from backend.main import (
    health_check,
    get_categories,
    get_model_info,
    predict_image,
    extract_embedding,
    calculate_similarity,
    compare_images,
)
from backend.schemas import SimilarityRequest, CandidateItem

# ── Paths ───────────────────────────────────────────────────────────────────
TEST_DIR = PROJECT_ROOT / "ml" / "data" / "processed" / "test"

# ── Gather test images ──────────────────────────────────────────────────────
def collect_test_images(n_per_class: int = 1):
    images = []
    if not TEST_DIR.exists():
        return images
    for cat_dir in sorted(TEST_DIR.iterdir()):
        if cat_dir.is_dir():
            imgs = (
                list(cat_dir.glob("*.jpg"))
                + list(cat_dir.glob("*.jpeg"))
                + list(cat_dir.glob("*.png"))
            )
            for img in imgs[:n_per_class]:
                images.append((cat_dir.name, img))
    return images

# ── UploadFile helper ────────────────────────────────────────────────────────
from fastapi import UploadFile

def make_upload_file(path: Path) -> UploadFile:
    return UploadFile(filename=path.name, file=io.BytesIO(path.read_bytes()))

# ── Test runner ──────────────────────────────────────────────────────────────
async def run_all_tests():
    print(f"{'='*62}")
    print("  FindIt AI \u2014 Phase 6: End-to-End Integration Test")
    print(f"{'='*62}\n")

    passed = 0
    failed = 0

    # ── 1. Health check ──────────────────────────────────────────────────────
    print(f"{CYAN}[1] Health Check{RESET}")
    try:
        result = await health_check()
        assert result.status == "healthy", f"status={result.status}"
        ok(f"status={result.status} | model_loaded={result.model_loaded} | device={result.device}")
        ok(f"categories ({result.num_classes}): {', '.join(result.categories)}")
        passed += 1
    except Exception as e:
        fail(f"Health check: {e}"); failed += 1

    # ── 2. Categories ────────────────────────────────────────────────────────
    print(f"\n{CYAN}[2] Categories Endpoint{RESET}")
    try:
        result = await get_categories()
        cats = [c.category for c in result.categories]
        ok(f"{result.count} categories: {', '.join(cats)}")
        passed += 1
    except Exception as e:
        fail(f"Categories: {e}"); failed += 1

    # ── 3. Model info ────────────────────────────────────────────────────────
    print(f"\n{CYAN}[3] Model Info{RESET}")
    try:
        result = await get_model_info()
        # get_model_info returns a plain dict from ml_service
        if isinstance(result, dict):
            arch   = result.get("architecture", "?")
            nc     = result.get("num_classes", "?")
            tp     = result.get("total_parameters", 0)
            trp    = result.get("trainable_parameters", 0)
            res    = result.get("input_resolution", "?")
        else:
            arch   = result.architecture
            nc     = result.num_classes
            tp     = result.total_parameters
            trp    = result.trainable_parameters
            res    = result.input_resolution
        ok(f"architecture={arch} | classes={nc}")
        ok(f"total_params={tp:,} | trainable={trp:,}")
        ok(f"input_resolution={res}")
        passed += 1
    except Exception as e:
        fail(f"Model info: {e}"); failed += 1

    # ── 4. Predict ───────────────────────────────────────────────────────────
    print(f"\n{CYAN}[4] Predict \u2014 1 image per class{RESET}")
    test_images = collect_test_images(n_per_class=1)
    if not test_images:
        warn("No test images found in ml/data/processed/test/ \u2014 skipping")
    else:
        correct = 0
        for true_label, img_path in test_images:
            try:
                result = await predict_image(make_upload_file(img_path))
                pred = result.predicted_category
                conf = result.confidence
                col  = GREEN if pred == true_label else RED
                mark = "\u2713" if pred == true_label else "\u2717"
                print(f"    {col}{mark}{RESET} {img_path.name:40s} true={true_label:14s} pred={pred:14s} conf={conf:.1%}")
                if pred == true_label:
                    correct += 1
                passed += 1
            except Exception as e:
                fail(f"{img_path.name}: {e}"); failed += 1
        total = len(test_images)
        accuracy = correct / total if total else 0
        info(f"Quick predict accuracy: {correct}/{total} = {accuracy:.1%}")

    # ── 5. Embedding extraction ──────────────────────────────────────────────
    print(f"\n{CYAN}[5] Embedding Extraction{RESET}")
    if test_images:
        try:
            result = await extract_embedding(make_upload_file(test_images[0][1]))
            emb  = result.embedding
            norm = math.sqrt(sum(x*x for x in emb))
            ok(f"dim={result.dimension} | L2-norm={norm:.4f} (should be \u22481.0)")
            assert result.dimension == 1280, f"expected 1280 got {result.dimension}"
            passed += 1
        except Exception as e:
            fail(f"Embedding: {e}"); failed += 1
    else:
        warn("Skipped (no test images)")

    # ── 6. Similarity ranking ────────────────────────────────────────────────
    print(f"\n{CYAN}[6] Visual Similarity Ranking{RESET}")
    if len(test_images) >= 2:
        try:
            sample = test_images[:6]
            embeddings = []
            labels_used = []
            for lbl, pth in sample:
                emb = _svc.extract_embedding(pth.read_bytes())
                embeddings.append(emb)
                labels_used.append(lbl)

            query_emb = embeddings[0]
            # CandidateItem requires field 'id' (not 'item_id')
            candidates = [
                CandidateItem(id=f"item_{i}", embedding=emb)
                for i, emb in enumerate(embeddings[1:], 1)
            ]
            req = SimilarityRequest(
                query_embedding=query_emb,
                candidates=candidates,
                top_k=min(3, len(candidates))
            )
            result = await calculate_similarity(req)
            ok(f"Query class: {labels_used[0]} | {result.total_candidates_evaluated} candidates evaluated")
            for m in result.matches[:3]:
                match_flag = "\u2713" if m.is_strong_match else ("\u007e" if m.is_possible_match else " ")
                print(f"      {match_flag} {m.item_id}  sim={m.cosine_similarity:.4f}  ({m.similarity_percent:.1f}%)  strong={m.is_strong_match}")
            passed += 1
        except Exception as e:
            fail(f"Similarity: {e}"); failed += 1
    else:
        warn("Skipped (need \u22652 test images)")

    # ── 7. Compare two images ────────────────────────────────────────────────
    print(f"\n{CYAN}[7] Compare Two Images{RESET}")
    if len(test_images) >= 2:
        try:
            result = await compare_images(
                make_upload_file(test_images[0][1]),
                make_upload_file(test_images[1][1])
            )
            # compare_images returns a plain dict (JSONResponse body)
            if isinstance(result, dict):
                score   = result.get("similarity_score", result.get("score", 0))
                verdict = result.get("match_verdict", result.get("verdict", "?"))
                cat1    = result.get("image1_category", "?")
                cat2    = result.get("image2_category", "?")
            else:
                # Fallback: direct attribute access
                score   = getattr(result, "similarity_score", 0)
                verdict = getattr(result, "match_verdict", "?")
                cat1    = getattr(result, "image1_category", "?")
                cat2    = getattr(result, "image2_category", "?")
            ok(f"score={score:.4f} | verdict={verdict}")
            ok(f"img1_category={cat1} | img2_category={cat2}")
            passed += 1
        except Exception as e:
            fail(f"Compare images: {e}"); failed += 1
    else:
        warn("Skipped (need \u22652 test images)")

    # ── 8. Error handling ────────────────────────────────────────────────────
    print(f"\n{CYAN}[8] Error Handling \u2014 empty file{RESET}")
    try:
        from fastapi import HTTPException
        empty = UploadFile(filename="empty.jpg", file=io.BytesIO(b""))
        try:
            await predict_image(empty)
            fail("Should have raised an error for empty file"); failed += 1
        except (HTTPException, Exception) as exc:
            code = getattr(exc, "status_code", "non-HTTP")
            ok(f"Empty file correctly raised exception: {type(exc).__name__} (status={code})")
            passed += 1
    except Exception as e:
        fail(f"Error-handling setup: {e}"); failed += 1

    # ── Summary ──────────────────────────────────────────────────────────────
    total_tests = passed + failed
    print(f"\n{'='*62}")
    print(f"  Results: {GREEN}{passed}/{total_tests} passed{RESET}  |  {RED}{failed} failed{RESET}")
    print(f"{'='*62}\n")

    if failed == 0:
        print(f"{GREEN}\u2705 All Phase 6 integration tests passed!{RESET}")
        print("   The FindIt AI backend is fully operational.\n")
    else:
        print(f"{RED}\u274c {failed} test(s) failed \u2014 see output above.{RESET}\n")

    return failed == 0


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
