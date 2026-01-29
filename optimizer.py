"""
Main prompt optimization orchestrator.
Coordinates testing, evaluation, and improvement iterations.
"""

from typing import List, Dict, Optional, Union
import json

from models import EvaluationMetrics, PredictionResult
from tester import PromptTester
from improver import PromptImprover
from data_loader import load_labeled_data, load_tour_data_with_labels


class PromptOptimizer:
    """Main orchestrator for iterative prompt optimization."""
    
    def __init__(
        self,
        test_model: str = "gpt-4o-mini",
        improve_model: str = "gpt-4o",
        test_temperature: float = 0.0,
        improve_temperature: float = 0.7
    ):
        self.tester = PromptTester(model_name=test_model, temperature=test_temperature)
        self.improver = PromptImprover(model_name=improve_model, temperature=improve_temperature)
        self.history = []
    
    def optimize(
        self,
        initial_prompt: str,
        labeled_data_path: str,
        max_iterations: int = 10,
        min_improvement_threshold: float = 0.01,
        target_f1: Optional[float] = None,
        use_tour_format: bool = False,
        content_template: Optional[str] = None
    ) -> Dict:
        """
        Optimize a prompt iteratively.
        
        Args:
            initial_prompt: Starting prompt (system message template)
            labeled_data_path: Path to CSV/JSON file with 'input'/'tour' and 'label' columns
            max_iterations: Maximum number of iterations
            min_improvement_threshold: Minimum F1 improvement to continue
            target_f1: Target F1 score (stops if reached)
            use_tour_format: If True, expects Tour objects and uses ChatPromptTemplate
            content_template: Template for formatting tour content (f-string format)
            
        Returns:
            Dictionary with optimization results
        """
        # Load labeled data
        print(f"Loading labeled data from {labeled_data_path}...")
        test_data = load_labeled_data(labeled_data_path)
        
        # Auto-detect tour format if not explicitly set
        if not use_tour_format and len(test_data) > 0:
            # Check if first item has 'tour' key
            first_item = test_data[0]
            if 'tour' in first_item:
                use_tour_format = True
                print("Detected Tour format in data")
        
        # Check if labels are missing and warn
        missing_labels = sum(1 for item in test_data if not item.get('label') or item.get('label') == 'unknown')
        if missing_labels > 0:
            print(f"Warning: {missing_labels} items are missing labels")
        
        print(f"Loaded {len(test_data)} samples")
        
        current_prompt = initial_prompt
        best_f1 = 0.0
        best_prompt = initial_prompt
        best_metrics = None
        
        print("\n" + "="*80)
        print("Starting Prompt Optimization")
        print("="*80)
        
        for iteration in range(1, max_iterations + 1):
            print(f"\n--- Iteration {iteration} ---")
            print(f"Testing current prompt...")
            
            # Test current prompt
            results, metrics = self.tester.test_prompt(
                current_prompt, 
                test_data,
                use_tour_format=use_tour_format,
                content_template=content_template
            )
            
            print(f"\nMetrics:")
            print(f"  Precision: {metrics.precision:.3f}")
            print(f"  Recall: {metrics.recall:.3f}")
            print(f"  F1 Score: {metrics.f1_score:.3f}")
            print(f"  TP: {metrics.true_positives}, TN: {metrics.true_negatives}")
            print(f"  FP: {metrics.false_positives}, FN: {metrics.false_negatives}")
            
            # Track history
            self.history.append({
                'iteration': iteration,
                'prompt': current_prompt,
                'metrics': metrics,
                'f1_score': metrics.f1_score
            })
            
            # Check if this is the best so far
            if metrics.f1_score > best_f1:
                best_f1 = metrics.f1_score
                best_prompt = current_prompt
                best_metrics = metrics
                print(f"  ✓ New best F1 score!")
            
            # Check stopping conditions
            if target_f1 and metrics.f1_score >= target_f1:
                print(f"\n✓ Target F1 score ({target_f1}) reached!")
                break
            
            if iteration == max_iterations:
                print(f"\nMaximum iterations ({max_iterations}) reached.")
                break
            
            # Check if improvement is significant
            if iteration > 1:
                prev_f1 = self.history[-2]['f1_score']
                improvement = metrics.f1_score - prev_f1
                if improvement < min_improvement_threshold:
                    print(f"\nImprovement ({improvement:.4f}) below threshold ({min_improvement_threshold}).")
                    break
            
            # Analyze errors and improve prompt
            print(f"\nAnalyzing errors and improving prompt...")
            false_positives = [r for r in results if r.prediction_type == 'fp']
            false_negatives = [r for r in results if r.prediction_type == 'fn']
            correct_examples = [r for r in results if r.is_correct]
            
            improved_prompt = self.improver.analyze_and_improve(
                current_prompt=current_prompt,
                metrics=metrics,
                false_positives=false_positives,
                false_negatives=false_negatives,
                correct_examples=correct_examples,
                iteration=iteration
            )
            
            current_prompt = improved_prompt
            print(f"Prompt updated. Proceeding to next iteration...")
        
        print("\n" + "="*80)
        print("Optimization Complete")
        print("="*80)
        print(f"\nBest F1 Score: {best_f1:.3f}")
        print(f"Best Precision: {best_metrics.precision:.3f}")
        print(f"Best Recall: {best_metrics.recall:.3f}")
        
        return {
            'best_prompt': best_prompt,
            'best_metrics': best_metrics,
            'history': self.history,
            'final_iteration': iteration
        }
