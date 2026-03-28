#!/bin/bash
# SysWatch Installation Script
set -e

echo "🔧 Installing SysWatch..."

# Check Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3.10+ required"
    exit 1
fi

# Create virtual environment 
python3 -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Create systemd service
sudo tee /etc/systemd/system/syswatch.service > /dev/null << 'EOF'
[Unit]
Description=SysWatch System Monitor
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$(pwd)
ExecStart=$(pwd)/.venv/bin/python -m src.main dashboard --port 9000
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

echo "✅ SysWatch installed!"
echo "   Start: sudo systemctl start syswatch"
echo "   Enable: sudo systemctl enable syswatch"
echo "   Dashboard: http://localhost:9000"
