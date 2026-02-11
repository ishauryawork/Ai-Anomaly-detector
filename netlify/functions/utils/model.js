// Netlify Functions - Model Utilities

/**
 * Generate sample transactions for demo purposes
 * In production, this would query a real database
 */
function generateSampleTransactions(count = 100) {
    const transactions = [];
    const statuses = ['ALLOW', 'BLOCK'];
    const users = [
        'user_1', 'user_2', 'user_3', 'user_4', 'user_5',
        'user_6', 'user_7', 'user_8', 'user_9', 'user_10'
    ];
    const fraudReasons = [
        'HIGH_VELOCITY',
        'IMPOSSIBLE_TRAVEL',
        'AI_ANOMALY',
        'RULE: High Value Transaction'
    ];
    
    for (let i = 0; i < count; i++) {
        const isBlocked = Math.random() < 0.15; // 15% fraud rate
        const userId = users[Math.floor(Math.random() * users.length)];
        
        // Generate timestamp within last 24 hours
        const timestamp = Date.now() / 1000 - Math.random() * 86400;
        
        // Generate amount (higher amounts more likely to be blocked)
        const baseAmount = Math.random() * 500;
        const amount = isBlocked 
            ? baseAmount + Math.random() * 5000  // Higher amounts for fraud
            : baseAmount;
        
        // Generate location
        const lat = 40.7128 + (Math.random() - 0.5) * 0.1; // NYC area
        const lon = -74.0060 + (Math.random() - 0.5) * 0.1;
        
        // Generate velocity
        const velocity = isBlocked 
            ? Math.floor(Math.random() * 8) + 3  // Higher velocity for fraud
            : Math.floor(Math.random() * 3) + 1;
        
        // Generate distance (km)
        const distance = isBlocked 
            ? Math.random() * 1000 + 500  // Impossible travel
            : Math.random() * 50;
        
        // Generate fraud score (negative for anomalies in Isolation Forest)
        const fraudScore = isBlocked 
            ? -(Math.random() * 0.3 + 0.4)  // -0.4 to -0.7
            : Math.random() * 0.3 - 0.2;    // -0.2 to 0.1
        
        // Generate reasons
        const reasons = [];
        if (isBlocked) {
            const numReasons = Math.floor(Math.random() * 2) + 1;
            for (let j = 0; j < numReasons; j++) {
                reasons.push(fraudReasons[Math.floor(Math.random() * fraudReasons.length)]);
            }
        }
        
        transactions.push({
            id: i + 1,
            timestamp: timestamp,
            user_id: userId,
            amount: Math.round(amount * 100) / 100,
            lat: Math.round(lat * 10000) / 10000,
            lon: Math.round(lon * 10000) / 10000,
            status: isBlocked ? 'BLOCK' : 'ALLOW',
            reasons: reasons,
            velocity: velocity,
            distance: Math.round(distance * 100) / 100,
            fraud_score: Math.round(fraudScore * 10000) / 10000
        });
    }
    
    // Sort by timestamp (most recent first)
    transactions.sort((a, b) => b.timestamp - a.timestamp);
    
    return transactions;
}

/**
 * Generate analytics summary from transactions
 */
function generateAnalytics(transactions) {
    const total = transactions.length;
    const approved = transactions.filter(t => t.status === 'ALLOW').length;
    const blocked = transactions.filter(t => t.status === 'BLOCK').length;
    const fraudRate = total > 0 ? Math.round((blocked / total) * 10000) / 100 : 0;
    
    // Calculate risk distribution
    const lowRisk = transactions.filter(t => t.fraud_score > -0.3).length;
    const mediumRisk = transactions.filter(t => t.fraud_score >= -0.5 && t.fraud_score <= -0.3).length;
    const highRisk = transactions.filter(t => t.fraud_score < -0.5).length;
    
    // Calculate trend data (by hour)
    const trendMap = {};
    transactions.forEach(t => {
        const hour = new Date(t.timestamp * 1000).getHours();
        if (!trendMap[hour]) {
            trendMap[hour] = { total: 0, blocked: 0 };
        }
        trendMap[hour].total++;
        if (t.status === 'BLOCK') {
            trendMap[hour].blocked++;
        }
    });
    
    const trendLabels = [];
    const trendValues = [];
    Object.keys(trendMap).sort((a, b) => a - b).forEach(hour => {
        trendLabels.push(`${hour}:00`);
        const rate = trendMap[hour].total > 0 
            ? Math.round((trendMap[hour].blocked / trendMap[hour].total) * 100) 
            : 0;
        trendValues.push(rate);
    });
    
    // Calculate top risk users
    const userStats = {};
    transactions.forEach(t => {
        if (!userStats[t.user_id]) {
            userStats[t.user_id] = { count: 0, blocked: 0 };
        }
        userStats[t.user_id].count++;
        if (t.status === 'BLOCK') {
            userStats[t.user_id].blocked++;
        }
    });
    
    const topUsers = Object.entries(userStats)
        .map(([name, stats]) => ({
            name,
            count: stats.count,
            risk: stats.count > 0 
                ? Math.round((stats.blocked / stats.count) * 100) 
                : 0
        }))
        .sort((a, b) => b.risk - a.risk)
        .slice(0, 5);
    
    return {
        total,
        approved,
        blocked,
        fraudRate,
        riskDistribution: {
            low: lowRisk,
            medium: mediumRisk,
            high: highRisk
        },
        trend: {
            labels: trendLabels,
            values: trendValues
        },
        topUsers
    };
}

module.exports = {
    generateSampleTransactions,
    generateAnalytics
};

