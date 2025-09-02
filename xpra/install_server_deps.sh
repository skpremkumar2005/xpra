#!/bin/bash

echo "🖥️ Installing server dependencies for browser automation..."

# Update system packages
sudo apt update

# Install Xpra
echo "📺 Installing Xpra..."
sudo apt install -y xpra

# Install browser dependencies for Playwright
echo "🌐 Installing browser dependencies..."
sudo apt install -y \
    libnss3 \
    libnspr4 \
    libatk-bridge2.0-0 \
    libdrm2 \
    libxkbcommon0 \
    libxcomposite1 \
    libxdamage1 \
    libxrandr2 \
    libgbm1 \
    libxss1 \
    libasound2 \
    libatspi2.0-0 \
    libgtk-3-0 \
    xvfb \
    x11-utils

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

# Install Python dependencies
echo "🐍 Installing Python dependencies..."
pip install -r requirements.txt

# Install browser-use from the parent directory if it exists
if [ -d "../browser-use" ]; then
    echo "🌐 Installing browser-use from local directory..."
    pip install -e ../browser-use
fi

# Install Playwright browsers
echo "🎭 Installing Playwright browsers..."
playwright install
playwright install-deps

# Create systemd service file
echo "⚙️ Creating systemd service..."
sudo tee /etc/systemd/system/browser-automation.service > /dev/null <<EOF
[Unit]
Description=Browser Automation FastAPI Server
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
Environment=PATH=$(pwd)/venv/bin:/usr/local/bin:/usr/bin:/bin
ExecStart=$(pwd)/venv/bin/python server.py
Restart=always
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
EOF

# Reload systemd
sudo systemctl daemon-reload

echo "✅ Server setup complete!"
echo ""
echo "To start the service:"
echo "  sudo systemctl enable browser-automation"
echo "  sudo systemctl start browser-automation"
echo ""
echo "To check status:"
echo "  sudo systemctl status browser-automation"
echo ""
echo "To view logs:"
echo "  sudo journalctl -u browser-automation -f"
