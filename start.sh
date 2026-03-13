#!/bin/bash

# YouTube Focus Feed - Startup Script

echo "🎥 Starting YouTube Focus Feed..."
echo ""

# Check if Python is available
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is required but not installed."
    echo "Please install Python 3.8 or higher."
    exit 1
fi

# Check if pip is available
if ! command -v pip3 &> /dev/null; then
    echo "❌ pip3 is required but not found."
    echo "Please install pip for Python 3."
    exit 1
fi

# Install dependencies if requirements.txt is newer than a flag file
if [[ ! -f .deps_installed ]] || [[ requirements.txt -nt .deps_installed ]]; then
    echo "📦 Installing/updating dependencies..."
    pip3 install -r requirements.txt
    if [ $? -eq 0 ]; then
        touch .deps_installed
        echo "✅ Dependencies installed successfully"
    else
        echo "❌ Failed to install dependencies"
        exit 1
    fi
fi

# Create data directory if it doesn't exist
mkdir -p data

# Copy example config if no config exists
if [[ ! -f data/config.json ]] && [[ -f config.json.example ]]; then
    echo "📝 Creating initial configuration..."
    cp config.json.example data/config.json
    echo "⚠️  Please edit data/config.json with your Google API credentials"
fi

echo ""
echo "🚀 Starting YouTube Focus Feed server..."
echo "📱 The app will open in your browser automatically"
echo "⌨️  Press Ctrl+C to stop the server"
echo ""

# Start the application
python3 run.py