"""
Main prompt optimization orchestrator.
Coordinates testing, evaluation, and improvement iterations.
"""

from typing import List, Dict, Optional, Union
import json
import os
import tempfile
import difflib
import random

import mlflow
from mlflow.tracking import MlflowClient
import pandas as pd
import matplotlib
matplotlib.use('Agg')  # Use non-interactive backend
import matplotlib.pyplot as plt
import seaborn as sns

from models import EvaluationMetrics, PredictionResult
from tester import PromptTester
from improver import PromptImprover
from data_loader import load_labeled_data, load_tour_data_with_labels
from config import TEST_MODEL, IMPROVE_MODEL, TEST_TEMPERATURE, IMPROVE_TEMPERATURE, MAX_CONCURRENCY


class PromptOptimizer:
    """Main orchestrator for iterative prompt optimization."""
    
    def __init__(
        self,
        test_model: str = TEST_MODEL,
        improve_model: str = IMPROVE_MODEL,
        test_temperature: float = TEST_TEMPERATURE,
        improve_temperature: float = IMPROVE_TEMPERATURE
    ):
        self.tester = PromptTester(model_name=test_model, temperature=test_temperature)
        self.improver = PromptImprover(model_name=improve_model, temperature=improve_temperature)
        self.history = []
    
    def _create_confusion_matrix_plot(
        self,
        tp: int,
        tn: int,
        fp: int,
        fn: int,
        output_file: str,
        iteration: int
    ):
        """Create a confusion matrix visualization."""
        # Create confusion matrix array
        cm = [[tn, fp], [fn, tp]]
        
        # Create figure
        plt.figure(figsize=(8, 6))
        sns.heatmap(
            cm,
            annot=True,
            fmt='d',
            cmap='Blues',
            xticklabels=['Predicted: No', 'Predicted: Yes'],
            yticklabels=['Actual: No', 'Actual: Yes'],
            cbar_kws={'label': 'Count'}
        )
        plt.title(f'Confusion Matrix - Iteration {iteration}\n'
                  f'TP={tp}, TN={tn}, FP={fp}, FN={fn}')
        plt.ylabel('True Label')
        plt.xlabel('Predicted Label')
        plt.tight_layout()
        plt.savefig(output_file, dpi=150, bbox_inches='tight')
        plt.close()
    
    def _create_prompt_diff_html(
        self,
        old_prompt: str,
        new_prompt: str,
        output_file: str,
        iteration: int,
        is_initial: bool = False
    ):
        """Create an HTML diff file showing changes between prompts."""
        old_lines = old_prompt.splitlines(keepends=True) if old_prompt else []
        new_lines = new_prompt.splitlines(keepends=True) if new_prompt else []
        
        # Create HTML diff using difflib
        if is_initial:
            diff_html = difflib.HtmlDiff(wrapcolumn=80).make_file(
                [],
                new_lines,
                fromdesc=f'Initial Prompt (Iteration {iteration})',
                todesc=f'Initial Prompt (Iteration {iteration})',
                context=True,
                numlines=3
            )
        else:
            diff_html = difflib.HtmlDiff(wrapcolumn=80).make_file(
                old_lines,
                new_lines,
                fromdesc=f'Iteration {iteration - 1}',
                todesc=f'Iteration {iteration}',
                context=True,
                numlines=3
            )
        
        # Save HTML file
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(diff_html)
    
    def optimize(
        self,
        initial_prompt: str,
        labeled_data_path: str,
        max_iterations: int = 10,
        min_improvement_threshold: float = 0.01,
        target_f1: Optional[float] = None,
        use_tour_format: bool = False,
        content_template: Optional[str] = None,
        mlflow_tracking_uri: str = "databricks",
        mlflow_experiment_name: str = "/Shared/prompt-agent-experiments",
        run_name: Optional[str] = None,
        limit: Optional[int] = None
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
        all_data = load_labeled_data(labeled_data_path)
        original_count = len(all_data)
        
        # Create deterministic train/val split (80/20)
        # Use fixed seed for reproducibility across runs and iterations
        print("Creating deterministic 80/20 train/val split...")
        random.seed(42)
        # Shuffle with fixed seed for deterministic split
        shuffled_data = all_data.copy()
        random.shuffle(shuffled_data)
        
        # 80/20 split
        split_idx = int(len(shuffled_data) * 0.8)
        train_data = shuffled_data[:split_idx]
        val_data = shuffled_data[split_idx:]
        
        # Add split_type to items for consistency
        for item in train_data:
            item['split_type'] = 'train'
        for item in val_data:
            item['split_type'] = 'val'
        
        print(f"Split data: {len(train_data)} train, {len(val_data)} validation (from {original_count} total)")
        
        if len(train_data) == 0:
            raise ValueError("No training data found after split.")
        if len(val_data) == 0:
            raise ValueError("No validation data found after split.")
        
        # Auto-detect tour format if not explicitly set
        if not use_tour_format and len(train_data) > 0:
            # Check if first item has 'tour' key
            first_item = train_data[0]
            if 'tour' in first_item:
                use_tour_format = True
                print("Detected Tour format in data")
        
        # Limit number of samples if specified (applies to both train and val)
        if limit is not None and limit > 0:
            train_data = train_data[:limit]
            val_data = val_data[:limit]
            print(f"Limited to {len(train_data)} train and {len(val_data)} val samples")
        
        # Check if labels are missing and warn
        missing_labels_train = sum(1 for item in train_data if not item.get('label') or item.get('label') == 'unknown')
        missing_labels_val = sum(1 for item in val_data if not item.get('label') or item.get('label') == 'unknown')
        if missing_labels_train > 0:
            print(f"Warning: {missing_labels_train} training items are missing labels")
        if missing_labels_val > 0:
            print(f"Warning: {missing_labels_val} validation items are missing labels")
        
        print(f"Using {len(train_data)} training samples and {len(val_data)} validation samples")
        
        # Setup MLflow
        mlflow.set_tracking_uri(mlflow_tracking_uri)
        if mlflow_tracking_uri == "databricks":
            print("Using Databricks MLflow tracking")
        elif mlflow_tracking_uri.startswith("./") or (mlflow_tracking_uri.startswith("/") and mlflow_tracking_uri != "databricks"):
            print(f"Using local MLflow tracking ({mlflow_tracking_uri})")
        else:
            print(f"Using MLflow tracking URI: {mlflow_tracking_uri}")
        
        # Validate experiment name
        if not mlflow_experiment_name or str(mlflow_experiment_name).strip() == "" or str(mlflow_experiment_name) == "None":
            raise ValueError(f"Invalid experiment name: {mlflow_experiment_name}")
        
        experiment_to_use = str(mlflow_experiment_name).strip()
        
        # For Databricks, ensure we have an absolute workspace path
        if mlflow_tracking_uri == "databricks":
            # If it's not already an absolute path, convert it
            if not experiment_to_use.startswith("/"):
                # Convert simple name to Shared workspace path
                experiment_to_use = f"/Shared/{experiment_to_use}"
                print(f"Converted to Databricks workspace path: {experiment_to_use}")
        
        # Set experiment - MLflow will create it if it doesn't exist
        try:
            mlflow.set_experiment(experiment_to_use)
            print(f"Experiment: {experiment_to_use}")
        except Exception as e:
            # If set_experiment fails, try creating it explicitly
            print(f"Setting experiment failed, attempting to create: {experiment_to_use}")
            print(f"Error: {e}")
            try:
                client = mlflow.tracking.MlflowClient()
                experiment_id = client.create_experiment(experiment_to_use)
                mlflow.set_experiment(experiment_to_use)
                print(f"Created experiment: {experiment_to_use} (ID: {experiment_id})")
            except Exception as create_error:
                create_error_str = str(create_error).lower()
                # If creation fails due to parent directory, try alternative paths
                if "does not exist" in create_error_str or "parent directory" in create_error_str or "invalid experiment name" in create_error_str:
                    if mlflow_tracking_uri == "databricks":
                        # Extract just the experiment name
                        exp_name = experiment_to_use.split("/")[-1]
                        
                        # Try alternative paths
                        alternative_paths = [
                            f"/Shared/prompt-agent/{exp_name}",  # Simpler Shared path
                            f"/Users/{exp_name}",  # Direct Users path
                        ]
                        
                        success = False
                        for alt_path in alternative_paths:
                            try:
                                print(f"Trying alternative path: {alt_path}")
                                mlflow.set_experiment(alt_path)
                                experiment_to_use = alt_path
                                print(f"✓ Successfully using experiment: {experiment_to_use}")
                                success = True
                                break
                            except Exception as alt_error:
                                continue
                        
                        if not success:
                            # Provide helpful error message
                            print(f"\n❌ Could not create experiment. Databricks requires an absolute workspace path.")
                            print(f"\nAttempted path: {experiment_to_use}")
                            print(f"\nOptions to fix:")
                            print(f"  1. Create the directory structure in Databricks:")
                            print(f"     - Go to Databricks Workspace")
                            print(f"     - Navigate to /Shared/sdp/prompt-agent/")
                            print(f"     - Create the directory if it doesn't exist")
                            print(f"  2. Use a different experiment path:")
                            print(f"     --mlflow-experiment '/Users/<your-username>/{exp_name}'")
                            print(f"     --mlflow-experiment '/Shared/prompt-agent/{exp_name}'")
                            raise create_error
                    else:
                        raise
                else:
                    print(f"Error creating experiment: {create_error}")
                    raise
        
        current_prompt = initial_prompt
        best_f1 = 0.0
        best_prompt = initial_prompt
        best_metrics = None
        initial_metrics = None  # Store initial iteration metrics
        initial_prompt_for_diff = initial_prompt  # Store initial prompt for diff comparison
        
        print("\n" + "="*80)
        print("Starting Prompt Optimization")
        print("="*80)
        
        # Start MLflow run
        with mlflow.start_run(run_name=run_name) as run:
            run_id = run.info.run_id
            print(f"MLflow Run ID: {run_id}")
            
            # Initialize cumulative token and cost tracking
            total_prompt_tokens = 0
            total_completion_tokens = 0
            total_tokens = 0
            total_cost = 0.0
            total_requests = 0
            
            # Log initial parameters
            test_model_name = getattr(self.tester.llm, 'model_name', None) or getattr(self.tester.llm, 'model', 'unknown')
            improve_model_name = getattr(self.improver.llm, 'model_name', None) or getattr(self.improver.llm, 'model', 'unknown')
            
            mlflow.log_params({
                "max_iterations": max_iterations,
                "min_improvement_threshold": min_improvement_threshold,
                "target_f1": str(target_f1) if target_f1 else "None",
                "use_tour_format": str(use_tour_format),
                "test_model": str(test_model_name),
                "improve_model": str(improve_model_name),
                "data_path": labeled_data_path,
                "num_train_samples": len(train_data),
                "num_val_samples": len(val_data),
                "train_sample_percentage": 10,
                "limit": str(limit) if limit else "None",
                "original_num_samples": str(original_count)
            })
            
            for iteration in range(1, max_iterations + 1):
                print(f"\n--- Iteration {iteration} ---")
                
                # Sample 10% of train data randomly for testing (used for improvement)
                sample_size = max(1, int(len(train_data) * 0.1))
                train_sample = random.sample(train_data, min(sample_size, len(train_data)))
                print(f"Sampled {len(train_sample)} training samples ({100*len(train_sample)/len(train_data):.1f}%) for testing")
                
                # Test on validation data for metrics computation
                print(f"Testing current prompt on validation data ({len(val_data)} samples)...")
                val_results, val_metrics, val_test_cb = self.tester.test_prompt(
                    current_prompt, 
                    val_data,
                    use_tour_format=use_tour_format,
                    content_template=content_template,
                    max_concurrency=MAX_CONCURRENCY
                )
                
                # Test on sampled train data for improvement (track tokens/costs)
                print(f"Testing current prompt on sampled training data ({len(train_sample)} samples) for improvement...")
                train_results, train_metrics, train_test_cb = self.tester.test_prompt(
                    current_prompt, 
                    train_sample,
                    use_tour_format=use_tour_format,
                    content_template=content_template,
                    max_concurrency=MAX_CONCURRENCY
                )
                
                # Use validation metrics for reporting and comparison
                metrics = val_metrics
                results = val_results
                
                # Accumulate token usage and costs from both testing phases
                total_prompt_tokens += val_test_cb.prompt_tokens + train_test_cb.prompt_tokens
                total_completion_tokens += val_test_cb.completion_tokens + train_test_cb.completion_tokens
                total_tokens += val_test_cb.total_tokens + train_test_cb.total_tokens
                total_cost += val_test_cb.total_cost + train_test_cb.total_cost
                total_requests += val_test_cb.successful_requests + train_test_cb.successful_requests
                
                print(f"\nMetrics:")
                print(f"  Precision: {metrics.precision:.3f}")
                print(f"  Recall: {metrics.recall:.3f}")
                print(f"  F1 Score: {metrics.f1_score:.3f}")
                print(f"  TP: {metrics.true_positives}, TN: {metrics.true_negatives}")
                print(f"  FP: {metrics.false_positives}, FN: {metrics.false_negatives}")
                
                # Store initial iteration metrics for comparison
                if iteration == 1:
                    initial_metrics = metrics
                
                # Don't log per-iteration metrics as columns - only save confusion matrices as artifacts
                # We'll log initial iteration and best iteration metrics at the end
                
                # Create and save confusion matrix
                confusion_matrix_data = {
                    "iteration": iteration,
                    "true_positives": metrics.true_positives,
                    "true_negatives": metrics.true_negatives,
                    "false_positives": metrics.false_positives,
                    "false_negatives": metrics.false_negatives,
                    "total_samples": metrics.total_samples
                }
                
                # Save confusion matrix as JSON
                confusion_matrix_file = f"confusion_matrix_iteration_{iteration}.json"
                with open(confusion_matrix_file, 'w') as f:
                    json.dump(confusion_matrix_data, f, indent=2)
                mlflow.log_artifact(confusion_matrix_file, artifact_path="confusion_matrices")
                
                # Create confusion matrix visualization
                confusion_matrix_viz_file = f"confusion_matrix_iteration_{iteration}.png"
                self._create_confusion_matrix_plot(
                    metrics.true_positives,
                    metrics.true_negatives,
                    metrics.false_positives,
                    metrics.false_negatives,
                    confusion_matrix_viz_file,
                    iteration
                )
                mlflow.log_artifact(confusion_matrix_viz_file, artifact_path="confusion_matrices")
                
                # Create predictions DataFrame
                predictions_data = []
                for i, result in enumerate(results):
                    pred_item = {
                        "iteration": iteration,
                        "true_label": result.true_label,
                        "predicted_label": result.predicted_label,
                        "is_correct": result.is_correct,
                        "prediction_type": result.prediction_type
                    }
                    
                    # Add tour_id if available (use val_data for predictions)
                    if use_tour_format and i < len(val_data):
                        tour_item = val_data[i].get('tour', {})
                        if isinstance(tour_item, dict):
                            pred_item["tour_id"] = tour_item.get('tour_id', 'unknown')
                        else:
                            pred_item["tour_id"] = 'unknown'
                    else:
                        pred_item["tour_id"] = 'N/A'
                    
                    predictions_data.append(pred_item)
                
                # Save predictions for this iteration
                predictions_df = pd.DataFrame(predictions_data)
                predictions_file = f"predictions_iteration_{iteration}.json"
                predictions_df.to_json(predictions_file, orient="records", indent=2)
                mlflow.log_artifact(predictions_file, artifact_path="predictions")
                
                # Save prompt for this iteration
                prompt_file = f"prompt_iteration_{iteration}.txt"
                with open(prompt_file, 'w') as f:
                    f.write(current_prompt)
                mlflow.log_artifact(prompt_file, artifact_path="prompts")
                
                # Create and save diff file comparing with initial iteration
                diff_file = f"prompt_diff_iteration_{iteration}.html"
                if iteration == 1:
                    # For first iteration, create a diff showing it's the initial prompt
                    self._create_prompt_diff_html("", current_prompt, diff_file, iteration, is_initial=True)
                else:
                    # Compare current iteration with initial iteration
                    self._create_prompt_diff_html(initial_prompt_for_diff, current_prompt, diff_file, iteration)
                mlflow.log_artifact(diff_file, artifact_path="prompt_diffs")
                
                # Track history
                self.history.append({
                    'iteration': iteration,
                    'prompt': current_prompt,
                    'metrics': metrics,
                    'f1_score': metrics.f1_score,
                    'results': results
                })
                
                # Check if this is the best so far (use >= to ensure first iteration always sets best_metrics)
                if metrics.f1_score >= best_f1:
                    if metrics.f1_score > best_f1:
                        print(f"  ✓ New best F1 score!")
                    best_f1 = metrics.f1_score
                    best_prompt = current_prompt
                    best_metrics = metrics
                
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
                
                # Analyze errors and improve prompt using TRAIN data (skip on last iteration)
                if iteration < max_iterations:
                    print(f"\nAnalyzing errors from training data and improving prompt...")
                    # Use train_results for improvement (not val_results)
                    false_positives = [r for r in train_results if r.prediction_type == 'fp']
                    false_negatives = [r for r in train_results if r.prediction_type == 'fn']
                    correct_examples = [r for r in train_results if r.is_correct]
                    
                    # Use train_metrics for improvement context (but val_metrics for comparison)
                    improved_prompt, improve_cb = self.improver.analyze_and_improve(
                        current_prompt=current_prompt,
                        metrics=train_metrics,  # Use train metrics for improvement context
                        false_positives=false_positives,
                        false_negatives=false_negatives,
                        correct_examples=correct_examples,
                        iteration=iteration
                    )
                    
                    # Accumulate token usage and costs from improvement
                    total_prompt_tokens += improve_cb.prompt_tokens
                    total_completion_tokens += improve_cb.completion_tokens
                    total_tokens += improve_cb.total_tokens
                    total_cost += improve_cb.total_cost
                    total_requests += improve_cb.successful_requests
                    
                    current_prompt = improved_prompt
                    print(f"Prompt updated. Proceeding to next iteration...")
                
                # Don't log per-iteration token metrics as columns - only log final totals at the end
            
            # Create final predictions.json with all iterations
            all_predictions = []
            for hist_item in self.history:
                iteration_num = hist_item['iteration']
                results = hist_item.get('results', [])
                
                for i, result in enumerate(results):
                    pred_item = {
                        "iteration": iteration_num,
                        "tour_id": "unknown",
                        "true_label": result.true_label,
                        "predicted_label": result.predicted_label,
                        "is_correct": result.is_correct,
                        "prediction_type": result.prediction_type
                    }
                    
                    # Add tour_id if available (use val_data for final predictions)
                    if use_tour_format and i < len(val_data):
                        tour_item = val_data[i].get('tour', {})
                        if isinstance(tour_item, dict):
                            pred_item["tour_id"] = tour_item.get('tour_id', 'unknown')
                    
                    all_predictions.append(pred_item)
            
            # Save final predictions.json
            final_predictions_df = pd.DataFrame(all_predictions)
            final_predictions_file = "predictions.json"
            final_predictions_df.to_json(final_predictions_file, orient="records", indent=2)
            mlflow.log_artifact(final_predictions_file)
            
            # Log initial iteration metrics (for comparison with best)
            if initial_metrics:
                mlflow.log_metrics({
                    "initial_precision": initial_metrics.precision,
                    "initial_recall": initial_metrics.recall,
                    "initial_f1_score": initial_metrics.f1_score,
                    "initial_true_positives": initial_metrics.true_positives,
                    "initial_true_negatives": initial_metrics.true_negatives,
                    "initial_false_positives": initial_metrics.false_positives,
                    "initial_false_negatives": initial_metrics.false_negatives,
                })
            
            # Log best iteration metrics
            if best_metrics:
                # Find which iteration had the best metrics
                best_iteration_num = None
                for hist_item in self.history:
                    if hist_item['f1_score'] == best_f1:
                        best_iteration_num = hist_item['iteration']
                        break
                
                mlflow.log_metrics({
                    "best_iteration": best_iteration_num if best_iteration_num else iteration,
                    "best_precision": best_metrics.precision,
                    "best_recall": best_metrics.recall,
                    "best_f1_score": best_f1,
                    "best_true_positives": best_metrics.true_positives,
                    "best_true_negatives": best_metrics.true_negatives,
                    "best_false_positives": best_metrics.false_positives,
                    "best_false_negatives": best_metrics.false_negatives,
                })
            
            # Log final cumulative token and cost metrics
            mlflow.log_metrics({
                "total_prompt_tokens": total_prompt_tokens,
                "total_completion_tokens": total_completion_tokens,
                "total_tokens": total_tokens,
                "total_cost": total_cost,
                "total_requests": total_requests,
                "cost_per_tour": total_cost / (len(val_data) + len(train_data)) if (len(val_data) + len(train_data)) > 0 else 0.0,
                "tokens_per_tour": total_tokens / (len(val_data) + len(train_data)) if (len(val_data) + len(train_data)) > 0 else 0.0,
            })
            
            # Save best prompt
            if best_metrics:
                best_prompt_file = "best_prompt.txt"
                with open(best_prompt_file, 'w') as f:
                    f.write(best_prompt)
                mlflow.log_artifact(best_prompt_file)
            
            print("\n" + "="*80)
            print("Optimization Complete")
            print("="*80)
            if best_metrics:
                print(f"\nBest F1 Score: {best_f1:.3f}")
                print(f"Best Precision: {best_metrics.precision:.3f}")
                print(f"Best Recall: {best_metrics.recall:.3f}")
            else:
                print("\nNo metrics recorded.")
            print(f"\nMLflow Run ID: {run_id}")
            print(f"View results at: {mlflow.get_tracking_uri()}")
            
            # Clean up temporary files
            for i in range(1, iteration + 1):
                try:
                    os.remove(f"predictions_iteration_{i}.json")
                    os.remove(f"prompt_iteration_{i}.txt")
                    os.remove(f"confusion_matrix_iteration_{i}.json")
                    os.remove(f"confusion_matrix_iteration_{i}.png")
                    os.remove(f"prompt_diff_iteration_{i}.html")
                except FileNotFoundError:
                    pass
            
            return {
                'best_prompt': best_prompt,
                'best_metrics': best_metrics,
                'history': self.history,
                'final_iteration': iteration,
                'mlflow_run_id': run_id
            }
