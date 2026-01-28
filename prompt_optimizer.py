"""
CLI entry point for the Agentic Prompt Optimizer.
"""

import os
import json
import argparse

from optimizer import PromptOptimizer


def main():
    """Main entry point for the prompt optimizer."""
    parser = argparse.ArgumentParser(description="Agentic Prompt Optimizer for Binary Classification")
    parser.add_argument("--data", type=str, required=True, help="Path to CSV file with 'input' and 'label' columns")
    parser.add_argument("--prompt", type=str, required=True, help="Initial prompt as string or path to prompt file")
    parser.add_argument("--max-iterations", type=int, default=10, help="Maximum number of iterations")
    parser.add_argument("--target-f1", type=float, default=None, help="Target F1 score (stops if reached)")
    parser.add_argument("--min-improvement", type=float, default=0.01, help="Minimum F1 improvement to continue")
    parser.add_argument("--test-model", type=str, default="gpt-4o-mini", help="Model for testing prompts")
    parser.add_argument("--improve-model", type=str, default="gpt-4o", help="Model for improving prompts")
    parser.add_argument("--output", type=str, default=None, help="Output file for results (JSON)")
    
    args = parser.parse_args()
    
    # Check for OpenAI API key
    if not os.getenv("OPENAI_API_KEY"):
        print("Error: OPENAI_API_KEY environment variable not set")
        return
    
    # Load prompt
    if os.path.isfile(args.prompt):
        with open(args.prompt, 'r') as f:
            initial_prompt = f.read()
    else:
        initial_prompt = args.prompt
    
    # Create optimizer
    optimizer = PromptOptimizer(
        test_model=args.test_model,
        improve_model=args.improve_model
    )
    
    # Run optimization
    results = optimizer.optimize(
        initial_prompt=initial_prompt,
        labeled_data_path=args.data,
        max_iterations=args.max_iterations,
        min_improvement_threshold=args.min_improvement,
        target_f1=args.target_f1
    )
    
    # Save results if output path provided
    if args.output:
        output_data = {
            'best_prompt': results['best_prompt'],
            'best_metrics': {
                'precision': results['best_metrics'].precision,
                'recall': results['best_metrics'].recall,
                'f1_score': results['best_metrics'].f1_score,
                'true_positives': results['best_metrics'].true_positives,
                'true_negatives': results['best_metrics'].true_negatives,
                'false_positives': results['best_metrics'].false_positives,
                'false_negatives': results['best_metrics'].false_negatives,
            },
            'history': [
                {
                    'iteration': h['iteration'],
                    'f1_score': h['f1_score'],
                    'precision': h['metrics'].precision,
                    'recall': h['metrics'].recall,
                }
                for h in results['history']
            ]
        }
        with open(args.output, 'w') as f:
            json.dump(output_data, f, indent=2)
        print(f"\nResults saved to {args.output}")
    
    # Print best prompt
    print("\n" + "="*80)
    print("Best Prompt:")
    print("="*80)
    print(results['best_prompt'])


if __name__ == "__main__":
    main()
