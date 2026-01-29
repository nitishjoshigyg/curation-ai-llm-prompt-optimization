# Quick Start - Test Curation ID = 6

## Step 1: Install Dependencies

```bash
pip install pyspark delta-spark
```

## Step 2: Set Up Spark Connect

You need to connect to Databricks using Spark Connect. Set the `SPARK_REMOTE` environment variable:

```bash
export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=<your-databricks-token>;x-databricks-cluster-id=<cluster-id>"
```

**To get your token and cluster ID:**

1. **Get Databricks Token:**
   - Go to Databricks → User Settings → Access Tokens → Generate New Token
   - Or if you have access: `databricks secrets get-secret data-products <secret-name>`

2. **Get/Create Cluster ID:**
   - Option A: Use an existing Spark Connect cluster (get ID from cluster URL)
   - Option B: Use the curation-ai script to create one:
     ```bash
     cd /path/to/curation-ai
     export DATABRICKS_TOKEN="<token>"
     export DATABRICKS_HOST="https://dbc-d10db17d-b6c4.cloud.databricks.com/"
     python llm_curation_checks/scripts/start_spark_connect_cluser.py
     source .envrc.spark-connect  # This sets SPARK_REMOTE
     ```

## Step 3: Run the Test

```bash
cd "/Users/nitish.joshi/Desktop/Prompt Agent"
python test_tour_loader.py
```

## What It Does

- Connects to Databricks via Spark Connect
- Fetches all tour data for `curation_id = 6`
- Displays:
  - Number of tours loaded
  - Structure of first record
  - Statistics (texts, options, etc.)
  - Sample tour IDs
- Caches results to `/tmp/tour_data_curation_6.json`

## Example Output

```
Loading tour data for curation_id = 6...
Successfully loaded 150 tour records

FIRST RECORD STRUCTURE:
Top-level keys: ['tour_id', 'master_language_id', 'cancellation_policy_type', ...]

Key fields:
  tour_id: 12345
  category: tour
  ...

Array fields:
  texts: 3 items
  options: 2 items
  ...
```

## Troubleshooting

See `LOCAL_SETUP.md` for detailed troubleshooting.
