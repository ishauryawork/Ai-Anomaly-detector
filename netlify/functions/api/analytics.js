// Netlify Function: Analytics API
const { generateSampleTransactions } = require('../utils/model');

exports.handler = async function(event, context) {
    // Enable CORS
    const headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Content-Type': 'application/json'
    };
    
    // Handle preflight
    if (event.httpMethod === 'OPTIONS') {
        return { statusCode: 200, headers, body: '' };
    }
    
    try {
        // Generate sample transactions for analytics
        const transactions = generateSampleTransactions(100);
        
        // Calculate analytics
        const total = transactions.length;
        const approved = transactions.filter(tx => tx.status === 'ALLOW').length;
        const blocked = transactions.filter(tx => tx.status === 'BLOCK').length;
        
        // Risk distribution
        const riskDistribution = {
            low: transactions.filter(tx => tx.fraud_score < 0.3).length,
            medium: transactions.filter(tx => tx.fraud_score >= 0.3 && tx.fraud_score < 0.6).length,
            high: transactions.filter(tx => tx.fraud_score >= 0.6).length
        };
        
        // Top risk users
        const userStats = {};
        transactions.forEach(tx => {
            if (!userStats[tx.user_id]) {
                userStats[tx.user_id] = {
                    name: tx.user_id,
                    count: 0,
                    totalRisk: 0
                };
            }
            userStats[tx.user_id].count++;
            userStats[tx.user_id].totalRisk += tx.fraud_score;
        });
        
        const topUsers = Object.values(userStats)
            .map(user => ({
                ...user,
                risk: Math.round((user.totalRisk / user.count) * 100)
            }))
            .sort((a, b) => b.risk - a.risk)
            .slice(0, 5);
        
        // Trend data (simplified - last 10 hours)
        const trend = {
            labels: Array.from({ length: 10 }, (_, i) => `${9 - i}h ago`),
            values: Array.from({ length: 10 }, () => Math.random() * 20 + 5) // Random fraud rates 5-25%
        };
        
        return {
            statusCode: 200,
            headers,
            body: JSON.stringify({
                success: true,
                data: {
                    total,
                    approved,
                    blocked,
                    fraudRate: ((blocked / total) * 100).toFixed(1),
                    riskDistribution,
                    topUsers,
                    trend
                }
            })
        };
        
    } catch (error) {
        console.error('Error fetching analytics:', error);
        
        return {
            statusCode: 500,
            headers,
            body: JSON.stringify({
                success: false,
                error: 'Failed to fetch analytics'
            })
        };
    }
};

