#!/bin/bash
# Setup script for Spark Connect to Databricks
# This script helps you set up the SPARK_REMOTE environment variable

echo "Setting up Spark Connect for local development..."
echo ""

# Check if DATABRICKS_TOKEN is set
if [ -z "$DATABRICKS_TOKEN" ]; then
    echo "DATABRICKS_TOKEN not set. Please set it:"
    echo "  export DATABRICKS_TOKEN='<your-databricks-token>'"
    echo ""
    echo "Or get it from Databricks secrets:"
    echo "  export DATABRICKS_TOKEN=\$(databricks secrets get-secret data-products sdp-curation-ai-dev-openai-eu-api-key | jq -r '.value' | base64 --decode)"
    exit 1
fi

# Check if DATABRICKS_HOST is set
if [ -z "$DATABRICKS_HOST" ]; then
    echo "DATABRICKS_HOST not set. Using default..."
    export DATABRICKS_HOST="https://dbc-d10db17d-b6c4.cloud.databricks.com/"
fi

# Check if CLUSTER_ID is set
if [ -z "$CLUSTER_ID" ]; then
    echo "CLUSTER_ID not set."
    echo "Please set it to your Spark Connect cluster ID:"
    echo "  export CLUSTER_ID='<your-cluster-id>'"
    echo ""
    echo "Or create/start a cluster using the curation-ai script:"
    echo "  python llm_curation_checks/scripts/start_spark_connect_cluser.py"
    exit 1
fi

# Set SPARK_REMOTE
export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=${DATABRICKS_TOKEN};x-databricks-cluster-id=${CLUSTER_ID}"

echo "SPARK_REMOTE has been set!"
echo ""
echo "To use it in your current shell, run:"
echo "  source $0"
echo ""
echo "Or manually set:"
echo "  export SPARK_REMOTE=\"$SPARK_REMOTE\""
echo ""
echo "Then run your test script:"
echo "  python test_tour_loader.py"
