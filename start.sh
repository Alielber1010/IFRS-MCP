#!/bin/bash

echo "Starting ERP LLM System..."
echo ""

# Set PYTHONPATH so Python can locate the app module
export PYTHONPATH=.

# Check if database exists
if [ ! -f "erp_data.db" ]; then
    echo "Database not found. Initializing..."
    python3 database/init_db.py
    echo ""
fi

# Start the application
echo "Starting server on http://localhost:8000"
echo "Press Ctrl+C to stop"
echo ""
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
