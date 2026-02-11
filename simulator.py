import requests
import time
import random
import sys

API_URL = "http://localhost:8000/detect"

def generate_legit_tx(user_id):
    """Generate a normal transaction."""
    return {
        "user_id": user_id,
        "amount": round(random.uniform(10, 100), 2),
        "lat": 40.7128 + random.uniform(-0.01, 0.01), # NYC
        "lon": -74.0060 + random.uniform(-0.01, 0.01),
        "timestamp": time.time()
    }

def generate_fraud_burst(user_id):
    """Generate high velocity transactions."""
    return {
        "user_id": user_id,
        "amount": round(random.uniform(500, 1000), 2),
        "lat": 40.7128,
        "lon": -74.0060,
        "timestamp": time.time()
    }

def generate_impossible_travel(user_id):
    """Generate transaction from a faraway place."""
    return {
        "user_id": user_id,
        "amount": 200.0,
        "lat": 35.6762, # Tokyo
        "lon": 139.6503,
        "timestamp": time.time()
    }

def run_simulation():
    print("Starting Transaction Simulation...")
    print("Ensure main.py is running on localhost:8000")
    
    # Wait for API to be up
    for i in range(5):
        try:
            requests.get("http://localhost:8000/docs")
            break
        except:
            print(f"Waiting for API... ({i+1}/5)")
            time.sleep(1)
    
    # 1. Steady Stream of Legit Transactions
    print("\nPhase 1: 20 Legitimate Transactions (Green Stream)")
    users = [f"user_{i}" for i in range(10)]
    
    for i in range(20):
        user = random.choice(users)
        tx = generate_legit_tx(user)
        try:
            resp = requests.post(API_URL, json=tx)
            status = resp.json()['decision']
            sys.stdout.write(".")
            sys.stdout.flush()
        except Exception as e:
            print(f"Error: {e}")
        time.sleep(0.1) 

    time.sleep(1)

    # 2. The Attack (Velocity)
    print("\n\nPhase 2: Velocity Attack (User: user_high_velocity)")
    attacker = "user_high_velocity"
    for i in range(8):
        tx = generate_fraud_burst(attacker)
        try:
            resp = requests.post(API_URL, json=tx)
            data = resp.json()
            print(f"Burst {i+1}: {data['decision']} - Reasons: {data['reasons']}")
        except Exception as e:
            print(f"Error: {e}")
        
    time.sleep(2)
    
    # 3. Impossible Travel
    print("\nPhase 3: Impossible Travel (User: user_impossible_travel)")
    traveler = "user_impossible_travel"
    # First tx in NYC
    tx1 = generate_legit_tx(traveler)
    requests.post(API_URL, json=tx1)
    print("Tx 1: NYC (Approved)")
    
    time.sleep(1)
    
    # Second tx in Tokyo
    tx2 = generate_impossible_travel(traveler)
    resp = requests.post(API_URL, json=tx2)
    data = resp.json()
    print(f"Tx 2: Tokyo -> {data['decision']} - Reasons: {data['reasons']}")

if __name__ == "__main__":
    run_simulation()
