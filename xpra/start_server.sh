#!/bin/bash

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "❌ Virtual environment not found. Run ./setup_venv.sh first"
    exit 1
fi

# Activate virtual environment
echo "🔋 Activating virtual environment..."
source venv/bin/activate

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "⚠️ .env file not found. Creating a template..."
    cat > .env << EOF
# Azure OpenAI Configuration
AZURE_OPENAI_API_KEY=your_api_key_here
AZURE_OPENAI_ENDPOINT=your_endpoint_here
AZURE_OPENAI_DEPLOYMENT=your_deployment_here
AZURE_OPENAI_API_VERSION=2024-02-15-preview

# Server Configuration
HOST=0.0.0.0
PORT=8000
WORKERS=1
EOF
    echo "📝 Please edit .env file with your Azure OpenAI credentials"
fi

# Start the server
echo "🚀 Starting FastAPI server..."
python server.py
