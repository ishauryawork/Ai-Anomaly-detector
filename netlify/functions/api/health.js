// Netlify Function: Health Check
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
    
    return {
        statusCode: 200,
        headers,
        body: JSON.stringify({
            success: true,
            status: 'healthy',
            timestamp: new Date().toISOString(),
            service: 'Fraud Detection API',
            version: '1.0.0'
        })
    };
};

