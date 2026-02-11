#!/usr/bin/env python3
"""
main.py - FastAPI Fraud Detection Service

This is the core backend service that loads the ML model and uses Redis
to track user transaction patterns for real-time fraud detection.

Requirements:
- fastapi
- uvicorn
- redis
- numpy
- pandas
- scikit-learn

Usage:
    uvicorn main:app --host 0.0.0.0 --port 8000
"""

import pickle
try:
    import redis
except ImportError:
    redis = None
import numpy as np
import pandas as pd
from datetime import datetime
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from typing import Optional, Dict, Any
import time

# Initialize FastAPI app
app = FastAPI(
    title="Fraud Detection API",
    description="Real-time fraud detection service using ML and Redis",
    version="1.0.0"
)

# Configuration
VELOCITY_WINDOW_SECONDS = 60  # Sliding window for velocity check
VELOCITY_THRESHOLD = 5  # Max transactions in window before flagging
FRAUD_THRESHOLD = 0.7  # Probability threshold for fraud decision

# Initialize Redis connection and tracking
redis_client: Optional[Any] = None
redis_available = False
# In-memory fallback for velocity tracking when Redis is unavailable
fallback_velocity: Dict[str, list] = {}


def get_redis_client() -> Optional[Any]:
    """Get or create Redis client connection."""
    global redis_client
    if redis is None:
        return None
    if redis_client is None:
        try:
            redis_client = redis.Redis(host='localhost', port=6379, decode_responses=True)
            redis_client.ping()
            return redis_client
        except Exception:
            return None
    return redis_client


def calculate_velocity_fallback(user_id: str) -> int:
    """
    Fallback velocity calculation using in-memory storage.
    
    Args:
        user_id: The user identifier
    
    Returns:
        int: Number of transactions in the last VELOCITY_WINDOW_SECONDS
    """
    global fallback_velocity
    
    current_time = time.time()
    window_start = current_time - VELOCITY_WINDOW_SECONDS
    
    if user_id not in fallback_velocity:
        fallback_velocity[user_id] = []
    
    # Filter to only transactions within the window
    user_transactions = fallback_velocity[user_id]
    user_transactions = [t for t in user_transactions if t >= window_start]
    fallback_velocity[user_id] = user_transactions
    
    # Add current transaction
    user_transactions.append(current_time)
    
    return len(user_transactions)


# Load model and artifacts
model = None
scaler = None
feature_columns = None

try:
    with open('fraud_model.pkl', 'rb') as f:
        model = pickle.load(f)
    print("✓ Model loaded successfully")
except Exception as e:
    print(f"✗ Error loading model: {e}")

try:
    with open('scaler.pkl', 'rb') as f:
        scaler = pickle.load(f)
    print("✓ Scaler loaded successfully")
except Exception as e:
    print(f"✗ Error loading scaler: {e}")

try:
    with open('feature_columns.pkl', 'rb') as f:
        feature_columns = pickle.load(f)
    print("✓ Feature columns loaded successfully")
    print(f"  Feature order: {feature_columns}")
except Exception as e:
    print(f"✗ Error loading feature columns: {e}")


class TransactionRequest(BaseModel):
    """Request model for transaction analysis."""
    user_id: str
    amount: float
    lat: float
    long: float
    merchant_category: str


class TransactionResponse(BaseModel):
    """Response model for transaction analysis."""
    decision: str
    score: float
    reason: str


@app.get("/health")
async def health_check() -> dict:
    """
    Health check endpoint to verify Redis connectivity.
    
    Returns:
        dict: Status of API, Redis, and loaded artifacts
    """
    redis_status = "disconnected"
    redis_error = None
    
    try:
        client = get_redis_client()
        if client is not None:
            client.ping()
            redis_status = "connected"
            global redis_available
            redis_available = True
        else:
            redis_status = "unavailable (using in-memory fallback)"
    except Exception as e:
        redis_status = f"error: {str(e)}"
        redis_error = str(e)
    
    return {
        "status": "healthy",
        "redis": redis_status,
        "redis_error": redis_error,
        "model_loaded": model is not None,
        "scaler_loaded": scaler is not None,
        "features_loaded": feature_columns is not None
    }


def calculate_velocity(user_id: str) -> int:
    """
    Calculate transaction velocity using Redis ZSET sliding window.
    
    Falls back to in-memory storage if Redis is unavailable.
    
    Args:
        user_id: The user identifier
    
    Returns:
        int: Number of transactions in the last VELOCITY_WINDOW_SECONDS
    """
    client = get_redis_client()
    
    if client is not None:
        # Use Redis ZSET for sliding window
        velocity_key = f"user:{user_id}:velocity"
        current_time = time.time()
        window_start = current_time - VELOCITY_WINDOW_SECONDS
        
        try:
            # Remove expired entries (older than window)
            client.zremrangebyscore(velocity_key, '-inf', window_start)
            
            # Add current transaction with timestamp as score
            transaction_id = f"{current_time}:{id(current_time)}"
            client.zadd(velocity_key, {transaction_id: current_time})
            
            # Set expiry on the key
            client.expire(velocity_key, VELOCITY_WINDOW_SECONDS + 10)
            
            # Count transactions in window
            velocity = client.zcount(velocity_key, window_start, current_time)
            
            return velocity
        except Exception:
            # Fallback to in-memory if Redis fails
            return calculate_velocity_fallback(user_id)
    else:
        # Use in-memory fallback
        return calculate_velocity_fallback(user_id)


@app.post("/analyze", response_model=TransactionResponse)
async def analyze_transaction(request: TransactionRequest) -> TransactionResponse:
    """
    Analyze a transaction for potential fraud.
    
    This endpoint:
    1. Calculates velocity using Redis ZSET sliding window (or fallback)
    2. Extracts temporal features (hour, day_of_week)
    3. Prepares features in exact order as feature_columns.pkl
    4. Runs ML inference
    5. Returns fraud decision
    
    Args:
        request: Transaction details
    
    Returns:
        TransactionResponse: Decision (APPROVE/BLOCK), score, and reason
    """
    # Get current timestamp for feature extraction
    current_time = datetime.now()
    
    # Calculate velocity using Redis ZSET sliding window (or fallback)
    velocity = calculate_velocity(request.user_id)
    
    # Extract temporal features
    hour = current_time.hour
    day_of_week = current_time.weekday()
    
    # Prepare feature vector in EXACT order as feature_columns.pkl
    # Order: ['amount', 'lat', 'long', 'hour', 'day_of_week']
    feature_values = [
        request.amount,
        request.lat,
        request.long,
        hour,
        day_of_week
    ]
    
    # Create DataFrame with correct column order
    features_df = pd.DataFrame([feature_values], columns=feature_columns)
    
    # Scale features using the loaded scaler
    features_scaled = scaler.transform(features_df)
    
    # Get fraud probability from model
    fraud_probability = 0.0
    if model is not None:
        fraud_probability = model.predict_proba(features_scaled)[0][1]
    
    # Determine decision based on velocity and ML score
    reasons = []
    
    # Check velocity
    if velocity > VELOCITY_THRESHOLD:
        reasons.append(f"High velocity ({velocity} transactions in {VELOCITY_WINDOW_SECONDS}s)")
    
    # Check fraud probability
    if fraud_probability > FRAUD_THRESHOLD:
        reasons.append(f"High fraud probability ({fraud_probability:.2%})")
    
    # Make decision
    if reasons:
        decision = "BLOCK"
        score = round(fraud_probability, 4)
        reason = "; ".join(reasons)
    else:
        decision = "APPROVE"
        score = round(1 - fraud_probability, 4)
        reason = "Normal transaction"
    
    return TransactionResponse(
        decision=decision,
        score=score,
        reason=reason
    )


@app.get("/stats")
async def get_stats() -> dict:
    """Get transaction statistics."""
    return {
        "total_transactions": 0,
        "blocked_transactions": 0,
        "approved_transactions": 0,
        "fraud_rate": 0.0
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)

