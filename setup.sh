#!/bin/bash
# Quick setup script for Prompt Agent project

set -e  # Exit on error

echo "🚀 Setting up Prompt Agent project..."
echo ""

# Check if poetry is installed
if ! command -v poetry &> /dev/null; then
    echo "❌ Poetry is not installed!"
    echo ""
    echo "Install Poetry with one of these methods:"
    echo "  curl -sSL https://install.python-poetry.org | python3 -"
    echo "  pip install poetry"
    echo "  brew install poetry  # macOS"
    echo ""
    exit 1
fi

echo "✅ Poetry found: $(poetry --version)"
echo ""

# Install dependencies
echo "📦 Installing dependencies..."
poetry install

echo ""
echo "✅ Dependencies installed!"
echo ""

# Check if SPARK_REMOTE is set (for Spark Connect)
if [ -z "$SPARK_REMOTE" ]; then
    echo "⚠️  SPARK_REMOTE not set"
    echo ""
    echo "To use Spark Connect (for tour_data_loader), set:"
    echo '  export SPARK_REMOTE="sc://dbc-d10db17d-b6c4.cloud.databricks.com:443/;token=<token>;x-databricks-cluster-id=<cluster-id>"'
    echo ""
    echo "See LOCAL_SETUP.md for details"
    echo ""
else
    echo "✅ SPARK_REMOTE is set"
    echo ""
fi

echo "🎉 Setup complete!"
echo ""
echo "Next steps:"
echo "  1. Activate Poetry shell:"
echo "     poetry shell"
echo ""
echo "  2. Run tests:"
echo "     python test_tour_loader.py"
echo ""
echo "  3. Or run without shell:"
echo "     poetry run python test_tour_loader.py"
echo ""
