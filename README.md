# Fraud Detection Dashboard - Netlify Deployment Guide

## 🚀 Quick Deploy to Netlify

### Option 1: Deploy via Netlify CLI

```bash
# Install Netlify CLI
npm install -g netlify-cli

# Login to Netlify
netlify login

# Navigate to the project
cd /Users/shauryakapoor/Downloads/fraud_detection_demo

# Deploy to Netlify
netlify deploy --prod --dir=public
```

### Option 2: Deploy via GitHub

1. Push this project to a GitHub repository
2. Connect your GitHub repo to Netlify
3. Netlify will automatically detect the `netlify.toml` configuration
4. Click "Deploy site"

### Option 3: Drag & Drop

1. Build the static site: `npm run build` (if using a build process)
2. Or just use the `public` folder as-is
3. Go to https://app.netlify.com/drop
4. Drag and drop the `public` folder

## 📁 Project Structure for Netlify

```
fraud_detection_demo/
├── public/                          # Static frontend (Netlify will serve this)
│   ├── index.html                   # Main dashboard page
│   ├── css/
│   │   └── style.css               # Dashboard styling
│   └── js/
│       └── app.js                  # Frontend JavaScript
├── netlify/
│   ├── netlify.toml                # Netlify configuration
│   └── functions/
│       └── api/                    # Serverless functions
│           ├── transactions.js     # GET transactions
│           ├── analytics.js        # GET analytics
│           ├── export.js           # GET CSV export
│           └── health.js           # Health check
│       └── utils/
│           ├── database.py         # Database utilities
│           └── model.py            # ML model utilities
├── model_trainer.py                # ML model trainer (run locally)
├── model.joblib                    # Trained ML model
└── requirements.txt                # Python dependencies
```

## 🔧 API Endpoints

### Local Development
- **Dashboard**: http://localhost:8000
- **API**: http://localhost:8000
- **API Docs**: http://localhost:8000/docs

### Netlify Functions (Production)
- **Transactions API**: `/.netlify/functions/api/transactions`
- **Analytics API**: `/.netlify/functions/api/analytics`
- **Export API**: `/.netlify/functions/api/export`
- **Health Check**: `/.netlify/functions/api/health`

## 📊 CSV Export with Reduced Anomalies

### Export Only Approved Transactions (Fewer Anomalies)
```bash
# Export only approved transactions
curl "https://your-site.netlify.app/.netlify/functions/api/export?status=ALLOW" \
  -o transactions_clean.csv
```

### Export with Date Range
```bash
# Export transactions from a specific date
curl "https://your-site.netlify.app/.netlify/functions/api/export?start_date=2024-01-01&end_date=2024-01-31" \
  -o transactions_january.csv
```

### Export Approved Only with Date Range
```bash
# Export only approved transactions from January 2024
curl "https://your-site.netlify.app/.netlify/functions/api/export?status=ALLOW&start_date=2024-01-01&end_date=2024-01-31" \
  -o approved_transactions_january.csv
```

## 🛠️ Local Development

### Setup
```bash
# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Generate ML model
python model_trainer.py

# Start backend API
uvicorn main:app --host 0.0.0.0 --port 8000

# In another terminal, serve the static frontend
npx serve public
```

### Testing the Static Frontend Locally
```bash
# Using Netlify CLI dev server
netlify dev
```

## 📈 Features

### Dashboard Features
- **Real-time Transaction Monitoring**: View all transactions with fraud detection results
- **Interactive Charts**: Volume trends, fraud type distribution, risk analysis
- **CSV Export**: Export filtered transaction data with customizable parameters
- **Analytics Tab**: Detailed fraud trends and user risk analysis
- **Settings**: Adjust detection thresholds and model sensitivity

### Fraud Detection Methods
1. **Velocity Detection**: Detects rapid successive transactions
2. **Impossible Travel**: Flags transactions from geographically impossible locations
3. **ML Anomaly Detection**: Isolation Forest algorithm for pattern recognition
4. **Custom Rules**: Dynamic rule engine for custom fraud detection

## 🔒 Security Notes

- **Demo Mode**: The current implementation uses synthetic data for demonstration
- **Production**: Replace with real database and authentication for production use
- **API Keys**: Use environment variables for sensitive credentials
- **CORS**: Configure CORS policies for production deployment

## 📝 Environment Variables

For production deployment, set these environment variables in Netlify:

```
# Database (if using external database)
DB_PATH=/tmp/fraud_detection.db

# ML Model
MODEL_PATH=model.joblib

# Razorpay (if using payment integration)
RAZORPAY_KEY_ID=your_key_id
RAZORPAY_KEY_SECRET=your_key_secret
WEBHOOK_SECRET=your_webhook_secret
```

## 🐳 Docker Deployment (Alternative)

If you prefer Docker:

```bash
# Build and run with Docker Compose
docker-compose up -d

# Access services
# API: http://localhost:8000
# Dashboard: http://localhost:8501
```

## 📄 License

This project is for demonstration purposes.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

---

**Note**: The ML model has been configured with reduced sensitivity (2% contamination rate) to decrease the number of flagged anomalies. You can adjust this in `model_trainer.py` by changing the `contamination` parameter.

