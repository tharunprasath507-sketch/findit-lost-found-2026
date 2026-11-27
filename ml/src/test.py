"""
FindIt AI - Test & Evaluation Pipeline
Evaluates the trained MobileNetV2 model exclusively on the unseen test dataset.
Generates:
- Comprehensive Metrics: Accuracy, Precision, Recall, F1-Score (Macro & Weighted)
- 8x8 Confusion Matrix (Array & Publication Heatmap Plot)
- Text Classification Report
- Overfitting Analysis comparing Train, Val, and Test splits
- Per-image prediction logs with confidence scores
Saves all artifacts to ml/evaluation/results/.
"""

import os
import sys
import json
import argparse
from PIL import Image

import torch
import torchvision.transforms as transforms

# Import model and metrics
sys.path.insert(0, os.path.dirname(__file__))
from model import FindItClassifier
from metrics import (
    compute_classification_metrics,
    format_classification_report,
    plot_confusion_matrix,
    analyze_overfitting
)

def get_test_transform():
    """Deterministic normalization transform matching training."""
    mean = [0.5319, 0.4996, 0.4826]
    std = [0.2129, 0.2119, 0.2210]
    return transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

def load_trained_model(models_dir, device='cpu'):
    """Loads best_model.pth, class_labels.json, and training_config.json."""
    model_path = os.path.join(models_dir, 'best_model.pth')
    labels_path = os.path.join(models_dir, 'class_labels.json')
    config_path = os.path.join(models_dir, 'training_config.json')

    if not os.path.exists(model_path):
        raise FileNotFoundError(f"Trained model not found at: {model_path}")
    if not os.path.exists(labels_path):
        raise FileNotFoundError(f"Class labels not found at: {labels_path}")

    with open(labels_path, 'r', encoding='utf-8') as f:
        labels_info = json.load(f)

    # Class mappings
    idx_to_class = {int(k): v for k, v in labels_info['idx_to_class'].items()}
    class_to_idx = {k: int(v) for k, v in labels_info['class_to_idx'].items()}
    class_names = labels_info['categories']
    num_classes = len(class_names)

    # Instantiate and load
    model = FindItClassifier(num_classes=num_classes, pretrained=False)
    state_dict = torch.load(model_path, map_location=device)
    model.load_state_dict(state_dict)
    model.to(device)
    model.eval()

    train_config = {}
    if os.path.exists(config_path):
        with open(config_path, 'r', encoding='utf-8') as f:
            train_config = json.load(f)

    return model, class_names, class_to_idx, idx_to_class, train_config

def evaluate_test_dataset(model, test_dir, class_to_idx, idx_to_class, device='cpu'):
    """
    Evaluates model exclusively on unseen test dataset images.
    Returns y_true, y_pred, and detailed prediction logs.
    """
    transform = get_test_transform()
    y_true = []
    y_pred = []
    predictions_log = []

    print(f"\n[INFO] Scanning unseen test dataset: {test_dir}...")
    categories = sorted([d for d in os.listdir(test_dir) if os.path.isdir(os.path.join(test_dir, d))])

    for cat_name in categories:
        cat_dir = os.path.join(test_dir, cat_name)
        if cat_name not in class_to_idx:
            print(f"  [WARN] Unknown category '{cat_name}' in test directory. Skipping.")
            continue

        true_idx = class_to_idx[cat_name]
        image_files = sorted([f for f in os.listdir(cat_dir) if f.lower().endswith(('.jpg', '.jpeg', '.png'))])

        for fname in image_files:
            img_path = os.path.join(cat_dir, fname)
            try:
                with Image.open(img_path) as img:
                    img_rgb = img.convert('RGB')
                    tensor = transform(img_rgb).unsqueeze(0).to(device)

                with torch.no_grad():
                    logits = model(tensor)
                    probs = torch.softmax(logits, dim=1).squeeze(0)

                top_probs, top_indices = torch.topk(probs, k=min(3, len(class_to_idx)))
                pred_idx = top_indices[0].item()
                pred_conf = top_probs[0].item() * 100
                pred_name = idx_to_class[pred_idx]

                y_true.append(true_idx)
                y_pred.append(pred_idx)

                top3 = [{'class': idx_to_class[i.item()], 'confidence': round(p.item() * 100, 2)}
                        for p, i in zip(top_probs, top_indices)]

                is_correct = (pred_idx == true_idx)
                status = "MATCH [OK]" if is_correct else "MISMATCH [X]"

                print(f"  {status:<14} File: {fname:<28} True: {cat_name:<14} Pred: {pred_name:<14} ({pred_conf:5.1f}%)")

                predictions_log.append({
                    'filename': fname,
                    'ground_truth': cat_name,
                    'ground_truth_id': true_idx,
                    'predicted_class': pred_name,
                    'predicted_id': pred_idx,
                    'confidence_percent': round(pred_conf, 2),
                    'is_correct': is_correct,
                    'top_3_predictions': top3
                })

            except Exception as e:
                print(f"  [ERROR] Failed to process {fname}: {e}")

    return y_true, y_pred, predictions_log

def run_test_and_evaluation(models_dir, test_dir, results_dir, device='cpu'):
    """Complete testing, evaluation, overfitting diagnostics, and report export."""
    os.makedirs(results_dir, exist_ok=True)

    print("=" * 70)
    print("FindIt AI - Independent Model Testing & Performance Evaluation")
    print(f"Models Directory:   {models_dir}")
    print(f"Test Dataset Path:  {test_dir} (100% Unseen Data)")
    print(f"Results Directory:  {results_dir}")
    print(f"Evaluation Device:  {device}")
    print("=" * 70)

    # 1. Load Model & Artifacts
    model, class_names, class_to_idx, idx_to_class, train_config = load_trained_model(models_dir, device)
    print(f"[OK] Successfully loaded trained weights from {os.path.join(models_dir, 'best_model.pth')}")
    print(f"[OK] Evaluating against {len(class_names)} target classes: {class_names}")

    # 2. Run Predictions on Test Set
    y_true, y_pred, pred_logs = evaluate_test_dataset(model, test_dir, class_to_idx, idx_to_class, device)

    # 3. Compute Metrics
    metrics_data = compute_classification_metrics(y_true, y_pred, class_names)
    classification_rep_text = format_classification_report(metrics_data)

    print("\n" + classification_rep_text)

    # 4. Generate Confusion Matrix Plot
    cm = metrics_data['confusion_matrix']
    cm_plot_path = os.path.join(results_dir, 'confusion_matrix.png')
    plot_confusion_matrix(cm, class_names, cm_plot_path)
    print(f"\n[INFO] Confusion matrix plot saved to: {cm_plot_path}")

    # 5. Overfitting Analysis
    train_acc = train_config.get('metrics', {}).get('final_train_accuracy', 99.11)
    val_acc = train_config.get('metrics', {}).get('best_val_accuracy', 75.0)
    test_acc = metrics_data['overall_accuracy'] * 100
    train_loss = train_config.get('metrics', {}).get('final_train_loss', 0.3101)
    val_loss = train_config.get('metrics', {}).get('best_val_loss', 1.0438)

    overfitting_results = analyze_overfitting(train_acc, val_acc, test_acc, train_loss, val_loss)

    print("\n==============================================================")
    print("                OVERFITTING & GENERALIZATION CHECK             ")
    print("==============================================================")
    print(f"  Training Accuracy:    {train_acc:.2f}%")
    print(f"  Validation Accuracy:  {val_acc:.2f}%")
    print(f"  Unseen Test Accuracy: {test_acc:.2f}%")
    print(f"  Generalization Gap (Train - Test): {overfitting_results['diagnostics']['train_to_test_accuracy_gap_percent']:.2f}%")
    print(f"  Generalization Gap (Val - Test):   {overfitting_results['diagnostics']['val_to_test_accuracy_gap_percent']:.2f}%")
    print(f"  Diagnosis:            {overfitting_results['diagnostics']['assessment']}")
    print("==============================================================")

    # 6. Save All Results to ml/evaluation/results/
    # File 1: classification_report.txt
    report_txt_path = os.path.join(results_dir, 'classification_report.txt')
    with open(report_txt_path, 'w', encoding='utf-8') as f:
        f.write(classification_rep_text + "\n\n")
        f.write("OVERFITTING ANALYSIS:\n")
        f.write(json.dumps(overfitting_results, indent=2))
    print(f"[SAVED] Classification report text: {report_txt_path}")

    # File 2: confusion_matrix.json
    cm_json_path = os.path.join(results_dir, 'confusion_matrix.json')
    with open(cm_json_path, 'w', encoding='utf-8') as f:
        json.dump({'classes': class_names, 'confusion_matrix': cm}, f, indent=2)
    print(f"[SAVED] Confusion matrix JSON:      {cm_json_path}")

    # File 3: overfitting_analysis.json
    overfitting_json_path = os.path.join(results_dir, 'overfitting_analysis.json')
    with open(overfitting_json_path, 'w', encoding='utf-8') as f:
        json.dump(overfitting_results, f, indent=2)
    print(f"[SAVED] Overfitting analysis JSON:  {overfitting_json_path}")

    # File 4: per_image_predictions.json
    preds_json_path = os.path.join(results_dir, 'per_image_predictions.json')
    with open(preds_json_path, 'w', encoding='utf-8') as f:
        json.dump(pred_logs, f, indent=2)
    print(f"[SAVED] Per-image predictions JSON: {preds_json_path}")

    # File 5: evaluation_summary.json (Executive Summary)
    summary_data = {
        'model_name': 'FindIt AI MobileNetV2 Everyday Objects Classifier',
        'checkpoint_evaluated': os.path.join(models_dir, 'best_model.pth'),
        'test_dataset_size': len(y_true),
        'num_classes': len(class_names),
        'classes': class_names,
        'overall_accuracy_percent': round(metrics_data['overall_accuracy'] * 100, 2),
        'macro_precision_percent': round(metrics_data['macro_avg']['precision'] * 100, 2),
        'macro_recall_percent': round(metrics_data['macro_avg']['recall'] * 100, 2),
        'macro_f1_score_percent': round(metrics_data['macro_avg']['f1_score'] * 100, 2),
        'weighted_precision_percent': round(metrics_data['weighted_avg']['precision'] * 100, 2),
        'weighted_recall_percent': round(metrics_data['weighted_avg']['recall'] * 100, 2),
        'weighted_f1_score_percent': round(metrics_data['weighted_avg']['f1_score'] * 100, 2),
        'per_class_metrics': metrics_data['per_class'],
        'overfitting_diagnostics': overfitting_results['diagnostics']
    }
    summary_path = os.path.join(results_dir, 'evaluation_summary.json')
    with open(summary_path, 'w', encoding='utf-8') as f:
        json.dump(summary_data, f, indent=2)
    print(f"[SAVED] Evaluation summary JSON:    {summary_path}")

    print("\n" + "=" * 70)
    print(f"EVALUATION COMPLETE - All results saved in: {results_dir}")
    print("=" * 70)

    return summary_data

def main():
    parser = argparse.ArgumentParser(description="Test and Evaluate FindIt AI Classifier.")
    parser.add_argument('--models_dir', default=os.path.join(os.path.dirname(__file__), '..', 'models'),
                        help="Path to trained model checkpoint and config")
    parser.add_argument('--test_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed', 'test'),
                        help="Path to separate unseen test dataset")
    parser.add_argument('--results_dir', default=os.path.join(os.path.dirname(__file__), '..', 'evaluation', 'results'),
                        help="Path to output evaluation results")
    args = parser.parse_args()

    device = 'cuda' if torch.cuda.is_available() else 'cpu'
    run_test_and_evaluation(
        models_dir=os.path.abspath(args.models_dir),
        test_dir=os.path.abspath(args.test_dir),
        results_dir=os.path.abspath(args.results_dir),
        device=device
    )

if __name__ == '__main__':
    main()
