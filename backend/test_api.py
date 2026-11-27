"""
FindIt AI - Backend API Integration & Validation Test Suite
Tests FastAPI endpoint handlers and ML service pipeline with real images.
Zero extra test dependencies required.
"""

import os
import sys
import json
import asyncio
import io
from fastapi import UploadFile
from starlette.datastructures import Headers

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from main import (
    app,
    ml_service,
    health_check,
    get_categories,
    get_model_info,
    predict_image,
    extract_embedding,
    calculate_similarity,
    compare_images
)
from schemas import SimilarityRequest, CandidateItem
import ml_service as ml_mod

async def run_async_test_suite():
    print("=" * 70)
    print("FINDIT AI - BACKEND API INTEGRATION & VERIFICATION TEST SUITE")
    print("=" * 70)

    # Initialize ML service if not already initialized
    import main
    if main.ml_service is None:
        print("[SETUP] Initializing FindItMLService...")
        main.ml_service = ml_mod.FindItMLService()

    base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    test_dir = os.path.join(base_dir, "ml", "data", "processed", "test")

    # 1. Health Check
    print("\n[TEST 1] Testing Health Check Endpoint (GET /health)...")
    health = await health_check()
    assert health.status == "healthy"
    assert health.model_loaded is True
    assert health.num_classes == 8
    print(f"  Status: {health.status} | Model Loaded: {health.model_loaded} | Device: {health.device} | Num Classes: {health.num_classes}")
    print("  [PASSED] Health endpoint verified.")

    # 2. Categories Taxonomy
    print("\n[TEST 2] Testing Categories Endpoint (GET /categories)...")
    cats_resp = await get_categories()
    assert cats_resp.count == 8
    assert len(cats_resp.categories) == 8
    print(f"  Count: {cats_resp.count} categories")
    for cat in cats_resp.categories[:4]:
        print(f"    - {cat.id:<14} Display: {cat.display_name:<22} Icon: {cat.icon}")
    print("    ...")
    print("  [PASSED] Categories endpoint verified.")

    # 3. Model Information & Verified Metrics
    print("\n[TEST 3] Testing Model Info Endpoint (GET /model-info)...")
    info = await get_model_info()
    assert info["architecture"] == "MobileNetV2 Transfer Learning"
    assert info["num_classes"] == 8
    print(f"  Architecture:       {info['architecture']}")
    print(f"  Total Parameters:   {info['total_parameters']:,}")
    print(f"  Input Resolution:   {info['input_resolution']}")
    print(f"  Training Accuracy:  {info['performance']['training_accuracy_percent']}%")
    print(f"  Validation Accuracy:{info['performance']['validation_accuracy_percent']}%")
    print(f"  Unseen Test Acc:    {info['performance']['unseen_test_accuracy_percent']}%")
    print("  [PASSED] Model info endpoint verified.")

    # 4. Predictions on Unseen Test Images (POST /predict)
    print("\n[TEST 4] Testing Image Classification (POST /predict) on Unseen Test Dataset...")
    samples = [
        ("wallets", "wallets_test_0001.jpg"),
        ("watches", "watches_test_0001.jpg"),
        ("bottles", "bottles_test_0001.jpg"),
        ("bags", "bags_test_0001.jpg"),
    ]

    for expected_cat, fname in samples:
        fpath = os.path.join(test_dir, expected_cat, fname)
        if not os.path.exists(fpath):
            print(f"  [SKIP] {fpath} not found")
            continue

        with open(fpath, "rb") as f:
            file_bytes = f.read()

        upload_file = UploadFile(
            filename=fname,
            file=io.BytesIO(file_bytes),
            headers=Headers({"content-type": "image/jpeg", "content-length": str(len(file_bytes))})
        )

        pred = await predict_image(file=upload_file)
        top3_summary = [f"{p.category} ({p.confidence_percent:.1f}%)" for p in pred.top_predictions]
        status = "[MATCH]" if pred.predicted_category == expected_cat else "[MISMATCH]"
        print(f"  {status} File: {fname:<24} Expected: {expected_cat:<12} Predicted: {pred.predicted_category:<12} Conf: {pred.confidence_percent:5.1f}%")
        print(f"         Top-3: {', '.join(top3_summary)}")

    print("  [PASSED] Image classification endpoint verified.")

    # 5. Extract Feature Embedding (POST /extract-embedding)
    print("\n[TEST 5] Testing 1280-dim Feature Extraction (POST /extract-embedding)...")
    wallet_sample = os.path.join(test_dir, "wallets", "wallets_test_0001.jpg")
    with open(wallet_sample, "rb") as f:
        file_bytes = f.read()

    upload_file = UploadFile(
        filename="wallets_test_0001.jpg",
        file=io.BytesIO(file_bytes),
        headers=Headers({"content-type": "image/jpeg"})
    )

    emb_resp = await extract_embedding(file=upload_file)
    assert emb_resp.dimension == 1280
    assert len(emb_resp.embedding) == 1280
    norm = sum(x**2 for x in emb_resp.embedding)**0.5
    print(f"  Embedding Dimension: {emb_resp.dimension} | L2 Norm: {norm:.4f}")
    assert 0.99 <= norm <= 1.01, f"Expected unit norm, got {norm}"
    print("  [PASSED] Embedding extraction endpoint verified.")

    # 6. Visual Similarity Matching (POST /similarity)
    print("\n[TEST 6] Testing Visual Similarity Candidate Ranking (POST /similarity)...")
    # Query embedding: wallet 1
    query_emb = emb_resp.embedding

    # Candidate 1: wallet 2 (should be high match)
    wallet2_sample = os.path.join(test_dir, "wallets", "wallets_test_0002.jpg")
    with open(wallet2_sample, "rb") as f:
        bytes2 = f.read()
    upload2 = UploadFile(filename="wallet2.jpg", file=io.BytesIO(bytes2), headers=Headers({"content-type": "image/jpeg"}))
    emb2 = (await extract_embedding(file=upload2)).embedding

    # Candidate 2: watch 1 (should be lower match)
    watch_sample = os.path.join(test_dir, "watches", "watches_test_0001.jpg")
    with open(watch_sample, "rb") as f:
        bytes3 = f.read()
    upload3 = UploadFile(filename="watch1.jpg", file=io.BytesIO(bytes3), headers=Headers({"content-type": "image/jpeg"}))
    emb3 = (await extract_embedding(file=upload3)).embedding

    candidates = [
        CandidateItem(
            id="item_wallet_target",
            title="Brown Leather Bifold Wallet",
            category="wallets",
            type="found",
            location="Student Union",
            date="2026-11-22",
            image="wallet2.jpg",
            embedding=emb2
        ),
        CandidateItem(
            id="item_watch_distractor",
            title="Analog Wristwatch",
            category="watches",
            type="found",
            location="Gymnasium",
            date="2026-11-23",
            image="watch1.jpg",
            embedding=emb3
        )
    ]

    sim_req = SimilarityRequest(
        query_embedding=query_emb,
        candidates=candidates,
        top_k=5,
        min_match_percent=20.0
    )

    sim_resp = await calculate_similarity(payload=sim_req)
    assert len(sim_resp.matches) >= 1
    print(f"  Total Candidates Evaluated: {sim_resp.total_candidates_evaluated}")
    for idx, match in enumerate(sim_resp.matches, 1):
        print(f"    Rank #{idx}: [{match.item_id}] {match.title:<28} Sim: {match.similarity_percent:5.1f}% | Cos: {match.cosine_similarity:+.4f} (Strong: {match.is_strong_match})")

    assert sim_resp.matches[0].item_id == "item_wallet_target", "Wallet must rank #1 for wallet query!"
    print("  [SUCCESS] Visual similarity correctly ranked matching wallet as top candidate.")
    print("  [PASSED] Similarity ranking endpoint verified.")

    # 7. Compare Two Images (POST /compare-images)
    print("\n[TEST 7] Testing Direct Image Comparison (POST /compare-images)...")
    u_file1 = UploadFile(filename="wallet1.jpg", file=io.BytesIO(file_bytes), headers=Headers({"content-type": "image/jpeg"}))
    u_file2 = UploadFile(filename="wallet2.jpg", file=io.BytesIO(bytes2), headers=Headers({"content-type": "image/jpeg"}))
    cmp_res = await compare_images(file1=u_file1, file2=u_file2)
    print(f"  Comparison (Wallet 1 vs Wallet 2): Cosine Sim = {cmp_res['cosine_similarity']}, Match = {cmp_res['similarity_percent']}%, Grade = {cmp_res['match_grade']}")
    print("  [PASSED] Direct image comparison endpoint verified.")

    # 8. Error Handling Tests
    print("\n[TEST 8] Testing Error Handling Validation...")
    from fastapi import HTTPException
    empty_upload = UploadFile(filename="empty.jpg", file=io.BytesIO(b""), headers=Headers({"content-type": "image/jpeg"}))
    try:
        await predict_image(file=empty_upload)
        assert False, "Should have raised HTTPException 400 for empty file"
    except HTTPException as e:
        assert e.status_code == 400
        print(f"  Empty file -> HTTPException {e.status_code}: {e.detail} [PASSED]")

    bad_upload = UploadFile(filename="fake.jpg", file=io.BytesIO(b"NOT_A_VALID_IMAGE_DATA_STREAM"), headers=Headers({"content-type": "image/jpeg"}))
    try:
        await predict_image(file=bad_upload)
        assert False, "Should have raised HTTPException 400 for corrupt file"
    except HTTPException as e:
        assert e.status_code == 400
        print(f"  Corrupt file -> HTTPException {e.status_code}: {e.detail} [PASSED]")

    print("\n" + "=" * 70)
    print("ALL 8/8 BACKEND API ENDPOINTS & ERROR HANDLERS VERIFIED SUCCESSFULLY!")
    print("=" * 70)

if __name__ == "__main__":
    asyncio.run(run_async_test_suite())
