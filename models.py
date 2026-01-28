"""
Data models for prompt optimization.
"""

from dataclasses import dataclass


@dataclass
class EvaluationMetrics:
    """Stores evaluation metrics for a prompt."""
    precision: float
    recall: float
    f1_score: float
    true_positives: int
    true_negatives: int
    false_positives: int
    false_negatives: int
    total_samples: int


@dataclass
class PredictionResult:
    """Stores a single prediction result."""
    input_text: str
    true_label: str
    predicted_label: str
    is_correct: bool
    prediction_type: str  # 'tp', 'tn', 'fp', 'fn'
