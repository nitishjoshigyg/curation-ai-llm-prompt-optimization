"""
Configuration file for Prompt Optimizer.
Centralized settings for models, temperatures, and other parameters.
"""

# OpenAI Model Configuration
# Models available: gpt-4o, gpt-4o-mini, gpt-4-turbo, gpt-3.5-turbo, etc.

# Model for testing prompts against data (runs many times, should be fast/cheap)
TEST_MODEL = "gpt-4.1"

# Model for improving prompts (runs once per iteration, can be more powerful)
IMPROVE_MODEL = "gpt-5.1"

# Temperature settings
TEST_TEMPERATURE = 0.0  # Low temperature for consistent testing
IMPROVE_TEMPERATURE = 0.7  # Higher temperature for creative improvements

# Parallel processing configuration
MAX_CONCURRENCY = 32  # Maximum parallel LLM calls for batch processing
