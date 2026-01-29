"""
Prompt improvement module.
Uses LLMs to analyze errors and improve prompts.
"""

from typing import List, Tuple, Any
from langchain_openai import ChatOpenAI
from langchain_community.callbacks import get_openai_callback

from models import EvaluationMetrics, PredictionResult
from config import IMPROVE_MODEL, IMPROVE_TEMPERATURE


class PromptImprover:
    """Uses LLM to analyze errors and improve prompts."""
    
    def __init__(self, model_name: str = IMPROVE_MODEL, temperature: float = IMPROVE_TEMPERATURE):
        # Use model parameter (langchain_openai uses 'model' not 'model_name')
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
    
    def analyze_and_improve(
        self,
        current_prompt: str,
        metrics: EvaluationMetrics,
        false_positives: List[PredictionResult],
        false_negatives: List[PredictionResult],
        correct_examples: List[PredictionResult],
        iteration: int
    ) -> Tuple[str, Any]:
        """
        Analyze errors and generate an improved prompt.
        
        Args:
            current_prompt: The current prompt being tested
            metrics: Current evaluation metrics
            false_positives: List of false positive predictions
            false_negatives: List of false negative predictions
            correct_examples: Sample of correct predictions
            iteration: Current iteration number
            
        Returns:
            Tuple of (improved_prompt, callback_handler)
        """
        # Track token usage and costs
        with get_openai_callback() as cb:
            # Prepare examples for analysis
            fp_examples = self._format_examples(false_positives[:10])  # Limit to 10 examples
            fn_examples = self._format_examples(false_negatives[:10])
            correct_examples_sample = self._format_examples(correct_examples[:5])
            
            improvement_prompt = f"""You are an expert at improving prompts for binary classification tasks.

Current Prompt:
{current_prompt}

Current Performance Metrics:
- Precision: {metrics.precision:.3f}
- Recall: {metrics.recall:.3f}
- F1 Score: {metrics.f1_score:.3f}
- True Positives: {metrics.true_positives}
- True Negatives: {metrics.true_negatives}
- False Positives: {metrics.false_positives}
- False Negatives: {metrics.false_negatives}

False Positives (predicted 'is_violation' but should be 'no_violation'):
{fp_examples}

False Negatives (predicted 'no_violation' but should be 'is_violation'):
{fn_examples}

Correct Examples (for reference):
{correct_examples_sample}

Analyze the errors and improve the prompt to:
1. Reduce false positives by making the guidelines more specific
2. Reduce false negatives by clarifying when inputs should be classified as 'is_violation'
3. Maintain or improve overall accuracy

Provide an improved version of the prompt that addresses these issues. The prompt should:
- Be clear and specific about what constitutes an 'is_violation' vs 'no_violation' classification
- Include examples or counter-examples if helpful
- Maintain the original intent and structure
- Be concise but comprehensive

Improved Prompt:"""

            try:
                response = self.llm.invoke(improvement_prompt)
                improved_prompt = response.content.strip()
                
                # Extract prompt if wrapped in markdown code blocks
                if "```" in improved_prompt:
                    lines = improved_prompt.split("\n")
                    start_idx = None
                    end_idx = None
                    for i, line in enumerate(lines):
                        if "```" in line and start_idx is None:
                            start_idx = i + 1
                        elif "```" in line and start_idx is not None:
                            end_idx = i
                            break
                    if start_idx is not None and end_idx is not None:
                        improved_prompt = "\n".join(lines[start_idx:end_idx]).strip()
                
                return improved_prompt, cb
            except Exception as e:
                print(f"Error improving prompt: {e}")
                return current_prompt, cb
    
    def _format_examples(self, examples: List[PredictionResult]) -> str:
        """Format examples for the improvement prompt."""
        if not examples:
            return "None"
        
        formatted = []
        for ex in examples:
            formatted.append(f"Input: {ex.input_text[:200]}...")
            formatted.append(f"True Label: {ex.true_label}")
            formatted.append(f"Predicted Label: {ex.predicted_label}")
            formatted.append("")
        
        return "\n".join(formatted)
