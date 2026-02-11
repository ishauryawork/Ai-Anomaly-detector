import subprocess
import signal
import sys
import os
import time
import socket
import shutil

# --- [CONFIGURATION & COLORS] ---
class Colors:
    HEADER = '\033[95m'
    BLUE = '\033[94m'
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    ENDC = '\033[0m'
    BOLD = '\033[1m'

# Mapping global variables to prevent NameErrors
GREEN, YELLOW, RED, BLUE, CYAN, ENDC = (
    Colors.GREEN, Colors.YELLOW, Colors.RED, 
    Colors.BLUE, Colors.CYAN, Colors.ENDC
)

# --- [UTILITIES] ---
def print_banner() -> None:
    print(f"\n{Colors.HEADER}{Colors.BOLD}")
    print("╔══════════════════════════════════════════════════════════╗")
    print("║       FRAUD DETECTION SYSTEM - ORCHESTRATOR              ║")
    print("╚══════════════════════════════════════════════════════════╝")
    print(f"{Colors.ENDC}")

def check_port_in_use(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        return s.connect_ex(('localhost', port)) == 0

def check_redis_running() -> bool:
    try:
        import redis
        client = redis.Redis(host='localhost', port=6379, socket_timeout=1)
        return client.ping()
    except Exception:
        return False

# --- [SERVICE MANAGEMENT] ---
def start_redis() -> tuple:
    print(f"\n{CYAN}[1/3]{ENDC} Checking Redis...")
    if check_redis_running():
        print(f"  {GREEN}✓{ENDC} Redis is already running.")
        return None, True
    
    if shutil.which('redis-server'):
        print(f"  {BLUE}→{ENDC} Starting Redis server...")
        try:
            # Note: Using stdout/stderr=DEVNULL to keep the terminal clean
            proc = subprocess.Popen(['redis-server'], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            time.sleep(1.5)
            if check_redis_running():
                print(f"  {GREEN}✓{ENDC} Redis started successfully.")
                return proc, True
        except Exception as e:
            print(f"  {RED}✗{ENDC} Redis start failed: {e}")
    
    print(f"  {YELLOW}!{ENDC} Redis unavailable. API will use in-memory fallback.")
    return None, False

def start_api() -> subprocess.Popen:
    print(f"\n{CYAN}[2/3]{ENDC} Starting FastAPI Service...")
    # Using 'python -m uvicorn' to ensure the current environment is used
    proc = subprocess.Popen(
        [sys.executable, '-m', 'uvicorn', 'main:app', '--port', '8000'],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    
    for _ in range(15):
        time.sleep(1)
        if check_port_in_use(8000):
            print(f"  {GREEN}✓{ENDC} FastAPI running on http://localhost:8000")
            return proc
    
    print(f"  {RED}✗{ENDC} FastAPI failed to start.")
    proc.terminate()
    sys.exit(1)

def start_dashboard() -> subprocess.Popen:
    print(f"\n{CYAN}[3/3]{ENDC} Starting Streamlit Dashboard...")
    proc = subprocess.Popen(
        [sys.executable, '-m', 'streamlit', 'run', 'dashboard.py', '--server.port', '8501'],
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True
    )
    
    for _ in range(15):
        time.sleep(1)
        if check_port_in_use(8501):
            print(f"  {GREEN}✓{ENDC} Dashboard running on http://localhost:8501")
            return proc
    return proc

def print_summary(redis_ok: bool) -> None:
    print(f"\n{GREEN}{Colors.BOLD}SYSTEM READY!{ENDC}")
    print(f"• Redis:     {GREEN if redis_ok else YELLOW}{'Enabled' if redis_ok else 'Fallback'}{ENDC}")
    print(f"• API:       http://localhost:8000")
    print(f"• Dashboard: http://localhost:8501")
    print(f"\n{YELLOW}Press Ctrl+C to stop all services{ENDC}\n")

def shutdown(procs: list):
    print(f"\n{YELLOW}Shutting down services...{ENDC}")
    for name, proc in procs:
        if proc:
            print(f"  Stopping {name}...")
            proc.terminate()
            try:
                proc.wait(timeout=3)
            except:
                proc.kill()
    print(f"{GREEN}All services stopped.{ENDC}")

# --- [MAIN] ---
def main():
    print_banner()
    
    processes = []
    
    redis_proc, redis_ok = start_redis()
    processes.append(("Redis", redis_proc))
    
    api_proc = start_api()
    processes.append(("FastAPI", api_proc))
    
    dash_proc = start_dashboard()
    processes.append(("Dashboard", dash_proc))
    
    print_summary(redis_ok)
    
    # Simple wait loop with signal handling
    def handle_exit(sig, frame):
        shutdown(processes)
        sys.exit(0)
    
    signal.signal(signal.SIGINT, handle_exit)
    
    try:
        while True:
            # Check if critical services died
            if api_proc.poll() is not None:
                print(f"\n{RED}Critical Failure: FastAPI stopped.{ENDC}")
                break
            time.sleep(2)
    except KeyboardInterrupt:
        pass
    finally:
        shutdown(processes)

if __name__ == "__main__":
    main()