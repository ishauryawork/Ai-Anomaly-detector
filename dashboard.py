import streamlit as st
import pandas as pd
import sqlite3
import json
import time
import plotly.express as px
import os

# --- Config ---
st.set_page_config(layout="wide", page_title="Fraud Guard AI 2026", page_icon="🛡️")
DB_PATH = "fraud_detection.db"

# --- CSS Styling ---
st.markdown("""
<style>
    .stMetric {
        background: #1E1E1E;
        padding: 15px;
        border-radius: 10px;
        border: 1px solid #333;
    }
    .stDataFrame {
        border: 1px solid #333;
    }
    h1, h2, h3 {
        color: #00FF99;
    }
</style>
""", unsafe_allow_html=True)

# --- DB Connection ---
def get_db():
    try:
        conn = sqlite3.connect(DB_PATH, check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn
    except:
        return None

# --- Initialize Database if not exists ---
def init_db():
    conn = get_db()
    if conn:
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
            condition_field TEXT,
            condition_operator TEXT,
            condition_value REAL,
            action TEXT
        )
        """)
        
        # Add default rules if they don't exist
        cursor.execute("SELECT COUNT(*) FROM rules")
        if cursor.fetchone()[0] == 0:
            default_rules = [
                ("High Value Transaction", "amount", ">", 10000, "BLOCK"),
                ("Suspicious Large Amount", "amount", ">", 5000, "BLOCK"),
                ("Spam Attack Detection", "velocity", ">", 5, "BLOCK"),
                ("Rapid Fire Fraud", "velocity", ">", 3, "BLOCK"),
            ]
            cursor.executemany(
                "INSERT INTO rules (name, condition_field, condition_operator, condition_value, action) VALUES (?, ?, ?, ?, ?)",
                default_rules
            )
        
        conn.commit()
        conn.close()
        return True
    return False

# Initialize database on startup
if not os.path.exists(DB_PATH):
    init_db()

# --- Sidebar Controls ---
st.sidebar.title("Control Panel")

# Kill Switch
st.sidebar.markdown("### Admin Actions")
conn = get_db()
kill_switch_state = "OFF"
if conn:
    cur = conn.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS config (key TEXT PRIMARY KEY, value TEXT)")
    cur.execute("SELECT value FROM config WHERE key='admin_override'")
    row = cur.fetchone()
    if row and row['value'] == "ALLOW":
        kill_switch_state = "ON"
    conn.close()

if st.sidebar.toggle("Kill Switch (Force Allow All)", value=(kill_switch_state == "ON")):
    conn = get_db()
    if conn:
        conn.execute("INSERT OR REPLACE INTO config (key, value) VALUES ('admin_override', 'ALLOW')")
        conn.commit()
        conn.close()
    st.sidebar.success("Strict Mode OVER RIDE: APPROVING ALL")
else:
    conn = get_db()
    if conn:
        conn.execute("DELETE FROM config WHERE key='admin_override'")
        conn.commit()
        conn.close()

# --- Main Layout ---
st.title("Real-Time Anomaly Detection Engine")
st.markdown("---")

tab1, tab2, tab3 = st.tabs(["Live Monitor", "Rule Engine", "User Forensics"])

# === TAB 1: Live Monitor ===
with tab1:
    st.caption("Manual Refresh Mode")
    
    def live_monitor_widget():
        # Refresh button with auto-rerun
        if st.button("Refresh Data", key="refresh_btn"):
            st.rerun()

        # Top Metrics Row
        col1, col2, col3, col4 = st.columns(4)
        
        # Map & Charts Row
        col_map, col_details = st.columns([2, 1])
        
        # Recent Transactions
        st.subheader("Live Transaction Log")
        table_container = st.empty()

        conn = get_db()
        if not conn:
            st.error("Waiting for DB connection...")
            return

        # Fetch Data
        try:
            df = pd.read_sql_query("SELECT * FROM events ORDER BY timestamp DESC LIMIT 100", conn)
        except Exception as e:
            st.error(f"Error fetching data: {e}")
            conn.close()
            return
        conn.close()
        
        if not df.empty:
            # Metrics
            total_tx = len(df)
            blocked = df[df['status'] == 'BLOCK'].count()['status']
            fraud_rate = (blocked / total_tx) * 100 if total_tx > 0 else 0
            
            col1.metric("Total Transactions", f"{total_tx}")
            col2.metric("Blocked", f"{blocked}", delta_color="inverse")
            col3.metric("Fraud Rate", f"{fraud_rate:.1f}%", delta_color="inverse")
            
            avg_vel = df['velocity'].mean() if 'velocity' in df else 0
            col4.metric("Avg Velocity", f"{avg_vel:.1f} tx/min")

            # Map
            map_data = df[['lat', 'lon']].copy()
            col_map.map(map_data, zoom=1)
            
            # Feature Importance
            blocked_txs = df[df['status'] == 'BLOCK']
            if not blocked_txs.empty:
                last_block = blocked_txs.iloc[0]
                try:
                    reasons = json.loads(last_block.get('reasons', '[]'))
                except:
                    reasons = [] # Fallback
                
                features = {
                    "Velocity": 45 if "HIGH_VELOCITY" in reasons else 10,
                    "Geo Mismatch": 30 if "IMPOSSIBLE_TRAVEL" in reasons else 5,
                    "AI Score": 25 if "AI_ANOMALY" in reasons else 5,
                    "Rule Hit": 50 if any(r.startswith("RULE:") for r in reasons) else 0
                }
                
                fig = px.bar(
                    x=list(features.values()),
                    y=list(features.keys()),
                    orientation='h',
                    title=f"Alert Analysis: User {last_block['user_id']}",
                    labels={'x': 'Risk Contribution %', 'y': 'Feature'},
                    color=list(features.values()),
                    
                )
                col_details.plotly_chart(fig, use_container_width=True)
            else:
                col_details.info("Waiting for anomalies...")

            # Data Table
            def highlight_row(row):
                if row['status'] == 'BLOCK':
                    return [f'background-color: #ff4b4b44'] * len(row)
                elif row['status'] == 'REFUNDED':
                    return [f'background-color: #ff0000; font-weight: bold'] * len(row) # Bright Red
                elif row['status'] == 'CAPTURED':
                    return [f'background-color: #00ff0044'] * len(row)
                return [''] * len(row)

            # Ensure we show enough columns. 'status' is already there.
            display_cols = ['timestamp', 'user_id', 'amount', 'status', 'reasons', 'velocity']
            styled_df = df[display_cols].head(10).style.apply(highlight_row, axis=1)
            table_container.dataframe(styled_df, use_container_width=True)
        else:
            col1.metric("Waiting for data...", "0")
            col2.metric("Approved", "0")
            col3.metric("Blocked", "0")
            col4.metric("Fraud Rate", "0%")
            col_map.info("No transaction data available yet. Run the simulator to generate transactions.")
            col_details.info("Run: python simulator.py")
            table_container.info("No transactions found. Start the simulator to see real-time data.")

    live_monitor_widget()

# === TAB 2: Rule Engine ===
with tab2:
    st.header("Dynamic Rules")
    st.caption("Create rules to block transactions instantly.")
    
    conn = get_db()
    if conn:
        with st.form("new_rule"):
            c1, c2, c3 = st.columns(3)
            name = c1.text_input("Rule Name", "Super High Amount")
            value = c2.number_input("Threshold Amount (₹)", 5000)
            op = c3.selectbox("Operator", [">", "<"])
            submitted = st.form_submit_button("Add Block Rule")
            
            if submitted:
                conn.execute("INSERT INTO rules (name, condition_field, condition_operator, condition_value, action) VALUES (?, ?, ?, ?, ?)",
                            (name, 'amount', op, value, 'BLOCK'))
                conn.commit()
                st.success(f"Rule '{name}' added!")
                st.rerun()
        
        # List Rules
        rules = pd.read_sql_query("SELECT * FROM rules", conn)
        if not rules.empty:
            st.dataframe(rules)
            if st.button("Delete All Rules"):
                conn.execute("DELETE FROM rules")
                conn.commit()
                st.rerun()
        else:
            st.info("No rules active.")
        conn.close()

# === TAB 3: User Forensics ===
with tab3:
    st.header("Investigate User")
    target_user = st.text_input("Enter User ID (e.g., user_5)")
    
    if target_user:
        conn = get_db()
        if conn:
            user_txs = pd.read_sql_query("SELECT * FROM events WHERE user_id = ? ORDER BY timestamp DESC", conn, params=(target_user,))
            conn.close()
            
            if not user_txs.empty:
                st.metric("Total Transactions", len(user_txs))
                blocked_count = len(user_txs[user_txs['status'] == 'BLOCK'])
                st.metric("Blocks Triggered", blocked_count, delta_color="inverse")
                
                # Show path on map
                st.map(user_txs[['lat', 'lon']])
                
                st.dataframe(user_txs[['timestamp', 'amount', 'status', 'reasons', 'velocity', 'distance']])
            else:
                st.warning("No history found for this user.")

# --- Footer ---
st.markdown("---")
st.markdown("**Fraud Detection Engine** - AI-Powered Transaction Monitoring")

