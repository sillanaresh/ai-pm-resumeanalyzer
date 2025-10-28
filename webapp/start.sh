#!/bin/bash
# Startup script for AI PM Resume Analyzer Web App

echo "🚀 Starting AI PM Resume Analyzer Web App..."
echo ""

# Check if we're in the right directory
if [ ! -f "backend/main.py" ]; then
    echo "❌ Error: Please run this script from the webapp directory"
    exit 1
fi

# Check Python version
PYTHON_CMD="python3"
if ! command -v $PYTHON_CMD &> /dev/null; then
    echo "❌ Error: Python 3 is not installed"
    exit 1
fi

echo "✅ Python found: $($PYTHON_CMD --version)"
echo ""

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "📦 Creating virtual environment..."
    $PYTHON_CMD -m venv venv
fi

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/bin/activate

# Install/update dependencies
echo "📥 Installing dependencies..."
pip install -q --upgrade pip
pip install -q -r requirements.txt

echo ""
echo "✨ All dependencies installed!"
echo ""

# Check if .env file exists
if [ ! -f "../.env" ]; then
    echo "⚠️  No .env file found. You'll need to configure API keys through the web interface."
    echo ""
fi

# Start the server
echo "🌐 Starting web server..."
echo "📍 Open your browser to: http://localhost:8080"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

cd backend && $PYTHON_CMD main.py
