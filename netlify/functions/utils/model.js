// Netlify Function: Model Utilities (JavaScript)
// This provides the same functionality as model.py but for JavaScript/Node.js environment

/**
 * Simple rule-based fraud detection
 */
function predictFraud(transactionData) {
    const amount = transactionData.amount || 0;
    const velocity = transactionData.velocity || 1;
    const distance = transactionData.distance || 0;
    const hour = transactionData.hour || 12;
    
    let riskFactors = 0;
    
    // High amount check
    if (amount > 1000) {
        riskFactors += 0.3;
    } else if (amount > 500) {
        riskFactors += 0.2;
    }
    
    // High velocity check
    if (velocity > 5) {
        riskFactors += 0.3;
    } else if (velocity > 3) {
        riskFactors += 0.1;
    }
    
    // Impossible travel check
    if (distance > 500) {
        riskFactors += 0.4;
    }
    
    // Unusual hour check
    if (hour < 6 || hour > 22) {
        riskFactors += 0.1;
    }
    
    // Determine if fraud
    const isFraud = riskFactors >= 0.5;
    
    return {
        prediction: isFraud ? 'BLOCK' : 'ALLOW',
        fraudScore: Math.min(1, riskFactors),
        isAnomaly: isFraud
    };
}

/**
 * Generate reasons for the fraud detection result
 */
function generateReasons(predictionResult, txData) {
    const reasons = [];
    const fraudScore = predictionResult.fraudScore;
    
    if (fraudScore > 0.5) {
        if (txData.amount > 500) {
            reasons.push('HIGH_AMOUNT');
        }
        if (txData.velocity > 5) {
            reasons.push('HIGH_VELOCITY');
        }
        if (txData.distance > 500) {
            reasons.push('IMPOSSIBLE_TRAVEL');
        }
        if (txData.hour < 6 || txData.hour > 22) {
            reasons.push('UNUSUAL_HOUR');
        }
        if (predictionResult.isAnomaly) {
            reasons.push('AI_ANOMALY');
        }
    }
    
    if (reasons.length === 0) {
        reasons.push('Normal');
    }
    
    return reasons;
}

/**
 * Generate sample transactions for demo purposes
 */
function generateSampleTransactions(n = 100) {
    const transactions = [];
    
    for (let i = 0; i < n; i++) {
        // Generate mostly normal transactions (90% normal, 10% fraud)
        const isFraud = Math.random() < 0.1;
        
        let amount, lat, lon, hour;
        
        if (isFraud) {
            // Generate fraudulent transaction
            amount = 500 + Math.random() * 1500; // 500-2000
            lat = 20 + Math.random() * 30; // 20-50
            lon = -120 + Math.random() * 60; // -120 to -60
            hour = Math.floor(Math.random() * 6); // 0-5 (night time)
        } else {
            // Generate normal transaction
            amount = 10 + Math.random() * 190; // 10-200
            lat = 40.7128 + (Math.random() * 0.2 - 0.1); // NYC with small variation
            lon = -74.0060 + (Math.random() * 0.2 - 0.1);
            hour = Math.floor(Math.random() * 17) + 6; // 6-22 (day time)
        }
        
        const txData = {
            amount: amount,
            lat: lat,
            lon: lon,
            hour: hour,
            velocity: Math.floor(Math.random() * 10) + 1,
            distance: Math.random() * 100
        };
        
        const result = predictFraud(txData);
        
        transactions.push({
            id: i + 1,
            timestamp: 1735555200 + (i * 60), // Timestamps
            user_id: `user_${Math.floor(Math.random() * 20) + 1}`,
            amount: Math.round(amount * 100) / 100,
            lat: Math.round(lat * 10000) / 10000,
            lon: Math.round(lon * 10000) / 10000,
            status: result.prediction,
            reasons: generateReasons(result, txData),
            velocity: txData.velocity,
            distance: Math.round(txData.distance * 10) / 10,
            fraud_score: Math.round(result.fraudScore * 1000) / 1000
        });
    }
    
    return transactions;
}

// Export functions for use in other modules
module.exports = {
    predictFraud,
    generateReasons,
    generateSampleTransactions
};

