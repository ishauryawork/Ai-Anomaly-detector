// Netlify Function: Transactions API
const { generateSampleTransactions } = require('../utils/model');

exports.handler = async function(event, context) {
    // Enable CORS
    const headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET, POST, OPTIONS',
        'Content-Type': 'application/json'
    };
    
    // Handle preflight
    if (event.httpMethod === 'OPTIONS') {
        return { statusCode: 200, headers, body: '' };
    }
    
    try {
        // Generate sample transactions for demo
        // In production, this would read from a database
        const transactions = generateSampleTransactions(100);
        
        return {
            statusCode: 200,
            headers,
            body: JSON.stringify({
                success: true,
                transactions: transactions
            })
        };
        
    } catch (error) {
        console.error('Error fetching transactions:', error);
        
        return {
            statusCode: 500,
            headers,
            body: JSON.stringify({
                success: false,
                error: 'Failed to fetch transactions'
            })
        };
    }
};

