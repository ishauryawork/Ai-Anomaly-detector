#!/usr/bin/env python3
"""
Fraud Detection Demo - Service Starter
Starts all services for the fraud detection application.

Services:
- Backend API: http://localhost:8000
- Static Frontend: http://localhost:3000  
- Streamlit Dashboard: http://localhost:8501
"""

import subprocess
import time
import signal
import sys
import os

def start_backend():
    """Start the FastAPI backend server"""
    print("Starting Backend API on http://localhost:8000...")
    cmd = [
        sys.executable, "-m", "uvicorn", "main:app", 
        "--host", "0.0.0.0", "--port", "8000"
    ]
    env = os.environ.copy()
    env["STREAMLIT_SERVER_HEADLESS"] = "true"
    proc = subprocess.Popen(cmd, cwd=os.path.dirname(os.path.abspath(__file__)), env=env)
    return proc

def start_frontend():
    """Start the static frontend server"""
    print("Starting Static Frontend on http://localhost:3000...")
    cmd = [sys.executable, "-m", "http.server", "3000"]
    proc = subprocess.Popen(cmd, cwd=os.path.join(os.path.dirname(os.path.abspath(__file__)), "public"))
    return proc

def start_streamlit():
    """Start the Streamlit dashboard"""
    print("Starting Streamlit Dashboard on http://localhost:8501...")
    cmd = [
        sys.executable, "-m", "streamlit", "run", "dashboard.py",
        "--server.port", "8501", "--server.address", "0.0.0.0"
    ]
    env = os.environ.copy()
    env["STREAMLIT_SERVER_HEADLESS"] = "true"
    proc = subprocess.Popen(cmd, cwd=os.path.dirname(os.path.abspath(__file__)), env=env)
    return proc

def main():
    print("=" * 60)
    print("  Fraud Detection Demo - Service Starter")
    print("=" * 60)
    print()
    
    processes = []
    
    try:
        # Start all services
        processes.append(start_backend())
        time.sleep(2)  # Give backend time to start
        
        processes.append(start_frontend())
        time.sleep(1)
        
        processes.append(start_streamlit())
        time.sleep(3)
        
        print()
        print("=" * 60)
        print("All services started successfully!")
        print("=" * 60)
        print()
        print("Access URLs:")
        print("   - API Docs:        http://localhost:8000/docs")
        print("   - Static Frontend: http://localhost:3000/")
        print("   - Streamlit Dashboard: http://localhost:8501/")
        print()
        print("To test the API:")
        print("   curl http://localhost:8000/transactions")
        print("   curl http://localhost:8000/analytics")
        print()
        print("Press Ctrl+C to stop all services")
        print("=" * 60)
        
        # Wait for user interrupt
        for proc in processes:
            proc.wait()
            
    except KeyboardInterrupt:
        print("\n\nStopping all services...")
        for proc in processes:
            proc.terminate()
            proc.wait()
        print("All services stopped.")

if __name__ == "__main__":
    main()

