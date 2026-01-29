#!/bin/bash

# Instagram & Website Analyzer - Run Script

echo "=================================="
echo "Instagram & Website Analyzer API"
echo "=================================="
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install dependencies
echo "📥 Installing dependencies..."
pip install -q -r requirements.txt

# Run the application
echo "🚀 Starting API on port 4999..."
echo ""
echo "API will be available at:"
echo "  - http://localhost:4999"
echo "  - http://localhost:4999/docs (Swagger UI)"
echo ""

cd app && python main.py
