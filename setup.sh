#!/bin/bash

echo "Fraud Detection Demo - Setup & Run Script"
echo "=============================================="

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Change to script directory
cd "$(dirname "$0")"
echo -e "${YELLOW}Working directory: $(pwd)${NC}"

# Step 1: Install Dependencies
echo ""
echo -e "${GREEN}Step 1: Installing dependencies...${NC}"
pip install -r requirements.txt
if [ $? -eq 0 ]; then
    echo -e "${GREEN}Dependencies installed successfully!${NC}"
else
    echo -e "${RED}Failed to install dependencies${NC}"
    exit 1
fi

# Step 2: Generate ML Model
echo ""
echo -e "${GREEN}Step 2: Generating ML Model...${NC}"
python model_trainer.py
if [ $? -eq 0 ]; then
    echo -e "${GREEN}ML Model generated successfully!${NC}"
else
    echo -e "${RED}Failed to generate ML model${NC}"
    exit 1
fi

# Step 3: Check if model file exists
if [ -f "model.joblib" ]; then
    echo -e "${GREEN}model.joblib exists${NC}"
else
    echo -e "${RED}model.joblib not found${NC}"
    exit 1
fi

# Step 4: Initialize Database
echo ""
echo -e "${GREEN}Step 3: Initializing Database...${NC}"
rm -f fraud_detection.db
python -c "from main import init_db; init_db()"
echo -e "${GREEN}Database initialized!${NC}"

# Step 5: Start Services
echo ""
echo -e "${GREEN}Step 4: Starting Services...${NC}"
echo ""
echo "Starting FastAPI Backend on http://localhost:8000"
echo "Starting Dashboard on http://localhost:8501"
echo ""
echo "Press Ctrl+C to stop all services"
echo ""

# Start backend in background
uvicorn main:app --host 0.0.0.0 --port 8000 > backend.log 2>&1 &
BACKEND_PID=$!
echo -e "${YELLOW}Backend PID: $BACKEND_PID${NC}"

# Give backend time to start
sleep 3

# Start dashboard in background
streamlit run dashboard.py --server.port 8501 --server.address 0.0.0.0 > dashboard.log 2>&1 &
DASHBOARD_PID=$!
echo -e "${YELLOW}Dashboard PID: $DASHBOARD_PID${NC}"

# Wait for user interrupt
trap "echo 'Stopping services...'; kill $BACKEND_PID $DASHBOARD_PID 2>/dev/null; echo 'Done!'; exit" INT

echo ""
echo -e "${GREEN}All services started!${NC}"
echo ""
echo "Dashboard: http://localhost:8501"
echo "API Docs: http://localhost:8000/docs"
echo ""
echo "To run the simulator in another terminal:"
echo "  python simulator.py"
echo ""

wait

