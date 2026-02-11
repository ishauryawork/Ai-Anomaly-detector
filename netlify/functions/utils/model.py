import joblib
import pandas as pd
import numpy as np
import os

# Model path - use environment variable or default
MODEL_PATH = os.environ.get('MODEL_PATH', os.path.join(os.path.dirname(__file__), '../../model.joblib'))

# Load model once at module level
_model = None

def get_model():
    """Get the ML model (lazy loading)"""
    global _model
    
    if _model is None:
        try:
            _model = joblib.load(MODEL_PATH)
        except FileNotFoundError:
            # If no model found, return a simple default model
            _model = None
    
    return _model

def predict_fraud(transaction_data):
    """
    Predict if a transaction is fraudulent
    
    Args:
        transaction_data: dict with keys 'amount', 'lat', 'lon', 'hour'
    
    Returns:
        dict with 'prediction' and 'score'
    """
    model = get_model()
    
    if model is None:
        # If no model, use simple rule-based detection
        return simple_fraud_detection(transaction_data)
    
    # Prepare features
    features = pd.DataFrame([{
        'amount': transaction_data.get('amount', 0),
        'lat': transaction_data.get('lat', 0),
        'lon': transaction_data.get('lon', 0),
        'hour': transaction_data.get('hour', 12)
    }])
    
    # Make prediction
    prediction = model.predict(features)[0]
    raw_score = model.score_samples(features)[0]
    
    # Convert to probability-like score (0-1 range)
    # Isolation Forest scores are negative for anomalies, positive for normal
    # We invert and normalize to get a fraud score
    fraud_score = max(0, min(1, -raw_score / 10 + 0.5))
    
    is_anomaly = prediction == -1
    
    return {
        'prediction': 'BLOCK' if is_anomaly else 'ALLOW',
        'fraud_score': fraud_score,
        'is_anomaly': is_anomaly
    }

def simple_fraud_detection(transaction_data):
    """
    Simple rule-based fraud detection when ML model is not available
    """
    amount = transaction_data.get('amount', 0)
    velocity = transaction_data.get('velocity', 1)
    distance = transaction_data.get('distance', 0)
    
    risk_factors = 0
    
    # High amount check
    if amount > 1000:
        risk_factors += 0.3
    elif amount > 500:
        risk_factors += 0.2
    
    # High velocity check
    if velocity > 5:
        risk_factors += 0.3
    elif velocity > 3:
        risk_factors += 0.1
    
    # Impossible travel check
    if distance > 500:
        risk_factors += 0.4
    
    # Determine if fraud
    is_fraud = risk_factors >= 0.5
    
    return {
        'prediction': 'BLOCK' if is_fraud else 'ALLOW',
        'fraud_score': min(1, risk_factors),
        'is_anomaly': is_fraud
    }

def generate_sample_transactions(n=100):
    """
    Generate sample transactions for demo purposes
    """
    import random
    
    transactions = []
    
    for i in range(n):
        # Generate mostly normal transactions
        is_fraud = random.random() < 0.1  # 10% fraud rate for demo
        
        if is_fraud:
            # Generate fraudulent transaction
            amount = random.uniform(500, 2000)
            lat = random.uniform(20, 50)
            lon = random.uniform(-120, -60)
            hour = random.randint(0, 5)  # Night time
        else:
            # Generate normal transaction
            amount = random.uniform(10, 200)
            lat = 40.7128 + random.uniform(-0.1, 0.1)  # NYC
            lon = -74.0060 + random.uniform(-0.1, 0.1)
            hour = random.randint(6, 22)  # Day time
        
        tx_data = {
            'amount': amount,
            'lat': lat,
            'lon': lon,
            'hour': hour
        }
        
        result = predict_fraud(tx_data)
        
        transactions.append({
            'id': i + 1,
            'timestamp': 1735555200 + (i * 60),  # Timestamps
            'user_id': f'user_{random.randint(1, 20)}',
            'amount': round(amount, 2),
            'lat': round(lat, 4),
            'lon': round(lon, 4),
            'status': result['prediction'],
            'reasons': generate_reasons(result, tx_data),
            'velocity': random.randint(1, 10),
            'distance': round(random.uniform(0, 100), 1),
            'fraud_score': result['fraud_score']
        })
    
    return transactions

def generate_reasons(prediction_result, tx_data):
    """Generate reasons for the fraud detection result"""
    reasons = []
    
    if prediction_result['fraud_score'] > 0.5:
        if tx_data.get('amount', 0) > 500:
            reasons.append('HIGH_AMOUNT')
        if tx_data.get('velocity', 1) > 5:
            reasons.append('HIGH_VELOCITY')
        if tx_data.get('distance', 0) > 500:
            reasons.append('IMPOSSIBLE_TRAVEL')
        if tx_data.get('hour', 12) < 6 or tx_data.get('hour', 12) > 22:
            reasons.append('UNUSUAL_HOUR')
        if prediction_result.get('is_anomaly'):
            reasons.append('AI_ANOMALY')
    
    return reasons

