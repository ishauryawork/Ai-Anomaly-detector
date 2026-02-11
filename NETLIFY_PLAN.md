# Netlify Deployment & CSV Export Plan

## Goals:
1. **Decrease anomaly in CSV export** - Generate cleaner transaction data with fewer flagged anomalies
2. **Make deployable on Netlify** - Create a serverless-ready architecture

## Approach:

### Part 1: Netlify Deployment Architecture

Since Netlify doesn't natively support Streamlit/FastAPI, we'll create:

1. **Static Frontend** (HTML/CSS/JS)
   - Modern dashboard UI without Streamlit dependency
   - Interactive charts using Chart.js
   - CSV export functionality
   - Responsive design

2. **Netlify Functions** (Backend)
   - AWS Lambda functions via Netlify
   - Python runtime for ML inference
   - API endpoints for fraud detection
   - Database (SQLite or cloud-based)

3. **File Structure**:
   ```
   / (root)
     ├── netlify/                    # Netlify configuration
     │   ├── netlify.toml           # Netlify build config
     │   └── functions/             # Serverless functions
     │       ├── api/               # API functions
     │       │   ├── detect.py      # Main fraud detection
     │       │   ├── export.py      # CSV export
     │       │   └── health.py      # Health check
     │       └── utils/             # Shared utilities
     │           ├── model.py       # ML model loading
     │           ├── database.py    # DB operations
     │           └── fraud_logic.py # Detection logic
     ├── public/                    # Static frontend
     │   ├── index.html            # Main dashboard
     │   ├── css/style.css         # Styling
     │   ├── js/app.js             # Frontend logic
     │   └── assets/               # Static assets
     ├── scripts/                  # Deployment scripts
     │   ├── build.sh              # Build script
     │   └── deploy.sh             # Deployment script
     └── README.md                 # Deployment instructions
   ```

### Part 2: CSV Export with Reduced Anomalies

Options for decreasing anomalies:

**Option A: Filter Export**
- Export only transactions with status != 'BLOCK'
- Clean dataset with legitimate transactions only

**Option B: Adjust Model Sensitivity**
- Lower contamination parameter in Isolation Forest
- Make ML model less sensitive to anomalies

**Option C: Generate Synthetic Normal Data**
- Create clean CSV with synthetic legitimate transactions
- Remove or flag anomalous transactions

**Selected Approach**: Option A (Filter Export) with Option B (Adjust Sensitivity)

### Implementation Steps:

1. **Create static frontend** (HTML/CSS/JS)
   - Modern dashboard design
   - Real-time transaction feed
   - Interactive charts
   - CSV export button

2. **Create Netlify Functions**
   - Python-based serverless functions
   - Model inference capability
   - Database operations

3. **Modify ML Model**
   - Reduce contamination parameter
   - Adjust decision threshold
   - Generate new model.joblib

4. **Create CSV Export Function**
   - Filter out blocked transactions
   - Clean data export
   - Download functionality

5. **Deployment Configuration**
   - netlify.toml configuration
   - Build settings
   - Environment variables

## Files to Create/Modify:

### New Files:
1. `public/index.html` - Static dashboard frontend
2. `public/css/style.css` - Dashboard styling
3. `public/js/app.js` - Frontend JavaScript
4. `netlify/functions/api/detect.py` - Fraud detection API
5. `netlify/functions/api/export.py` - CSV export API
6. `netlify/netlify.toml` - Netlify configuration
7. `scripts/deploy.sh` - Deployment script

### Modified Files:
1. `model_trainer.py` - Adjust model sensitivity
2. `main.py` - Add CSV export endpoint

## Commands:

```bash
# Test locally
netlify dev

# Deploy to Netlify
netlify deploy --prod

# Or use CI/CD
git add .
git commit -m "Netlify deployment"
git push origin main
```

## Estimated Time:
- Static frontend: 2-3 hours
- Netlify functions: 2-3 hours
- Model adjustment: 1 hour
- Testing & deployment: 1-2 hours
- **Total: 6-9 hours**

## Success Criteria:
- [ ] Static dashboard loads correctly
- [ ] Fraud detection API works via Netlify Functions
- [ ] CSV export generates clean data
- [ ] Model flags fewer anomalies
- [ ] Successfully deployed to Netlify URL
- [ ] All features functional in production

