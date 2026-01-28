"""
Prompt testing and evaluation module.
Tests prompts against labeled data and calculates metrics.
"""

from typing import List, Dict, Tuple
from langchain_openai import ChatOpenAI

from models import EvaluationMetrics, PredictionResult


class PromptTester:
    """Tests prompts against labeled data and calculates metrics."""
    
    def __init__(self, model_name: str = "gpt-4o-mini", temperature: float = 0.0):
        # Use model parameter (langchain_openai uses 'model' not 'model_name')
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
    
    def test_prompt(self, prompt: str, test_data: List[Dict[str, str]]) -> Tuple[List[PredictionResult], EvaluationMetrics]:
        """
        Test a prompt against labeled data.
        
        Args:
            prompt: The prompt to test
            test_data: List of dicts with 'input' and 'label' keys
            
        Returns:
            Tuple of (prediction_results, metrics)
        """
        prediction_results = []
        
        for item in test_data:
            input_text = item['input']
            true_label = item['label'].strip().lower()
            
            # Create the full prompt with input
            full_prompt = f"{prompt}\n\nInput: {input_text}\n\nResponse:"
            
            # Get prediction from LLM
            try:
                response = self.llm.invoke(full_prompt)
                predicted_label = self._extract_label(response.content)
            except Exception as e:
                print(f"Error predicting for input: {e}")
                predicted_label = "unknown"
            
            # Determine prediction type
            is_correct = (predicted_label == true_label)
            prediction_type = self._get_prediction_type(true_label, predicted_label)
            
            prediction_results.append(
                PredictionResult(
                    input_text=input_text,
                    true_label=true_label,
                    predicted_label=predicted_label,
                    is_correct=is_correct,
                    prediction_type=prediction_type
                )
            )
        
        # Calculate metrics
        metrics = self._calculate_metrics(prediction_results)
        
        return prediction_results, metrics
    
    def _extract_label(self, response: str) -> str:
        """Extract binary label from LLM response."""
        response_lower = response.strip().lower()
        
        # Common patterns for binary classification
        if any(word in response_lower for word in ['yes', 'follows', 'complies', 'true', 'positive', '1']):
            return 'yes'
        elif any(word in response_lower for word in ['no', 'does not follow', 'does not comply', 'false', 'negative', '0']):
            return 'no'
        else:
            # Try to find explicit yes/no
            if 'yes' in response_lower[:50]:
                return 'yes'
            elif 'no' in response_lower[:50]:
                return 'no'
            # Default to 'no' if unclear
            return 'no'
    
    def _get_prediction_type(self, true_label: str, predicted_label: str) -> str:
        """Determine prediction type: tp, tn, fp, fn."""
        true_label = true_label.lower()
        predicted_label = predicted_label.lower()
        
        if true_label == predicted_label:
            return 'tp' if true_label == 'yes' else 'tn'
        else:
            return 'fp' if predicted_label == 'yes' else 'fn'
    
    def _calculate_metrics(self, results: List[PredictionResult]) -> EvaluationMetrics:
        """Calculate precision, recall, and F1 score."""
        tp = sum(1 for r in results if r.prediction_type == 'tp')
        tn = sum(1 for r in results if r.prediction_type == 'tn')
        fp = sum(1 for r in results if r.prediction_type == 'fp')
        fn = sum(1 for r in results if r.prediction_type == 'fn')
        
        precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
        recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0
        f1_score = 2 * (precision * recall) / (precision + recall) if (precision + recall) > 0 else 0.0
        
        return EvaluationMetrics(
            precision=precision,
            recall=recall,
            f1_score=f1_score,
            true_positives=tp,
            true_negatives=tn,
            false_positives=fp,
            false_negatives=fn,
            total_samples=len(results)
        )
