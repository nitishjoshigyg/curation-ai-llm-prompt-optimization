"""
Prompt testing and evaluation module.
Tests prompts against labeled data and calculates metrics.
Supports both simple text inputs and Tour objects (following curation-ai pattern).
"""

from typing import List, Dict, Tuple, Union, Optional, Any
from langchain.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from langchain_community.callbacks import get_openai_callback

from models import EvaluationMetrics, PredictionResult
from config import TEST_MODEL, TEST_TEMPERATURE, MAX_CONCURRENCY


def collate_tour_data(tour_data: Union[Dict, object]) -> Dict:
    """
    Collate tour data for prompt formatting.
    Extracts English text (language_id == 29) from Tour object and formats it.
    Similar to collate_data in curation-ai.
    
    Args:
        tour_data: Tour object (dict or Pydantic model) or dict with tour data
        
    Returns:
        Dictionary with formatted tour text fields
    """
    # Handle dict input (from JSON)
    if isinstance(tour_data, dict):
        # Extract English text (language_id == 29)
        texts = tour_data.get('texts', [])
        english_texts = [t for t in texts if t.get('language_id') == 29]
        
        if not english_texts:
            # Fallback to first text if no English found
            english_texts = texts[:1] if texts else [{}]
        
        tour_text = english_texts[0] if english_texts else {}
        
        # Format highlights as string if it's a list
        highlights = tour_text.get('highlights', [])
        if isinstance(highlights, list):
            highlights = "\n".join(highlights) if highlights else ""
        
        # Return formatted dict with defaults for missing values
        return {
            "title": tour_text.get('title', ''),
            "short_description": tour_text.get('short_description', ''),
            "description": tour_text.get('description', ''),
            "highlights": highlights,
            "inclusions": tour_text.get('inclusions', ''),
            "exclusions": tour_text.get('exclusions', ''),
            "additional_information": tour_text.get('additional_information', ''),
            "voucher_information": tour_text.get('voucher_information', ''),
            "slug": tour_text.get('slug', ''),
        }
    else:
        # Handle Pydantic Tour object (if Tour model is imported)
        # This would be used if you import Tour from your models
        try:
            texts = tour_data.texts if hasattr(tour_data, 'texts') else []
            english_texts = [t for t in texts if hasattr(t, 'language_id') and t.language_id == 29]
            
            if not english_texts:
                english_texts = texts[:1] if texts else []
            
            tour_text = english_texts[0] if english_texts else None
            
            if tour_text:
                highlights = tour_text.highlights if hasattr(tour_text, 'highlights') else []
                if isinstance(highlights, list):
                    highlights = "\n".join(highlights) if highlights else ""
                
                return {
                    "title": getattr(tour_text, 'title', '') or '',
                    "short_description": getattr(tour_text, 'short_description', '') or '',
                    "description": getattr(tour_text, 'description', '') or '',
                    "highlights": highlights,
                    "inclusions": getattr(tour_text, 'inclusions', '') or '',
                    "exclusions": getattr(tour_text, 'exclusions', '') or '',
                    "additional_information": getattr(tour_text, 'additional_information', '') or '',
                    "voucher_information": getattr(tour_text, 'voucher_information', '') or '',
                    "slug": getattr(tour_text, 'slug', '') or '',
                }
        except Exception:
            pass
    
    # Fallback: return empty dict
    return {
        "title": "",
        "short_description": "",
        "description": "",
        "highlights": "",
        "inclusions": "",
        "exclusions": "",
        "additional_information": "",
        "voucher_information": "",
        "slug": "",
    }


class PromptTester:
    """Tests prompts against labeled data and calculates metrics."""
    
    def __init__(self, model_name: str = TEST_MODEL, temperature: float = TEST_TEMPERATURE):
        # Use model parameter (langchain_openai uses 'model' not 'model_name')
        self.llm = ChatOpenAI(model=model_name, temperature=temperature)
    
    def test_prompt(
        self, 
        prompt: str, 
        test_data: List[Dict[str, Union[str, Dict]]],
        use_tour_format: bool = False,
        content_template: Optional[str] = None,
        max_concurrency: int = MAX_CONCURRENCY
    ) -> Tuple[List[PredictionResult], EvaluationMetrics, Any]:
        """
        Test a prompt against labeled data.
        
        Args:
            prompt: The prompt template to test (system message)
            test_data: List of dicts with 'input'/'tour' and 'label' keys
            use_tour_format: If True, expects Tour objects and uses ChatPromptTemplate
            content_template: Template for formatting tour content (f-string format)
                            Default: Uses standard tour content template
            max_concurrency: Maximum number of parallel LLM calls (default: 32)
            
        Returns:
            Tuple of (prediction_results, metrics, callback_handler)
        """
        prediction_results = []
        
        # Track token usage and costs
        with get_openai_callback() as cb:
            # Default content template for tour data (similar to curation-ai)
            if content_template is None:
                content_template = """<activity>
    <title>{title}</title>
    <short_description>{short_description}</short_description>
    <full_description>{description}</full_description>
    <highlights>{highlights}</highlights>
    <inclusions>{inclusions}</inclusions>
    <exclusions>{exclusions}</exclusions>
    <know_before_you_go>{additional_information}</know_before_you_go>
    <voucher_information>{voucher_information}</voucher_information>
</activity>"""
            
            # Prepare inputs for batch processing
            inputs_for_batch = []
            metadata = []  # Store metadata for each input (label, tour_id, etc.)
            
            if use_tour_format:
                # Create ChatPromptTemplate for tour format
                chat_prompt = ChatPromptTemplate.from_messages(
                    [
                        ("system", prompt),
                        ("human", content_template),
                    ],
                    template_format="f-string",
                )
                
                # Prepare batch inputs
                for item in test_data:
                    tour_data = item.get('tour') or item.get('input')
                    true_label = item['label'].strip().lower()
                    
                    if tour_data:
                        try:
                            formatted_tour = collate_tour_data(tour_data)
                            messages = chat_prompt.format_messages(**formatted_tour)
                            inputs_for_batch.append(messages)
                            
                            # Store metadata
                            input_text = str(tour_data.get('tour_id', 'tour_data')) if isinstance(tour_data, dict) else str(tour_data)
                            metadata.append({
                                'true_label': true_label,
                                'input_text': input_text,
                                'tour_data': tour_data
                            })
                        except Exception as e:
                            print(f"Error preparing tour for batch: {e}")
                            # Add empty input and mark as error
                            inputs_for_batch.append([])
                            metadata.append({
                                'true_label': true_label,
                                'input_text': 'error',
                                'tour_data': tour_data,
                                'error': str(e)
                            })
                    else:
                        inputs_for_batch.append([])
                        metadata.append({
                            'true_label': true_label,
                            'input_text': 'no_data',
                            'tour_data': None
                        })
                
                # Batch invoke LLM calls in parallel
                print(f"Making {len(inputs_for_batch)} parallel LLM calls (max_concurrency={max_concurrency})...")
                responses = self.llm.batch(
                    inputs_for_batch,
                    config={"max_concurrency": max_concurrency},
                    return_exceptions=True
                )
            else:
                # Simple text input format - prepare batch inputs
                for item in test_data:
                    tour_data = item.get('tour') or item.get('input')
                    true_label = item['label'].strip().lower()
                    input_text = str(tour_data) if tour_data else item.get('input', '')
                    
                    # Create the full prompt with input
                    full_prompt = f"{prompt}\n\nInput: {input_text}\n\nResponse:"
                    inputs_for_batch.append(full_prompt)
                    
                    metadata.append({
                        'true_label': true_label,
                        'input_text': input_text,
                        'tour_data': tour_data
                    })
                
                # Batch invoke LLM calls in parallel
                print(f"Making {len(inputs_for_batch)} parallel LLM calls (max_concurrency={max_concurrency})...")
                responses = self.llm.batch(
                    inputs_for_batch,
                    config={"max_concurrency": max_concurrency},
                    return_exceptions=True
                )
            
            # Process batch responses - skip failed tours
            skipped_count = 0
            for i, (response, meta) in enumerate(zip(responses, metadata)):
                true_label = meta['true_label']
                input_text = meta['input_text']
                
                # Skip tours that failed (exceptions)
                if isinstance(response, Exception):
                    skipped_count += 1
                    continue  # Skip this tour and move on
                
                # Extract label from response
                try:
                    if hasattr(response, 'content'):
                        predicted_label = self._extract_label(response.content)
                    else:
                        predicted_label = self._extract_label(str(response))
                except Exception as e:
                    # If label extraction fails, skip this tour
                    skipped_count += 1
                    continue
                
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
            
            if skipped_count > 0:
                print(f"Warning: Skipped {skipped_count} tours due to errors")
            
            # Calculate metrics
            metrics = self._calculate_metrics(prediction_results)
        
        return prediction_results, metrics, cb
    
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
