"""
Example usage of the Prompt Optimizer
"""

import os
from optimizer import PromptOptimizer

# Set your OpenAI API key
os.environ["OPENAI_API_KEY"] = "your-api-key-here"

# Example initial prompt
initial_prompt = """You are a content moderator. Determine if the given text follows the community guidelines.

Guidelines:
- No hate speech or discrimination
- No personal attacks or harassment
- No spam or promotional content
- Must be respectful and constructive

Respond with "yes" if the text follows the guidelines, "no" if it violates them."""

# Example: Create a simple CSV for testing
# In practice, you would have your own labeled data
example_data = """input,label
"This is a respectful comment that contributes to the discussion",yes
"I hate you and everyone like you",no
"Check out my amazing product at example.com!",no
"Great point! I agree with your analysis.",yes
"You're an idiot and your opinion is worthless",no"""

# Save example data
with open("example_data.csv", "w") as f:
    f.write(example_data)

# Initialize optimizer
optimizer = PromptOptimizer(
    test_model="gpt-4o-mini",
    improve_model="gpt-4o"
)

# Run optimization
print("Starting optimization...")
results = optimizer.optimize(
    initial_prompt=initial_prompt,
    labeled_data_path="example_data.csv",
    max_iterations=5,
    target_f1=0.95,
    min_improvement_threshold=0.01
)

# Print results
print("\n" + "="*80)
print("OPTIMIZATION RESULTS")
print("="*80)
print(f"\nBest F1 Score: {results['best_metrics'].f1_score:.3f}")
print(f"Best Precision: {results['best_metrics'].precision:.3f}")
print(f"Best Recall: {results['best_metrics'].recall:.3f}")
print(f"\nBest Prompt:\n{results['best_prompt']}")
