// Netlify Function: Export API
const { generateSampleTransactions } = require('../utils/model');

exports.handler = async function(event, context) {
    // Enable CORS
    const headers = {
        'Access-Control-Allow-Origin': '*',
        'Access-Control-Allow-Headers': 'Content-Type',
        'Access-Control-Allow-Methods': 'GET, OPTIONS',
        'Content-Type': 'text/csv'
    };
    
    // Handle preflight
    if (event.httpMethod === 'OPTIONS') {
        return { statusCode: 200, headers, body: '' };
    }
    
    try {
        // Parse query parameters
        const params = event.queryStringParameters || {};
        const statusFilter = params.status || 'all';
        const startDate = params.start_date;
        const endDate = params.end_date;
        
        // Generate sample transactions
        let transactions = generateSampleTransactions(100);
        
        // Apply filters
        if (statusFilter !== 'all') {
            transactions = transactions.filter(tx => tx.status === statusFilter);
        }
        
        // Generate CSV
        const csv = generateCSV(transactions);
        
        return {
            statusCode: 200,
            headers: {
                ...headers,
                'Content-Disposition': `attachment; filename="transactions_${new Date().toISOString().split('T')[0]}.csv"`
            },
            body: csv
        };
        
    } catch (error) {
        console.error('Error exporting transactions:', error);
        
        return {
            statusCode: 500,
            headers,
            body: JSON.stringify({
                success: false,
                error: 'Failed to export transactions'
            })
        };
    }
};

function generateCSV(transactions) {
    if (!transactions || transactions.length === 0) {
        return 'No transactions to export';
    }
    
    // CSV header
    const headers = [
        'ID',
        'Timestamp',
        'User ID',
        'Amount',
        'Latitude',
        'Longitude',
        'Status',
        'Risk Score',
        'Velocity',
        'Distance (km)',
        'Reasons'
    ];
    
    // CSV rows
    const rows = transactions.map(tx => [
        tx.id,
        new Date(tx.timestamp * 1000).toISOString(),
        tx.user_id,
        tx.amount.toFixed(2),
        tx.lat.toFixed(4),
        tx.lon.toFixed(4),
        tx.status,
        (tx.fraud_score * 100).toFixed(1) + '%',
        tx.velocity,
        tx.distance.toFixed(1),
        tx.reasons.join('; ')
    ]);
    
    // Combine header and rows
    const csvContent = [
        headers.join(','),
        ...rows.map(row => row.map(cell => `"${String(cell).replace(/"/g, '""')}"`).join(','))
    ].join('\n');
    
    return csvContent;
}

