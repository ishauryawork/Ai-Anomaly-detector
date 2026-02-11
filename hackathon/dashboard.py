import pandas as pd
import pickle
from xgboost import XGBClassifier
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split




def train_anomaly_model():
    print("🧠 Training Anomaly Model...")
    df = pd.read_csv('transactions.csv') # Generated in Step 1
    
    # Feature Engineering
    le = LabelEncoder()
    df['merchant_enc'] = le.fit_transform(df['merchant_category'])
    
    # Select features matching main.py logic
    features = ['amount', 'lat', 'long', 'merchant_enc']
    X = df[features]
    y = df['is_fraud']
    
    scaler = StandardScaler()
    X_scaled = scaler.fit_transform(X)
    
    model = XGBClassifier(n_estimators=100)
    model.fit(X_scaled, y)
    
    # Save artifacts for FastAPI
    with open('fraud_model.pkl', 'wb') as f: pickle.dump(model, f)
    with open('scaler.pkl', 'wb') as f: pickle.dump(scaler, f)
    with open('feature_columns.pkl', 'wb') as f: pickle.dump(features, f)
    
    print("✅ Model artifacts saved! You can now start the FastAPI server.")

if __name__ == "__main__":
    train_anomaly_model()