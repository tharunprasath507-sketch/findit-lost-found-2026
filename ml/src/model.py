"""
FindIt AI - MobileNetV2 Everyday Objects Classifier
Implements MobileNetV2 transfer learning with custom classification head
for campus lost-and-found object recognition across 8 categories.
"""

import torch
import torch.nn as nn
from torchvision.models import mobilenet_v2, MobileNet_V2_Weights

CATEGORIES = ['bags', 'books', 'bottles', 'keys', 'laptops', 'mobile_phones', 'wallets', 'watches']

class FindItClassifier(nn.Module):
    """
    MobileNetV2 Transfer Learning Architecture for FindIt AI.
    - Pretrained feature extractor on ImageNet
    - Dropout for regularization
    - Fully-connected classification head tailored to 8 everyday object classes
    """

    def __init__(self, num_classes=8, pretrained=True, freeze_features=False):
        super(FindItClassifier, self).__init__()
        self.num_classes = num_classes

        # Load MobileNetV2 backbone
        weights = MobileNet_V2_Weights.DEFAULT if pretrained else None
        base_model = mobilenet_v2(weights=weights)

        # Retain feature extractor
        self.features = base_model.features

        if freeze_features:
            for param in self.features.parameters():
                param.requires_grad = False

        # Custom classification head
        in_features = base_model.last_channel  # 1280
        self.classifier = nn.Sequential(
            nn.Dropout(p=0.3),
            nn.Linear(in_features, 256),
            nn.ReLU(inplace=True),
            nn.Dropout(p=0.2),
            nn.Linear(256, num_classes)
        )

    def forward(self, x):
        x = self.features(x)
        # Global Average Pooling (N, 1280, 7, 7) -> (N, 1280)
        x = nn.functional.adaptive_avg_pool2d(x, (1, 1))
        x = torch.flatten(x, 1)
        x = self.classifier(x)
        return x

    def predict_proba(self, x):
        """Returns softmax probabilities across all classes."""
        logits = self.forward(x)
        return torch.softmax(logits, dim=-1)

def build_model(num_classes=8, pretrained=True, checkpoint_path=None, device='cpu'):
    """Factory helper to construct and initialize the classifier."""
    model = FindItClassifier(num_classes=num_classes, pretrained=pretrained)
    if checkpoint_path:
        state_dict = torch.load(checkpoint_path, map_location=device)
        model.load_state_dict(state_dict)
    model.to(device)
    return model
