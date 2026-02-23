#!/bin/bash

# Bifocal Lens API - Quick Start Script
# This script helps you quickly set up and run the Bifocal Lens API

set -e

echo "=============================================="
echo "  Bifocal Lens API - Quick Start"
echo "=============================================="
echo ""

# Check if Python 3 is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    echo "Please install Python 3.8 or higher"
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if pip is installed
if ! command -v pip3 &> /dev/null; then
    echo "❌ Error: pip3 is not installed"
    echo "Installing pip..."
    sudo apt-get update
    sudo apt-get install -y python3-pip
fi

echo "✓ pip3 found"

# Create virtual environment if it doesn't exist
if [ ! -d "venv" ]; then
    echo ""
    echo "Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo ""
echo "Activating virtual environment..."
source venv/bin/activate
echo "✓ Virtual environment activated"

# Install dependencies
echo ""
echo "Installing dependencies..."
pip install --upgrade pip
pip install -r requirements.txt
echo "✓ Dependencies installed"

# Create necessary directories
echo ""
echo "Creating directories..."
mkdir -p uploads outputs configs
echo "✓ Directories created"

# Create example config if it doesn't exist
if [ ! -f "configs/bifocal_config.json" ]; then
    cp bifocal_config_example.json configs/bifocal_config.json
    echo "✓ Example configuration copied"
fi

# Check if port 5000 is available
if lsof -Pi :5000 -sTCP:LISTEN -t >/dev/null 2>&1 ; then
    echo ""
    echo "⚠️  Warning: Port 5000 is already in use"
    echo "Please stop the service using port 5000 or modify the port in flask_api.py"
    read -p "Continue anyway? (y/n) " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi

echo ""
echo "=============================================="
echo "  Setup Complete!"
echo "=============================================="
echo ""
echo "Choose an option:"
echo ""
echo "1. Test with webcam (standalone)"
echo "2. Start API server (Flask development)"
echo "3. Start API server (Gunicorn production)"
echo "4. Run API tests"
echo "5. Exit"
echo ""
read -p "Enter your choice (1-5): " choice

case $choice in
    1)
        echo ""
        echo "Starting webcam test..."
        echo "Press 't' to toggle bifocal types"
        echo "Press 's' to save configuration"
        echo "Press ESC to exit"
        echo ""
        python3 bifocal_processor.py
        ;;
    2)
        echo ""
        echo "Starting Flask development server..."
        echo "API will be available at: http://localhost:5000"
        echo "Press Ctrl+C to stop"
        echo ""
        python3 flask_api.py
        ;;
    3)
        echo ""
        echo "Starting Gunicorn production server..."
        echo "API will be available at: http://localhost:5000"
        echo "Press Ctrl+C to stop"
        echo ""
        gunicorn -w 4 -b 0.0.0.0:5000 --timeout 120 flask_api:app
        ;;
    4)
        echo ""
        echo "Running API tests..."
        python3 test_client.py basic
        ;;
    5)
        echo ""
        echo "Exiting..."
        exit 0
        ;;
    *)
        echo ""
        echo "Invalid choice. Exiting..."
        exit 1
        ;;
esac

echo ""
echo "=============================================="
echo "  Thanks for using Bifocal Lens API!"
echo "=============================================="
