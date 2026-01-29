# Quick Databricks MLflow Setup

Since you already have `DATABRICKS_HOST` set, you just need one more thing!

## What You Need

You already have:
- ✅ `DATABRICKS_HOST=https://dbc-d10db17d-b6c4.cloud.databricks.com/`

You need:
- ⚠️ `DATABRICKS_TOKEN` - Your Databricks personal access token

## Quick Setup (2 minutes)

### Step 1: Get Your Databricks Token

1. **Open Databricks**: Go to https://dbc-d10db17d-b6c4.cloud.databricks.com
2. **User Settings**: Click your user icon (top right) → **User Settings**
3. **Access Tokens**: Click the **Access Tokens** tab
4. **Generate Token**: Click **Generate New Token**
5. **Configure**:
   - Comment: "MLflow local development" (or any name)
   - Lifetime: Set expiration or leave blank for no expiration
6. **Copy Token**: Click **Generate** and **copy the token immediately** (you won't see it again!)

### Step 2: Set Environment Variable

```bash
export DATABRICKS_TOKEN="dapi1234567890abcdef..."  # Paste your token here
```

### Step 3: Verify Setup

```bash
# Check both are set
echo $DATABRICKS_HOST
echo $DATABRICKS_TOKEN

# Should output:
# https://dbc-d10db17d-b6c4.cloud.databricks.com/
# dapi1234567890abcdef...
```

### Step 4: Run Your Code

```bash
python prompt_optimizer.py \
    --data /tmp/tour_data_curation_6.json \
    --prompt my_prompt.txt \
    --use-tour-format \
    --max-iterations 5 \
    --run-name test-run-1 \
    --limit 5
```

**Note:** By default, results are automatically uploaded to Databricks MLflow at `/Shared/sdp/prompt-agent/experiments`. No need to specify `--mlflow-tracking-uri` or `--mlflow-experiment`!
```

## Make It Permanent (Optional)

To avoid setting the token every time you open a new terminal, add it to your shell profile:

**For zsh (default on macOS):**
```bash
echo 'export DATABRICKS_TOKEN="dapi..."' >> ~/.zshrc
source ~/.zshrc
```

**For bash:**
```bash
echo 'export DATABRICKS_TOKEN="dapi..."' >> ~/.bashrc
source ~/.bashrc
```

## Troubleshooting

### "Unable to infer Databricks workspace"
- Make sure both `DATABRICKS_HOST` and `DATABRICKS_TOKEN` are set
- Check: `echo $DATABRICKS_HOST && echo $DATABRICKS_TOKEN`

### "Invalid access token"
- Your token may have expired
- Generate a new token and update `DATABRICKS_TOKEN`

### "Permission denied"
- Make sure your token has permissions to write to the experiment path
- Check that you have access to `/Shared/sdp/prompt-agent/experiments` (or your chosen path)

## That's It!

Once `DATABRICKS_TOKEN` is set, you're ready to use Databricks MLflow! 🎉
