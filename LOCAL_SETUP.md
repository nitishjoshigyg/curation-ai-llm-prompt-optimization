# Local Setup for Testing Tour Data Loader

This guide shows how to run the tour data loader locally using Spark Connect to connect to Databricks.

## Prerequisites

1. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

2. **Set up Databricks authentication:**
   - You need a Databricks token
   - You need access to a Spark Connect cluster (or create one)

## Option 1: Quick Setup (if you have a cluster)

If you already have a Spark Connect cluster ID:

```bash
export DATABRICKS_TOKEN="<your-databricks-token>"
export CLUSTER_ID="<your-cluster-id>"
export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=${DATABRICKS_TOKEN};x-databricks-cluster-id=${CLUSTER_ID}"
```

Then run:
```bash
python test_tour_loader.py
```

## Option 2: Use Curation-AI Setup Script

If you have access to the curation-ai repository, you can use their script to create/start a cluster:

```bash
# From the curation-ai repo directory
export DATABRICKS_TOKEN="<your-token>"
export DATABRICKS_HOST="https://dbc-d10db17d-b6c4.cloud.databricks.com/"

# Create/start cluster and generate .envrc.spark-connect file
python llm_curation_checks/scripts/start_spark_connect_cluser.py

# Source the generated file
source .envrc.spark-connect

# Now run the test
cd /path/to/Prompt\ Agent
python test_tour_loader.py
```

## Option 3: Manual Cluster Setup

1. **Create a Spark Connect cluster in Databricks:**
   - Go to Databricks → Compute → Create
   - Access mode: `Dedicated` (Single user)
   - Databricks Runtime Version: `15.4` or higher
   - Instance profile: `databricks-tropic-prod`
   - Note the cluster ID from the URL

2. **Set environment variables:**
   ```bash
   export DATABRICKS_TOKEN="<your-token>"
   export CLUSTER_ID="<cluster-id>"
   export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=${DATABRICKS_TOKEN};x-databricks-cluster-id=${CLUSTER_ID}"
   ```

3. **Run the test:**
   ```bash
   python test_tour_loader.py
   ```

## Getting Databricks Token

You can get your Databricks token from:
- Databricks UI: User Settings → Access Tokens → Generate New Token
- Or from AWS secrets (if you have access):
  ```bash
  export DATABRICKS_TOKEN=$(AWS_PROFILE=testing/developer \
    aws secretsmanager get-secret-value \
    --secret-id service/curation-ai/databricks --query SecretString --output text | jq .DATABRICKS_TOKEN -r)
  ```

## Testing

Once `SPARK_REMOTE` is set, run:

```bash
python test_tour_loader.py
```

This will:
1. Connect to Databricks via Spark Connect
2. Fetch tour data for curation_id = 6
3. Display the structure and statistics
4. Cache results to `/tmp/tour_data_curation_6.json`

## Troubleshooting

**Error: SPARK_REMOTE not set**
- Make sure you've exported the `SPARK_REMOTE` environment variable
- Check that it's in the format: `sc://host:port/;token=...;x-databricks-cluster-id=...`

**Error: Cannot connect to cluster**
- Make sure the cluster is running (check in Databricks UI)
- Verify your token is valid
- Check that the cluster ID is correct

**Error: Module not found**
- Install dependencies: `pip install pyspark delta-spark`
