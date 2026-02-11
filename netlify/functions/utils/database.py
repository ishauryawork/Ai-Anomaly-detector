import json
import sqlite3
import os

DB_PATH = os.environ.get('DB_PATH', '/tmp/fraud_detection.db')

def get_db():
    """Get database connection"""
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize database tables"""
    conn = get_db()
    cursor = conn.cursor()
    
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
    
    conn.commit()
    conn.close()

def get_all_transactions(limit=100):
    """Get all transactions from database"""
    conn = get_db()
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM events 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (limit,))
    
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
    
    return transactions

def get_filtered_transactions(status=None, start_date=None, end_date=None):
    """Get filtered transactions for CSV export"""
    conn = get_db()
    cursor = conn.cursor()
    
    query = "SELECT * FROM events WHERE 1=1"
    params = []
    
    if status and status != 'all':
        query += " AND status = ?"
        params.append(status)
    
    if start_date:
        query += " AND timestamp >= ?"
        params.append(start_date)
    
    if end_date:
        query += " AND timestamp <= ?"
        params.append(end_date)
    
    query += " ORDER BY timestamp DESC"
    
    cursor.execute(query, params)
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
    
    return transactions

def get_analytics():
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
        'total': total,
        'approved': approved,
        'blocked': blocked,
        'fraud_rate': (blocked / total * 100) if total > 0 else 0
    }

