# Using Prompt Files

The `prompt_optimizer.py` script accepts prompts either as:
1. **A file path** (recommended for longer prompts)
2. **A direct string** (for quick testing)

## Creating a Prompt File

1. **Create a text file** with your prompt (e.g., `my_prompt.txt`)

2. **Write your prompt** in the file. Example:

```
You are a content moderator. Determine if the given text follows the community guidelines.

Guidelines:
- No hate speech or discrimination
- No personal attacks or harassment
- No spam or promotional content
- Must be respectful and constructive

Respond with "yes" if the text follows the guidelines, "no" if it violates them.
```

3. **Save the file** in your project directory

## Using the Prompt File

### Basic Usage

```bash
poetry shell
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt my_prompt.txt \
    --max-iterations 10
```

### With Output File

```bash
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt my_prompt.txt \
    --target-f1 0.95 \
    --output results.json
```

### Using Direct String (Alternative)

If you prefer to pass the prompt directly:

```bash
python prompt_optimizer.py \
    --data labeled_data.csv \
    --prompt "You are a content moderator. Determine if..." \
    --max-iterations 10
```

## Template Files

- **`prompt_template.txt`** - Example prompt template
- **`my_prompt.txt`** - Template for your own prompt (edit this file)

## Tips

1. **Use a file for longer prompts** - Easier to edit and version control
2. **Keep prompts clear and specific** - The optimizer will improve them, but a good starting point helps
3. **Include examples if helpful** - The optimizer can use them to understand your intent
4. **Save optimized prompts** - After optimization, save the best prompt to a new file for future use

## Example Workflow

1. Create/edit `my_prompt.txt` with your initial prompt
2. Run optimization:
   ```bash
   python prompt_optimizer.py --data data.csv --prompt my_prompt.txt --output results.json
   ```
3. Review the optimized prompt in the output
4. Save the best prompt to `optimized_prompt.txt` for production use
