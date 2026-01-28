#!/usr/bin/env python3
"""
Quick start script for Prompt Optimizer
Demonstrates how to use the system programmatically
"""

import os
import sys
from prompt_optimizer import PromptOptimizer

def main():
    # Check for API key
    if not os.getenv("OPENAI_API_KEY"):
        print("ERROR: OPENAI_API_KEY environment variable not set")
        print("Please set it with: export OPENAI_API_KEY='your-key-here'")
        sys.exit(1)
    
    # Example: You would replace these with your actual data
    print("="*80)
    print("Prompt Optimizer - Quick Start")
    print("="*80)
    print("\nThis script demonstrates how to use the Prompt Optimizer.")
    print("Make sure you have:")
    print("  1. A CSV file with 'input' and 'label' columns")
    print("  2. An initial prompt")
    print("  3. OPENAI_API_KEY environment variable set")
    print("\nExample usage:")
    print('  python prompt_optimizer.py --data your_data.csv --prompt "Your prompt here"')
    print("\nOr use programmatically:")
    print("  from prompt_optimizer import PromptOptimizer")
    print("  optimizer = PromptOptimizer()")
    print("  results = optimizer.optimize(initial_prompt, 'data.csv')")
    print("\n" + "="*80)

if __name__ == "__main__":
    main()
