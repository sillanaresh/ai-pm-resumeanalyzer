#!/bin/bash
# One-click launcher for AI PM Resume Analyzer Web App

clear
echo "╔════════════════════════════════════════════════════════╗"
echo "║   AI PM Resume Analyzer - Web Application             ║"
echo "║   🚀 Starting up...                                    ║"
echo "╚════════════════════════════════════════════════════════╝"
echo ""

# Navigate to webapp directory
cd webapp

# Check if Docker is available
if command -v docker-compose &> /dev/null; then
    echo "🐳 Docker detected! Would you like to use Docker? (recommended)"
    echo ""
    echo "1) Yes - Use Docker (easiest, works everywhere)"
    echo "2) No - Use Python directly"
    echo ""
    read -p "Choice (1 or 2): " choice

    if [ "$choice" == "1" ]; then
        echo ""
        echo "🐳 Starting with Docker..."
        cd ..
        docker-compose up --build
        exit 0
    fi
fi

# Use Python method
echo ""
echo "🐍 Starting with Python..."
echo ""

./start.sh
