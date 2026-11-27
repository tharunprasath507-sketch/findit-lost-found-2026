"""
FindIt AI - Model Verification & Inference Test Script
Verifies that best_model.pth and class_labels.json exist,
loads the trained model independently, and executes sample predictions on test set images.
"""

import os
import sys
import json
import argparse
from PIL import Image

import torch
import torchvision.transforms as transforms

sys.path.insert(0, os.path.dirname(__file__))
from model import FindItClassifier

def load_inference_model(models_dir, device='cpu'):
    """Independently loads model checkpoint and class labels."""
    model_path = os.path.join(models_dir, 'best_model.pth')
    labels_path = os.path.join(models_dir, 'class_labels.json')

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Model file missing: {model_path}")
    if not os.path.exists(labels_path):
        raise FileNotFoundError(f"Class labels file missing: {labels_path}")

    with open(labels_path, 'r', encoding='utf-8') as f:
        labels_data = json.load(f)

    # Note: idx keys in json are strings
    idx_to_class = {int(k): v for k, v in labels_data['idx_to_class'].items()}
    num_classes = labels_data['num_classes']

    model = FindItClassifier(num_classes=num_classes, pretrained=False)
    state_dict = torch.load(model_path, map_location=device)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    return model, idx_to_class

def predict_single_image(model, image_path, idx_to_class, device='cpu'):
    """Runs prediction on a single image and returns top predictions with confidence."""
    mean = [0.5319, 0.4996, 0.4826]
    std = [0.2129, 0.2119, 0.2210]

    transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    with Image.open(image_path) as img:
        img_rgb = img.convert('RGB')
        tensor = transform(img_rgb).unsqueeze(0).to(device)

    with torch.no_grad():
        outputs = model(tensor)
        probs = torch.softmax(outputs, dim=1).squeeze(0)

    top_prob, top_idx = torch.topk(probs, k=min(3, len(idx_to_class)))

    results = []
    for p, idx in zip(top_prob.tolist(), top_idx.tolist()):
        results.append({
            'class': idx_to_class[idx],
            'confidence_percent': round(p * 100, 2)
        })

    return results

def run_verification(models_dir, test_dir, device='cpu'):
    """Runs independent verification and batch testing across all categories."""
    print("=" * 70)
    print("FindIt AI - Independent Model Verification & Testing")
    print(f"Models directory: {models_dir}")
    print(f"Test directory:   {test_dir}")
    print("=" * 70)

    model, idx_to_class = load_inference_model(models_dir, device)
    print(f"[OK] Model loaded successfully from {os.path.join(models_dir, 'best_model.pth')}")
    print(f"[OK] Recognized classes ({len(idx_to_class)}): {list(idx_to_class.values())}")

    if not os.path.exists(test_dir):
        print(f"[WARN] Test directory not found: {test_dir}")
        return

    print("\n--- Running Sample Predictions on Test Set ---")
    correct = 0
    total = 0
    predictions_log = []

    for cat in sorted(os.listdir(test_dir)):
        cat_dir = os.path.join(test_dir, cat)
        if not os.path.isdir(cat_dir):
            continue

        images = [f for f in os.listdir(cat_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))]
        for img_name in images:
            img_path = os.path.join(cat_dir, img_name)
            preds = predict_single_image(model, img_path, idx_to_class, device)
            top_pred = preds[0]['class']
            top_conf = preds[0]['confidence_percent']
            is_match = (top_pred == cat)

            if is_match:
                correct += 1
            total += 1

            status = "MATCH [OK]" if is_match else "MISMATCH [X]"
            print(f"  {status:<14} File: {img_name:<28} True: {cat:<14} Pred: {top_pred:<14} ({top_conf:5.1f}%)")

            predictions_log.append({
                'file': img_name,
                'ground_truth': cat,
                'predicted': top_pred,
                'confidence': top_conf,
                'correct': is_match,
                'top3': preds
            })

    test_accuracy = (correct / total) * 100 if total > 0 else 0.0
    print("-" * 70)
    print(f"Test Evaluation Summary: {correct}/{total} Correct ({test_accuracy:.2f}% Accuracy)")
    print("=" * 70)

    return {
        'total_tested': total,
        'correct': correct,
        'test_accuracy': round(test_accuracy, 2),
        'predictions': predictions_log
    }

def main():
    parser = argparse.ArgumentParser(description="Verify FindIt AI Model.")
    parser.add_argument('--models_dir', default=os.path.join(os.path.dirname(__file__), '..', 'models'))
    parser.add_argument('--test_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'test'))
    args = parser.parse_args()

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    run_verification(os.path.abspath(args.models_dir), os.path.abspath(args.test_dir), device=device)

if __name__ == '__main__':
    main()
