"""
FindIt AI - MobileNetV2 Training Pipeline
Trains transfer learning classifier on everyday lost & found object categories.
Includes early stopping, checkpointing, metrics tracking, and visualization generation.
"""

import os
import sys
import time
import json
import random
import argparse
import numpy as np
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend
import matplotlib.pyplot as plt

import torch
import torch.nn as nn
import torch.optim as optim
from torch.utils.data import DataLoader
from torchvision import datasets, transforms

# Add src to path
sys.path.insert(0, os.path.dirname(__file__))
from model import FindItClassifier, CATEGORIES

def set_seed(seed=42):
    """Ensure reproducibility."""
    random.seed(seed)
    np.random.seed(seed)
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)

def get_data_transforms():
    """
    Transforms tailored for everyday objects using the calculated dataset normalization stats.
    Mean: [0.5319, 0.4996, 0.4826], Std: [0.2129, 0.2119, 0.2210]
    """
    mean = [0.5319, 0.4996, 0.4826]
    std = [0.2129, 0.2119, 0.2210]

    train_transforms = transforms.Compose([
        transforms.RandomHorizontalFlip(p=0.5),
        transforms.RandomRotation(degrees=15),
        transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.15),
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    val_transforms = transforms.Compose([
        transforms.ToTensor(),
        transforms.Normalize(mean=mean, std=std)
    ])

    return train_transforms, val_transforms

def train_one_epoch(model, dataloader, criterion, optimizer, device):
    """Executes a single training epoch."""
    model.train()
    running_loss = 0.0
    correct = 0
    total = 0

    for inputs, labels in dataloader:
        inputs = inputs.to(device)
        labels = labels.to(device)

        optimizer.zero_grad()
        outputs = model(inputs)
        loss = criterion(outputs, labels)
        loss.backward()
        optimizer.step()

        running_loss += loss.item() * inputs.size(0)
        _, preds = torch.max(outputs, 1)
        correct += torch.sum(preds == labels.data).item()
        total += labels.size(0)

    epoch_loss = running_loss / total
    epoch_acc = correct / total
    return epoch_loss, epoch_acc

def evaluate(model, dataloader, criterion, device):
    """Evaluates the model on validation or test dataset."""
    model.eval()
    running_loss = 0.0
    correct = 0
    total = 0

    with torch.no_grad():
        for inputs, labels in dataloader:
            inputs = inputs.to(device)
            labels = labels.to(device)

            outputs = model(inputs)
            loss = criterion(outputs, labels)

            running_loss += loss.item() * inputs.size(0)
            _, preds = torch.max(outputs, 1)
            correct += torch.sum(preds == labels.data).item()
            total += labels.size(0)

    epoch_loss = running_loss / total if total > 0 else 0.0
    epoch_acc = correct / total if total > 0 else 0.0
    return epoch_loss, epoch_acc

def plot_curves(history, output_dir):
    """Generates and saves accuracy and loss curves."""
    os.makedirs(output_dir, exist_ok=True)
    epochs = range(1, len(history['train_loss']) + 1)

    # 1. Accuracy Curve
    plt.figure(figsize=(8, 6))
    plt.plot(epochs, [a * 100 for a in history['train_acc']], 'b-o', label='Training Accuracy', linewidth=2)
    plt.plot(epochs, [a * 100 for a in history['val_acc']], 'g-s', label='Validation Accuracy', linewidth=2)
    plt.title('FindIt AI - Training & Validation Accuracy', fontsize=14, fontweight='bold', pad=12)
    plt.xlabel('Epoch', fontsize=12)
    plt.ylabel('Accuracy (%)', fontsize=12)
    plt.ylim([0, 105])
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(fontsize=11, loc='lower right')
    plt.tight_layout()
    acc_path = os.path.join(output_dir, 'accuracy_curve.png')
    plt.savefig(acc_path, dpi=200)
    plt.close()

    # 2. Loss Curve
    plt.figure(figsize=(8, 6))
    plt.plot(epochs, history['train_loss'], 'r-o', label='Training Loss', linewidth=2)
    plt.plot(epochs, history['val_loss'], 'orange', marker='s', label='Validation Loss', linewidth=2)
    plt.title('FindIt AI - Training & Validation Loss', fontsize=14, fontweight='bold', pad=12)
    plt.xlabel('Epoch', fontsize=12)
    plt.ylabel('Cross-Entropy Loss', fontsize=12)
    plt.grid(True, linestyle='--', alpha=0.6)
    plt.legend(fontsize=11, loc='upper right')
    plt.tight_layout()
    loss_path = os.path.join(output_dir, 'loss_curve.png')
    plt.savefig(loss_path, dpi=200)
    plt.close()

    # 3. Combined Performance Plot
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(14, 5))
    ax1.plot(epochs, [a * 100 for a in history['train_acc']], 'b-o', label='Train Acc', linewidth=2)
    ax1.plot(epochs, [a * 100 for a in history['val_acc']], 'g-s', label='Val Acc', linewidth=2)
    ax1.set_title('Model Accuracy vs Epochs', fontsize=12, fontweight='bold')
    ax1.set_xlabel('Epoch')
    ax1.set_ylabel('Accuracy (%)')
    ax1.set_ylim([0, 105])
    ax1.grid(True, linestyle='--', alpha=0.5)
    ax1.legend(loc='lower right')

    ax2.plot(epochs, history['train_loss'], 'r-o', label='Train Loss', linewidth=2)
    ax2.plot(epochs, history['val_loss'], 'orange', marker='s', label='Val Loss', linewidth=2)
    ax2.set_title('Model Loss vs Epochs', fontsize=12, fontweight='bold')
    ax2.set_xlabel('Epoch')
    ax2.set_ylabel('Loss')
    ax2.grid(True, linestyle='--', alpha=0.5)
    ax2.legend(loc='upper right')

    plt.suptitle('FindIt AI - MobileNetV2 Everyday Objects Classifier', fontsize=14, fontweight='bold', y=1.02)
    plt.tight_layout()
    perf_path = os.path.join(output_dir, 'training_performance.png')
    plt.savefig(perf_path, dpi=200, bbox_inches='tight')
    plt.close()

    print(f"[INFO] Visualizations saved:")
    print(f"  - Accuracy: {acc_path}")
    print(f"  - Loss:     {loss_path}")
    print(f"  - Combined: {perf_path}")

def run_training(data_dir, output_dir, epochs=15, batch_size=16, lr=0.0008, patience=5, seed=42):
    """Complete training, validation, early stopping and artifact export pipeline."""
    set_seed(seed)
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')

    train_dir = os.path.join(data_dir, 'train')
    val_dir = os.path.join(data_dir, 'val')

    if not os.path.exists(train_dir) or not os.path.exists(val_dir):
        raise FileNotFoundError(f"Dataset folders missing! Expected {train_dir} and {val_dir}")

    train_transforms, val_transforms = get_data_transforms()
    train_dataset = datasets.ImageFolder(train_dir, transform=train_transforms)
    val_dataset = datasets.ImageFolder(val_dir, transform=val_transforms)

    class_names = train_dataset.classes
    num_classes = len(class_names)
    class_to_idx = train_dataset.class_to_idx
    idx_to_class = {idx: name for name, idx in class_to_idx.items()}

    print("=" * 70)
    print("FindIt AI - Model Training Phase (MobileNetV2)")
    print(f"Device:           {device}")
    print(f"Target Classes:   {num_classes} ({class_names})")
    print(f"Training Samples: {len(train_dataset)}")
    print(f"Val Samples:      {len(val_dataset)}")
    print(f"Batch Size:       {batch_size}")
    print(f"Max Epochs:       {epochs}")
    print(f"Learning Rate:    {lr}")
    print(f"Early Stopping:   Patience = {patience}")
    print(f"Output Directory: {output_dir}")
    print("=" * 70)

    train_loader = DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=0)
    val_loader = DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=0)

    # Instantiate model
    model = FindItClassifier(num_classes=num_classes, pretrained=True, freeze_features=False)
    model.to(device)

    # Loss function with slight label smoothing for regularization
    criterion = nn.CrossEntropyLoss(label_smoothing=0.05)

    # Optimizer & LR Scheduler
    optimizer = optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    scheduler = optim.lr_scheduler.CosineAnnealingLR(optimizer, T_max=epochs, eta_min=1e-5)

    history = {
        'train_loss': [],
        'train_acc': [],
        'val_loss': [],
        'val_acc': []
    }

    best_val_acc = 0.0
    best_val_loss = float('inf')
    best_epoch = 0
    epochs_no_improve = 0

    os.makedirs(output_dir, exist_ok=True)
    best_model_path = os.path.join(output_dir, 'best_model.pth')

    start_time = time.time()

    print("\n--- Starting Training Loop ---")
    for epoch in range(1, epochs + 1):
        epoch_start = time.time()

        train_loss, train_acc = train_one_epoch(model, train_loader, criterion, optimizer, device)
        val_loss, val_acc = evaluate(model, val_loader, criterion, device)
        scheduler.step()

        history['train_loss'].append(train_loss)
        history['train_acc'].append(train_acc)
        history['val_loss'].append(val_loss)
        history['val_acc'].append(val_acc)

        epoch_duration = time.time() - epoch_start
        improved = False

        # Model checkpointing based on Validation Accuracy and Loss
        if (val_acc > best_val_acc) or (val_acc == best_val_acc and val_loss < best_val_loss):
            best_val_acc = val_acc
            best_val_loss = val_loss
            best_epoch = epoch
            epochs_no_improve = 0
            improved = True
            torch.save(model.state_dict(), best_model_path)
            status_tag = f"[*] BEST (Val Acc: {val_acc*100:.1f}%, Loss: {val_loss:.4f})"
        else:
            epochs_no_improve += 1
            status_tag = f"[patience: {epochs_no_improve}/{patience}]"

        print(f"Epoch [{epoch:02d}/{epochs:02d}] ({epoch_duration:.1f}s) "
              f"Train Loss: {train_loss:.4f} | Train Acc: {train_acc*100:5.1f}% | "
              f"Val Loss: {val_loss:.4f} | Val Acc: {val_acc*100:5.1f}% | {status_tag}")

        # Early Stopping check
        if epochs_no_improve >= patience:
            print(f"\n[EARLY STOPPING] Validation loss stopped improving for {patience} epochs. Stopping at epoch {epoch}.")
            break

    total_duration = time.time() - start_time
    print("-" * 70)
    print(f"Training completed in {total_duration:.2f} seconds ({total_duration/60:.2f} min)")
    print(f"Best Validation Accuracy: {best_val_acc*100:.2f}% (Achieved at Epoch {best_epoch})")
    print(f"Best Model Saved to:     {best_model_path}")

    # Save class labels
    labels_path = os.path.join(output_dir, 'class_labels.json')
    labels_data = {
        'class_to_idx': class_to_idx,
        'idx_to_class': idx_to_class,
        'categories': class_names,
        'num_classes': num_classes
    }
    with open(labels_path, 'w', encoding='utf-8') as f:
        json.dump(labels_data, f, indent=2)
    print(f"Class labels saved to:   {labels_path}")

    # Save training configuration & performance metrics
    config_path = os.path.join(output_dir, 'training_config.json')
    config_data = {
        'architecture': 'MobileNetV2 (Transfer Learning)',
        'backbone_pretrained': 'ImageNet (MobileNet_V2_Weights.DEFAULT)',
        'num_classes': num_classes,
        'classes': class_names,
        'dataset_size': {
            'train': len(train_dataset),
            'val': len(val_dataset),
            'total_used': len(train_dataset) + len(val_dataset)
        },
        'input_resolution': [224, 224, 3],
        'hyperparameters': {
            'batch_size': batch_size,
            'max_epochs': epochs,
            'completed_epochs': len(history['train_loss']),
            'best_epoch': best_epoch,
            'initial_lr': lr,
            'optimizer': 'AdamW (weight_decay=1e-4)',
            'loss_function': 'CrossEntropyLoss (label_smoothing=0.05)',
            'scheduler': 'CosineAnnealingLR',
            'random_seed': seed
        },
        'metrics': {
            'best_val_accuracy': round(best_val_acc * 100, 2),
            'best_val_loss': round(best_val_loss, 4),
            'final_train_accuracy': round(history['train_acc'][-1] * 100, 2),
            'final_train_loss': round(history['train_loss'][-1], 4),
            'training_duration_seconds': round(total_duration, 2)
        },
        'history': {
            'train_loss': [round(x, 4) for x in history['train_loss']],
            'train_acc': [round(x * 100, 2) for x in history['train_acc']],
            'val_loss': [round(x, 4) for x in history['val_loss']],
            'val_acc': [round(x * 100, 2) for x in history['val_acc']]
        }
    }
    with open(config_path, 'w', encoding='utf-8') as f:
        json.dump(config_data, f, indent=2)
    print(f"Training config saved to:{config_path}")

    # Generate visualization curves
    plot_curves(history, output_dir)

    return config_data

def main():
    parser = argparse.ArgumentParser(description="Train MobileNetV2 for FindIt AI.")
    parser.add_argument('--data_dir', default=os.path.join(os.path.dirname(__file__), '..', 'data', 'processed'),
                        help="Path to processed dataset directory")
    parser.add_argument('--output_dir', default=os.path.join(os.path.dirname(__file__), '..', 'models'),
                        help="Directory to save model artifacts")
    parser.add_argument('--epochs', type=int, default=15, help="Number of training epochs")
    parser.add_argument('--batch_size', type=int, default=16, help="Batch size")
    parser.add_argument('--lr', type=float, default=0.0008, help="Learning rate")
    parser.add_argument('--patience', type=int, default=5, help="Early stopping patience")
    parser.add_argument('--seed', type=int, default=42, help="Random seed")
    args = parser.parse_args()

    run_training(
        data_dir=os.path.abspath(args.data_dir),
        output_dir=os.path.abspath(args.output_dir),
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        patience=args.patience,
        seed=args.seed
    )

if __name__ == '__main__':
    main()
