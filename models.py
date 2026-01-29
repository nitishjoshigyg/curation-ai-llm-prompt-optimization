"""
Data models for prompt optimization.
"""

from dataclasses import dataclass
from typing import Optional
import enum
import pydantic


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


class ViolationBool(str, enum.Enum):
    """Enum for violation classification."""
    NO_VIOLATION = "no_violation"
    IS_VIOLATION = "is_violation"


class BinaryClassificationResult(pydantic.BaseModel):
    """Structured output model for binary classification."""
    label: ViolationBool = pydantic.Field(
        description="The classification result. Must be either 'no_violation' or 'is_violation'."
    )
    reasoning: Optional[str] = pydantic.Field(
        default=None,
        description="Brief explanation of why this classification was chosen (optional)"
    )
