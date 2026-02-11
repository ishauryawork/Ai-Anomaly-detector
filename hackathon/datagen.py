import pandas as pd
import numpy as np
from faker import Faker # Fixed: Was 'Fake'
import random
from datetime import datetime, timedelta
import uuid
import time
import multiprocessing

# Initialize Faker
fake = Faker()

# --- [Configuration & Helper Functions remain the same] ---
NUM_TRANSACTIONS = 20000
VELOCITY_SPIKE_USERS_PERCENT = 0.05
VELOCITY_SPIKE_MIN_TRANSACTIONS = 5

def generate_user_profiles(num_users):
    return [{
        'user_id': f'USER_{str(i).zfill(5)}',
        'home_lat': round(random.uniform(25.0, 48.0), 6),
        'home_long': round(random.uniform(-125.0, -70.0), 6),
        'device_id': str(uuid.uuid4())[:8]
    } for i in range(num_users)]

def generate_base_transactions(num_transactions, users):
    categories = [('Grocery', 0.2), ('Retail', 0.3), ('Online', 0.3), ('Crypto', 0.05), ('Casino', 0.05), ('Travel', 0.1)]
    cat_names, cat_weights = zip(*categories)
    start_time = datetime.now() - timedelta(days=30)
    
    transactions = []
    for _ in range(num_transactions):
        user = random.choice(users)
        timestamp = start_time + timedelta(seconds=random.randint(0, 30 * 24 * 60 * 60))
        amount = round(max(1.0, np.random.lognormal(mean=4.0, sigma=1.0)), 2)
        transactions.append({
            'transaction_id': str(uuid.uuid4()),
            'user_id': user['user_id'],
            'timestamp': timestamp,
            'amount': amount,
            'merchant_category': random.choices(cat_names, weights=cat_weights)[0],
            'lat': user['home_lat'], 'long': user['home_long'],
            'is_fraud': 0, 'fraud_type': 'none'
        })
    return transactions

def inject_anomalies(transactions, users):
    df = pd.DataFrame(transactions)
    # Velocity Logic
    velocity_user_ids = [u['user_id'] for u in random.sample(users, int(len(users) * VELOCITY_SPIKE_USERS_PERCENT))]
    for uid in velocity_user_ids:
        indices = df[df['user_id'] == uid].index[:VELOCITY_SPIKE_MIN_TRANSACTIONS]
        if len(indices) >= VELOCITY_SPIKE_MIN_TRANSACTIONS:
            for i, idx in enumerate(indices):
                df.at[idx, 'is_fraud'] = 1
                df.at[idx, 'fraud_type'] = 'velocity_spike'
    return df

# --- [New: Service Simulation Logic] ---

def data_streamer_service(csv_path):
    """Simulates a real-time data producer."""
    print(f"[Streamer] Reading data from {csv_path}...")
    df = pd.read_csv(csv_path)
    for _, row in df.iterrows():
        # In a real project, this would send to Kafka or an API
        # print(f"[Stream] Sending Tx: {row['transaction_id']} | Amount: {row['amount']}")
        time.sleep(0.1) # Simulate real-time delay

def anomaly_detector_service():
    """Simulates the detection engine."""
    print("[Detector] Listening for anomalies...")
    while True:
        time.sleep(1)

# --- [Main Execution] ---

def main():
    print("\n" + "="*60)
    print("ANOMALY PROJECT: DATA GENERATION PHASE")
    print("="*60)

    # 1. Build the Dataset
    users = generate_user_profiles(1000)
    tx_list = generate_base_transactions(NUM_TRANSACTIONS, users)
    df = inject_anomalies(tx_list, users)
    
    df = df.sort_values(by='timestamp').reset_index(drop=True)
    df['timestamp'] = df['timestamp'].dt.isoformat()
    
    csv_filename = 'transactions_fixed.csv'
    df.to_csv(csv_filename, index=False)
    print(f"✓ Created {csv_filename} with {len(df)} records.")

    # 2. Start Services
    print("\nStarting all services...\n" + "="*60)
    processes = []

    # Service A: The Streamer
    p1 = multiprocessing.Process(target=data_streamer_service, args=(csv_filename,))
    processes.append(p1)

    # Service B: The Detector
    p2 = multiprocessing.Process(target=anomaly_detector_service)
    processes.append(p2)

    for p in processes:
        p.start()

    # Keep main alive
    try:
        for p in processes:
            p.join()
    except KeyboardInterrupt:
        print("\nStopping services...")
        for p in processes:
            p.terminate()

if __name__ == "__main__":
    main()