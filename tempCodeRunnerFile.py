import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
import joblib

def generate_synthetic_data(n_samples=1000):
    """
    Generates synthetic transaction data for training.
    
    Features:
    - amount: Transaction amount
    - lat: Latitude of transaction
    - lon: Longitude of transaction
    - hour: Hour of day (0-23)
    """
    np.random.seed(42)
    
    # Normal transactions
    amounts = np.random.normal(50, 20, n_samples)
    lats = np.random.normal(40.7128, 0.1, n_samples)  # NYC
    lons = np.random.normal(-74.0060, 0.1, n_samples) # NYC
    hours = np.random.randint(6, 22, n_samples)       # Day time
    
    # Anomalies (Fraud patterns)
    n_anomalies = int(n_samples * 0.05)
    
    # High amount fraud
    amounts[-n_anomalies:] = np.random.normal(1000, 200, n_anomalies)
    
    # Weird location fraud (e.g., creating a spread)
    lats[-n_anomalies:] = np.random.normal(30.0, 5.0, n_anomalies) 
    lons[-n_anomalies:] = np.random.normal(-100.0, 5.0, n_anomalies)
    
    # Weird hours (middle of night)
    hours[-n_anomalies:] = np.random.randint(0, 5, n_anomalies)
    
    # Create DataFrame
    data = pd.DataFrame({
        'amount': amounts,
        'lat': lats,
        'lon': lons,
        'hour': hours
    })
    
    # Ensure no negative amounts
    data['amount'] = data['amount'].abs()
    
    return data

def train_model():
    print("Generating synthetic data...")
    df = generate_synthetic_data(n_samples=2000)
    
    print("Training Isolation Forest...")
    # Contamination is the expected proportion of outliers (fraud)
    # Reduced from 0.05 (5%) to 0.02 (2%) to decrease anomaly detection sensitivity
    model = IsolationForest(n_estimators=100, contamination=0.02, random_state=42)
    
    # We use all features for training
    features = ['amount', 'lat', 'lon', 'hour']
    model.fit(df[features])
    
    print("Saving model to model.joblib...")
    joblib.dump(model, 'model.joblib')
    print("Model saved successfully.")
    print(f"Model trained with contamination rate: 2% (reduced for fewer anomalies)")

if __name__ == "__main__":
    train_model()

