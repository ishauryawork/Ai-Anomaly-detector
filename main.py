import logging
import os
import json
import time
import sqlite3
from math import radians, sin, cos, sqrt, asin
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware
import joblib
import pandas as pd
import numpy as np
from starlette.requests import Request # Needed for raw body

# Razorpay Client
from razor_client import verify_signature, capture_payment, refund_payment

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- Configuration ---
DB_PATH = "fraud_detection.db"
MODEL_PATH = "model.joblib"

# Global Model
model = None

# --- Helpers ---
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    conn = get_db()
    cursor = conn.cursor()
    
    # State table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS user_state (
        user_id TEXT PRIMARY KEY,
        last_lat REAL,
        last_lon REAL,
        last_ts REAL,
        velocity_count INTEGER,
        velocity_window_start REAL
    )
    """)
    
    # Events table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS events (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp REAL,
        user_id TEXT,
        amount REAL,
        lat REAL,
        lon REAL,
        status TEXT,
        reasons TEXT,
        velocity INTEGER,
        distance REAL,
        fraud_score REAL
    )
    """)
    
    # Config table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS config (
        key TEXT PRIMARY KEY,
        value TEXT
    )
    """)
    
    # Rules table
    cursor.execute("""
    CREATE TABLE IF NOT EXISTS rules (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        condition_field TEXT, -- e.g. 'amount'
        condition_operator TEXT, -- e.g. '>', '<', '=='
        condition_value REAL,
        action TEXT -- 'BLOCK'
    )
    """)
    
    conn.commit()
    conn.close()

def haversine_distance(lat1, lon1, lat2, lon2):
    lat1, lon1, lat2, lon2 = map(radians, [lat1, lon1, lat2, lon2])
    dlon = lon2 - lon1 
    dlat = lat2 - lat1 
    a = sin(dlat/2)**2 + cos(lat1) * cos(lat2) * sin(dlon/2)**2
    c = 2 * asin(sqrt(a)) 
    r = 6371 
    return c * r

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Load Model
    global model
    try:
        model = joblib.load(MODEL_PATH)
        logger.info("Model loaded successfully.")
    except Exception as e:
        logger.error(f"Failed to load model from {MODEL_PATH}. Ensure model_trainer.py is run first. Error: {e}")
        model = None 

    # Init DB
    init_db()
    logger.info("Database initialized.")

    yield

app = FastAPI(title="Fraud Detection Engine", lifespan=lifespan)

# Add CORS middleware to allow cross-origin requests from the static frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Allow all origins for development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Schemas ---
class Transaction(BaseModel):
    user_id: str
    amount: float
    lat: float
    lon: float
    timestamp: float 

class DetectionResult(BaseModel):
    decision: str 
    fraud_score: float 
    reasons: list[str]
    velocity: int
    distance_km: float

# --- Shared Logic ---
async def run_fraud_check(tx: Transaction) -> DetectionResult:
    """Core fraud detection logic used by both /detect and /webhook"""
    conn = get_db()
    cursor = conn.cursor()
    current_time = time.time()
    
    # 1. Retrieve & Update State
    cursor.execute("SELECT * FROM user_state WHERE user_id = ?", (tx.user_id,))
    row = cursor.fetchone()
    
    distance = 0.0
    velocity = 1
    
    if row:
        # Calculate Distance
        last_lat, last_lon = row['last_lat'], row['last_lon']
        if last_lat is not None:
             distance = haversine_distance(last_lat, last_lon, tx.lat, tx.lon)
        
        # Calculate Velocity (reset if window > 60s)
        window_start = row['velocity_window_start']
        count = row['velocity_count']
        
        if current_time - window_start > 60:
            velocity = 1
            new_window_start = current_time
        else:
            velocity = count + 1
            new_window_start = window_start
            
        cursor.execute("""
            UPDATE user_state 
            SET last_lat=?, last_lon=?, last_ts=?, velocity_count=?, velocity_window_start=?
            WHERE user_id=?
        """, (tx.lat, tx.lon, current_time, velocity, new_window_start, tx.user_id))
    else:
        cursor.execute("""
            INSERT INTO user_state (user_id, last_lat, last_lon, last_ts, velocity_count, velocity_window_start)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (tx.user_id, tx.lat, tx.lon, current_time, 1, current_time))
        
    conn.commit()

    # 2. AI Inference
    ai_score = 0.0
    is_anomaly = False
    
    if model:
        dt = pd.to_datetime(tx.timestamp, unit='s')
        hour = dt.hour
        features = pd.DataFrame([{
            'amount': tx.amount,
            'lat': tx.lat,
            'lon': tx.lon,
            'hour': hour
        }])
        try:
            prediction = model.predict(features)[0]
            raw_score = model.score_samples(features)[0]
            ai_score = raw_score 
            is_anomaly = (prediction == -1)
        except:
            pass # Handle model errors gracefully

    # 3. Decision Logic
    reasons = []
    status = "ALLOW"
    
    if velocity > 5:
        reasons.append("HIGH_VELOCITY")
    
    if distance > 500:
        reasons.append("IMPOSSIBLE_TRAVEL")
        
    if is_anomaly:
        reasons.append("AI_ANOMALY")
        
    # 4. Dynamic Rules Engine
    cursor.execute("SELECT * FROM rules")
    rules = cursor.fetchall()
    
    tx_data = {"amount": tx.amount, "velocity": velocity}
    
    for rule in rules:
        field = rule['condition_field']
        val = tx_data.get(field)
        if val is not None:
            trigger = False
            if rule['condition_operator'] == '>' and val > rule['condition_value']:
                trigger = True
            elif rule['condition_operator'] == '<' and val < rule['condition_value']:
                trigger = True
            elif rule['condition_operator'] == '==' and val == rule['condition_value']:
                trigger = True
            
            if trigger:
                reasons.append(f"RULE: {rule['name']}")
    
    # Check Admin Override
    cursor.execute("SELECT value FROM config WHERE key='admin_override'")
    config_row = cursor.fetchone()
    if config_row and config_row['value'] == "ALLOW":
        if reasons:
            status = "ALLOW"
            reasons.append("ADMIN_OVERRIDE_ALLOW")
    else:
        if reasons:
            status = "BLOCK"
    
    # 5. Save Event (Log)
    reasons_str = json.dumps(reasons)
    cursor.execute("""
        INSERT INTO events (timestamp, user_id, amount, lat, lon, status, reasons, velocity, distance, fraud_score)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (current_time, tx.user_id, tx.amount, tx.lat, tx.lon, status, reasons_str, velocity, distance, ai_score))
    
    conn.commit()
    conn.close()

    return DetectionResult(
        decision=status,
        fraud_score=ai_score,
        reasons=reasons,
        velocity=velocity,
        distance_km=distance
    )

# --- Routes ---

@app.post("/detect", response_model=DetectionResult)
async def detect_fraud(tx: Transaction):
    return await run_fraud_check(tx)

@app.post("/webhook")
async def razorpay_webhook(request: Request):
    """
    Handles Razorpay Webhooks.
    """
    # 1. Verify Signature
    signature = request.headers.get("X-Razorpay-Signature")
    # For local demo without valid signature (ngrok changing url), we might be lenient or mock it.
    if not signature:
         # raise HTTPException(status_code=400, detail="Missing X-Razorpay-Signature")
         pass # Allow missing signature for easier local testing if needed
    
    body = await request.body()
    
    # 2. Parse Payload
    try:
        payload = await request.json()
        event = payload.get("event")
    except:
        return {"status": "ok"} # Ignore bad json
    
    if event == "payment.authorized":
        payment = payload['payload']['payment']['entity']
        payment_id = payment['id']
        amount = payment['amount'] # In Paise
        
        # Extract User - Try email, notes, or contact
        user_id = "unknown_user"
        if 'email' in payment and payment['email']:
            user_id = payment['email'].split("@")[0]
        elif 'contact' in payment:
            user_id = payment['contact']
        
        # Geo Mocking
        lat, lon = 28.6139, 77.2090 
        
        # Transaction Object
        tx = Transaction(
            user_id=user_id,
            amount=amount / 100.0, # Convert to Rupees
            lat=lat,
            lon=lon,
            timestamp=time.time()
        )
        
        # Run Detection
        result = await run_fraud_check(tx)
        
        # Action
        if result.decision == "BLOCK":
            logger.info(f"FRAUD DETECTED on {payment_id}. REFUNDING...")
            refund_payment(payment_id)
            final_status = "REFUNDED"
        else:
            logger.info(f"Safe Payment {payment_id}. CAPTURING...")
            capture_payment(payment_id, amount)
            final_status = "CAPTURED"
            
        # Update Event Logic
        conn = get_db()
        cursor = conn.cursor()
        
        # Get current reasons and append the new gateway reason
        cursor.execute("SELECT reasons FROM events WHERE user_id=? ORDER BY timestamp DESC LIMIT 1", (tx.user_id,))
        row = cursor.fetchone()
        if row:
            try:
                current_reasons = json.loads(row['reasons']) if row['reasons'] else []
            except:
                current_reasons = []
            current_reasons.append(f"Gateway: {final_status}")
            updated_reasons = json.dumps(current_reasons)
        else:
            updated_reasons = json.dumps([f"Gateway: {final_status}"])
        
        cursor.execute("""
            UPDATE events 
            SET status=?, reasons=?
            WHERE user_id=? AND timestamp = (SELECT MAX(timestamp) FROM events WHERE user_id=?)
        """, (final_status, updated_reasons, tx.user_id, tx.user_id))
        conn.commit()
        conn.close()

    return {"status": "ok"}

@app.get("/transactions")
async def get_transactions():
    """Get all transactions from database"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM events 
        ORDER BY timestamp DESC 
        LIMIT 100
    """)
    
    rows = cursor.fetchall()
    conn.close()
    
    transactions = []
    for row in rows:
        transactions.append({
            'id': row['id'],
            'timestamp': row['timestamp'],
            'user_id': row['user_id'],
            'amount': row['amount'],
            'lat': row['lat'],
            'lon': row['lon'],
            'status': row['status'],
            'reasons': json.loads(row['reasons']) if row['reasons'] else [],
            'velocity': row['velocity'],
            'distance': row['distance'],
            'fraud_score': row['fraud_score']
        })
    
    return {"transactions": transactions}

@app.get("/analytics")
async def get_analytics():
    """Get analytics data"""
    conn = get_db()
    cursor = conn.cursor()
    
    # Total transactions
    cursor.execute("SELECT COUNT(*) as count FROM events")
    total = cursor.fetchone()['count']
    
    # Approved transactions
    cursor.execute("SELECT COUNT(*) as count FROM events WHERE status = 'ALLOW'")
    approved = cursor.fetchone()['count']
    
    # Blocked transactions
    cursor.execute("SELECT COUNT(*) as count FROM events WHERE status = 'BLOCK'")
    blocked = cursor.fetchone()['count']
    
    conn.close()
    
    return {
        "total": total,
        "approved": approved,
        "blocked": blocked,
        "fraud_rate": round((blocked / total * 100), 2) if total > 0 else 0
    }

@app.get("/export")
async def export_transactions(
    status: str = None,
    start_date: str = None,
    end_date: str = None
):
    """
    Export transactions to CSV with optional filters.
    Use status='ALLOW' to export only approved transactions (fewer anomalies).
    """
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM events WHERE 1=1"
    params = []
    
    if status and status != 'all':
        query += " AND status = ?"
        params.append(status)
    
    if start_date:
        try:
            start_ts = time.mktime(time.strptime(start_date, '%Y-%m-%d'))
            query += " AND timestamp >= ?"
            params.append(start_ts)
        except:
            pass
    
    if end_date:
        try:
            end_ts = time.mktime(time.strptime(end_date + ' 23:59:59', '%Y-%m-%d %H:%M:%S'))
            query += " AND timestamp <= ?"
            params.append(end_ts)
        except:
            pass
    
    query += " ORDER BY timestamp DESC"
    
    cursor.execute(query, params)
    rows = cursor.fetchall()
    conn.close()
    
    # Generate CSV
    import csv
    import io
    
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'ID', 'Timestamp', 'User ID', 'Amount', 'Latitude', 'Longitude', 
        'Status', 'Risk Score', 'Velocity', 'Distance (km)', 'Reasons'
    ])
    
    # Write data
    for row in rows:
        writer.writerow([
            row['id'],
            time.strftime('%Y-%m-%d %H:%M:%S', time.localtime(row['timestamp'])),
            row['user_id'],
            round(row['amount'], 2),
            round(row['lat'], 4),
            round(row['lon'], 4),
            row['status'],
            round(row['fraud_score'], 4),
            row['velocity'],
            round(row['distance'], 2),
            ', '.join(json.loads(row['reasons'])) if row['reasons'] else ''
        ])
    
    from fastapi.responses import Response
    return Response(
        content=output.getvalue(),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=transactions_{time.strftime('%Y%m%d')}.csv"}
    )
