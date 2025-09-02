#!/bin/bash

echo "🔧 Setting up virtual environment for Xpra FastAPI server..."

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "🔋 Activating virtual environment..."
source venv/bin/activate

# Upgrade pip
echo "⬆️ Upgrading pip..."
pip install --upgrade pip

# Install requirements
echo "📚 Installing requirements..."
pip install -r requirements.txt

# Install browser-use from parent directory if it exists
if [ -d "../browser-use" ]; then
    echo "🌐 Installing browser-use from local directory..."
    pip install -e ../browser-use
else
    echo "⚠️ browser-use directory not found, installing from PyPI..."
    pip install browser-use
fi

# Install Playwright browsers
echo "🎭 Installing Playwright browsers..."
playwright install

echo "✅ Virtual environment setup complete!"
echo ""
echo "To activate the environment in the future, run:"
echo "  source venv/bin/activate"
echo ""
echo "To start the server:"
echo "  python server.py"
