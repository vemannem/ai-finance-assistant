#!/bin/bash

# Start Python backend in background
echo "Starting Python backend on port 8000..."
cd ai_finance_assistant && python main.py &
PYTHON_PID=$!

# Wait for Python backend to start
sleep 3
echo "Python backend started with PID $PYTHON_PID"

# Start Node.js frontend/proxy on port 5000
echo "Starting Node.js server on port 5000..."
cd .. 2>/dev/null
NODE_ENV=development exec tsx server/index.ts
