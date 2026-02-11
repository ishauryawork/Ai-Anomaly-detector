// Fraud Detection Dashboard - JavaScript Application

// Configuration
// Use local API when available, fallback to Netlify functions for demo
const API_BASE_URL = window.location.hostname === 'localhost' 
    ? 'http://localhost:8000' 
    : '/api';

// Auto-refresh configuration (in milliseconds)
const AUTO_REFRESH_INTERVAL = 5000; // Refresh every 5 seconds
let autoRefreshEnabled = true;
let autoRefreshTimer = null;

// State
let transactions = [];
let allTransactions = [];
let charts = {};

// Initialize the application
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

async function initializeApp() {
    // Setup navigation
    setupNavigation();
    
    // Setup event listeners
    setupEventListeners();
    
    // Load initial data
    await loadDashboardData();
    
    // Initialize charts
    initializeCharts();
}

// Navigation Setup
function setupNavigation() {
    const navItems = document.querySelectorAll('.nav-item');
    
    navItems.forEach(item => {
        item.addEventListener('click', function(e) {
            e.preventDefault();
            
            // Remove active class from all items
            navItems.forEach(nav => nav.classList.remove('active'));
            
            // Add active class to clicked item
            this.classList.add('active');
            
            // Show corresponding tab
            const tabId = this.getAttribute('data-tab');
            showTab(tabId);
        });
    });
}

function showTab(tabId) {
    // Hide all tab contents
    document.querySelectorAll('.tab-content').forEach(tab => {
        tab.classList.remove('active');
    });
    
    // Show selected tab
    const selectedTab = document.getElementById(`${tabId}-tab`);
    if (selectedTab) {
        selectedTab.classList.add('active');
        
        // Load tab-specific data
        if (tabId === 'analytics') {
            loadAnalytics();
        } else if (tabId === 'transactions') {
            loadAllTransactions();
        } else if (tabId === 'export') {
            updateExportPreview();
        }
    }
}

// Event Listeners Setup
function setupEventListeners() {
    // Refresh button
    document.getElementById('refresh-btn').addEventListener('click', function() {
        loadDashboardData();
        showToast('success', 'Data refreshed successfully');
    });
    
    // Export button
    document.getElementById('export-btn').addEventListener('click', function() {
        showTab('export');
    });
    
    // Search input
    document.getElementById('search-input').addEventListener('input', function() {
        filterTransactions(this.value);
    });
    
    // Status filter
    document.getElementById('status-filter').addEventListener('change', function() {
        filterTransactionsByStatus(this.value);
    });
    
    // Generate CSV button
    document.getElementById('generate-csv-btn').addEventListener('click', function() {
        generateCSV();
    });
    
    // Export option changes
    document.getElementById('export-status').addEventListener('change', updateExportPreview);
    document.getElementById('export-start-date').addEventListener('change', updateExportPreview);
    document.getElementById('export-end-date').addEventListener('change', updateExportPreview);
    
    // Settings sliders
    const velocitySlider = document.getElementById('velocity-threshold');
    const distanceSlider = document.getElementById('distance-threshold');
    const riskSlider = document.getElementById('risk-threshold');
    
    if (velocitySlider) {
        velocitySlider.addEventListener('input', function() {
            document.getElementById('velocity-value').textContent = this.value;
        });
    }
    
    if (distanceSlider) {
        distanceSlider.addEventListener('input', function() {
            document.getElementById('distance-value').textContent = this.value;
        });
    }
    
    if (riskSlider) {
        riskSlider.addEventListener('input', function() {
            document.getElementById('risk-value').textContent = this.value;
        });
    }
    
    // Save settings button
    document.getElementById('save-settings-btn').addEventListener('click', function() {
        saveSettings();
    });
}

// Data Loading Functions
async function loadDashboardData() {
    showLoading(true);
    
    try {
        const response = await fetch(`${API_BASE_URL}/transactions`);
        const data = await response.json();
        
        transactions = data.transactions || [];
        updateDashboardStats();
        renderTransactionsTable();
        updateCharts();
        
    } catch (error) {
        console.error('Error loading dashboard data:', error);
        showToast('error', 'Failed to load dashboard data');
    } finally {
        showLoading(false);
    }
}

async function loadAllTransactions() {
    const tbody = document.getElementById('all-transactions-body');
    tbody.innerHTML = '<tr class="loading-row"><td colspan="10">Loading transactions...</td></tr>';
    
    try {
        const response = await fetch(`${API_BASE_URL}/transactions`);
        const data = await response.json();
        
        allTransactions = data.transactions || [];
        renderAllTransactionsTable();
        
    } catch (error) {
        console.error('Error loading all transactions:', error);
        tbody.innerHTML = '<tr class="loading-row"><td colspan="10">Error loading transactions</td></tr>';
    }
}

async function loadAnalytics() {
    try {
        // Load analytics data
        const response = await fetch(`${API_BASE_URL}/analytics`);
        const data = await response.json();
        
        updateAnalyticsCharts(data);
        
    } catch (error) {
        console.error('Error loading analytics:', error);
    }
}

// Dashboard Stats Update
function updateDashboardStats() {
    const total = transactions.length;
    const approved = transactions.filter(t => t.status === 'ALLOW').length;
    const blocked = transactions.filter(t => t.status === 'BLOCK').length;
    const fraudRate = total > 0 ? ((blocked / total) * 100).toFixed(1) : 0;
    
    document.getElementById('total-transactions').textContent = total;
    document.getElementById('approved-transactions').textContent = approved;
    document.getElementById('blocked-transactions').textContent = blocked;
    document.getElementById('fraud-rate').textContent = `${fraudRate}%`;
}

// Normalize fraud score to 0-1 range
function normalizeFraudScore(score) {
    // Isolation Forest scores are negative for anomalies (-0.5 to -1 for anomalies)
    // Convert to 0-1 scale where 1 = highest fraud risk
    if (score < 0) {
        return Math.abs(score); // -0.65 becomes 0.65
    }
    return score;
}

// Transactions Table Rendering
function renderTransactionsTable() {
    const tbody = document.getElementById('transactions-body');
    
    if (transactions.length === 0) {
        tbody.innerHTML = '<tr class="loading-row"><td colspan="6">No transactions found</td></tr>';
        return;
    }
    
    // Show latest 10 transactions
    const recentTx = transactions.slice(0, 10);
    
    tbody.innerHTML = recentTx.map(tx => {
        const normalizedScore = normalizeFraudScore(tx.fraud_score);
        return `
        <tr>
            <td><strong>${escapeHtml(tx.user_id)}</strong></td>
            <td>$${tx.amount.toFixed(2)}</td>
            <td>
                <span class="status-badge ${tx.status === 'ALLOW' ? 'approved' : 'blocked'}">
                    <i class="fas ${tx.status === 'ALLOW' ? 'fa-check' : 'fa-times'}"></i>
                    ${tx.status}
                </span>
            </td>
            <td>
                <div class="risk-score">
                    <div class="risk-fill ${getRiskClass(normalizedScore)}" 
                             style="width: ${Math.min(normalizedScore * 100, 100)}%"></div>
                    <span>${(normalizedScore * 100).toFixed(0)}%</span>
                </div>
            </td>
            <td>
                <div class="reasons-tags">
                    ${renderReasons(tx.reasons)}
                </div>
            </td>
            <td>${formatTime(tx.timestamp)}</td>
        </tr>
    `}).join('');
}

function renderAllTransactionsTable() {
    const tbody = document.getElementById('all-transactions-body');
    
    if (allTransactions.length === 0) {
        tbody.innerHTML = '<tr class="loading-row"><td colspan="10">No transactions found</td></tr>';
        return;
    }
    
    tbody.innerHTML = allTransactions.map(tx => {
        const normalizedScore = normalizeFraudScore(tx.fraud_score);
        return `
        <tr>
            <td>${tx.id}</td>
            <td><strong>${escapeHtml(tx.user_id)}</strong></td>
            <td>$${tx.amount.toFixed(2)}</td>
            <td>${tx.lat.toFixed(4)}, ${tx.lon.toFixed(4)}</td>
            <td>
                <span class="status-badge ${tx.status === 'ALLOW' ? 'approved' : 'blocked'}">
                    <i class="fas ${tx.status === 'ALLOW' ? 'fa-check' : 'fa-times'}"></i>
                    ${tx.status}
                </span>
            </td>
            <td>
                <div class="risk-score">
                    <div class="risk-fill ${getRiskClass(normalizedScore)}" 
                             style="width: ${Math.min(normalizedScore * 100, 100)}%"></div>
                    <span>${(normalizedScore * 100).toFixed(0)}%</span>
                </div>
            </td>
            <td>${tx.velocity}</td>
            <td>${tx.distance ? tx.distance.toFixed(1) : 0} km</td>
            <td>
                <div class="reasons-tags">
                    ${renderReasons(tx.reasons)}
                </div>
            </td>
            <td>${formatTime(tx.timestamp)}</td>
        </tr>
    `}).join('');
}

function renderReasons(reasons) {
    if (!reasons || reasons.length === 0) {
        return '<span class="reason-tag">Normal</span>';
    }
    
    return reasons.map(reason => {
        const isHighRisk = ['HIGH_VELOCITY', 'IMPOSSIBLE_TRAVEL', 'AI_ANOMALY', 'RULE:'].some(r => reason.includes(r));
        return `<span class="reason-tag ${isHighRisk ? 'highlight' : ''}">${escapeHtml(reason)}</span>`;
    }).join('');
}

function getRiskClass(score) {
    if (score < 0.3) return 'low';
    if (score < 0.6) return 'medium';
    return 'high';
}

// Filtering Functions
function filterTransactions(query) {
    if (!query) {
        renderTransactionsTable();
        return;
    }
    
    const filtered = transactions.filter(tx => 
        tx.user_id.toLowerCase().includes(query.toLowerCase()) ||
        tx.status.toLowerCase().includes(query.toLowerCase())
    );
    
    renderFilteredTable(filtered, 'transactions-body');
}

function filterTransactionsByStatus(status) {
    if (status === 'all') {
        renderAllTransactionsTable();
        return;
    }
    
    const filtered = allTransactions.filter(tx => tx.status === status);
    renderFilteredTable(filtered, 'all-transactions-body', true);
}

function renderFilteredTable(filteredData, tbodyId, isFullTable = false) {
    const tbody = document.getElementById(tbodyId);
    
    if (filteredData.length === 0) {
        const cols = isFullTable ? 10 : 6;
        tbody.innerHTML = `<tr class="loading-row"><td colspan="${cols}">No matching transactions</td></tr>`;
        return;
    }
    
    if (tbodyId === 'transactions-body') {
        tbody.innerHTML = filteredData.slice(0, 10).map(tx => {
            const normalizedScore = normalizeFraudScore(tx.fraud_score);
            return `
            <tr>
                <td><strong>${escapeHtml(tx.user_id)}</strong></td>
                <td>$${tx.amount.toFixed(2)}</td>
                <td>
                    <span class="status-badge ${tx.status === 'ALLOW' ? 'approved' : 'blocked'}">
                        <i class="fas ${tx.status === 'ALLOW' ? 'fa-check' : 'fa-times'}"></i>
                        ${tx.status}
                    </span>
                </td>
                <td>
                    <div class="risk-score">
                        <div class="risk-fill ${getRiskClass(normalizedScore)}" 
                             style="width: ${Math.min(normalizedScore * 100, 100)}%"></div>
                        <span>${(normalizedScore * 100).toFixed(0)}%</span>
                    </div>
                </td>
                <td>
                    <div class="reasons-tags">
                        ${renderReasons(tx.reasons)}
                    </div>
                </td>
                <td>${formatTime(tx.timestamp)}</td>
            </tr>
        `}).join('');
    } else {
        tbody.innerHTML = filteredData.map(tx => {
            const normalizedScore = normalizeFraudScore(tx.fraud_score);
            return `
            <tr>
                <td>${tx.id}</td>
                <td><strong>${escapeHtml(tx.user_id)}</strong></td>
                <td>$${tx.amount.toFixed(2)}</td>
                <td>${tx.lat.toFixed(4)}, ${tx.lon.toFixed(4)}</td>
                <td>
                    <span class="status-badge ${tx.status === 'ALLOW' ? 'approved' : 'blocked'}">
                        <i class="fas ${tx.status === 'ALLOW' ? 'fa-check' : 'fa-times'}"></i>
                        ${tx.status}
                    </span>
                </td>
                <td>
                    <div class="risk-score">
                        <div class="risk-fill ${getRiskClass(normalizedScore)}" 
                             style="width: ${Math.min(normalizedScore * 100, 100)}%"></div>
                        <span>${(normalizedScore * 100).toFixed(0)}%</span>
                    </div>
                </td>
                <td>${tx.velocity}</td>
                <td>${tx.distance ? tx.distance.toFixed(1) : 0} km</td>
                <td>
                    <div class="reasons-tags">
                        ${renderReasons(tx.reasons)}
                    </div>
                </td>
                <td>${formatTime(tx.timestamp)}</td>
            </tr>
        `}).join('');
    }
}

// Chart Functions
function initializeCharts() {
    // Volume Chart
    const volumeCtx = document.getElementById('volume-chart');
    if (volumeCtx) {
        charts.volume = new Chart(volumeCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Transactions',
                    data: [],
                    borderColor: '#00ff99',
                    backgroundColor: 'rgba(0, 255, 153, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: getChartOptions('line')
        });
    }
    
    // Fraud Type Chart
    const fraudTypeCtx = document.getElementById('fraud-type-chart');
    if (fraudTypeCtx) {
        charts.fraudType = new Chart(fraudTypeCtx, {
            type: 'doughnut',
            data: {
                labels: ['Approved', 'Blocked'],
                datasets: [{
                    data: [0, 0],
                    backgroundColor: ['#00ff99', '#ff4757'],
                    borderWidth: 0
                }]
            },
            options: getChartOptions('doughnut')
        });
    }
    
    // Trend Chart
    const trendCtx = document.getElementById('trend-chart');
    if (trendCtx) {
        charts.trend = new Chart(trendCtx, {
            type: 'line',
            data: {
                labels: [],
                datasets: [{
                    label: 'Fraud Rate',
                    data: [],
                    borderColor: '#ff4757',
                    backgroundColor: 'rgba(255, 71, 87, 0.1)',
                    fill: true,
                    tension: 0.4
                }]
            },
            options: getChartOptions('line')
        });
    }
    
    // Risk Distribution Chart
    const riskCtx = document.getElementById('risk-distribution-chart');
    if (riskCtx) {
        charts.risk = new Chart(riskCtx, {
            type: 'bar',
            data: {
                labels: ['Low Risk', 'Medium Risk', 'High Risk'],
                datasets: [{
                    label: 'Transactions',
                    data: [0, 0, 0],
                    backgroundColor: ['#00ff99', '#ffa502', '#ff4757']
                }]
            },
            options: getChartOptions('bar')
        });
    }
}

function getChartOptions(type) {
    const baseOptions = {
        responsive: true,
        maintainAspectRatio: false,
        plugins: {
            legend: {
                labels: {
                    color: '#a0a0a0'
                }
            }
        }
    };
    
    if (type === 'line' || type === 'bar') {
        baseOptions.scales = {
            x: {
                grid: { color: 'rgba(255, 255, 255, 0.1)' },
                ticks: { color: '#a0a0a0' }
            },
            y: {
                grid: { color: 'rgba(255, 255, 255, 0.1)' },
                ticks: { color: '#a0a0a0' }
            }
        };
    }
    
    return baseOptions;
}

function updateCharts() {
    if (!transactions.length) return;
    
    // Update volume chart
    const volumeData = transactions.slice(-20);
    if (charts.volume) {
        charts.volume.data.labels = volumeData.map((_, i) => i + 1);
        charts.volume.data.datasets[0].data = volumeData.map(t => t.amount);
        charts.volume.update();
    }
    
    // Update fraud type chart
    const approved = transactions.filter(t => t.status === 'ALLOW').length;
    const blocked = transactions.filter(t => t.status === 'BLOCK').length;
    if (charts.fraudType) {
        charts.fraudType.data.datasets[0].data = [approved, blocked];
        charts.fraudType.update();
    }
}

function updateAnalyticsCharts(data) {
    if (data.trend) {
        if (charts.trend) {
            charts.trend.data.labels = data.trend.labels;
            charts.trend.data.datasets[0].data = data.trend.values;
            charts.trend.update();
        }
    }
    
    if (data.riskDistribution) {
        if (charts.risk) {
            charts.risk.data.datasets[0].data = [
                data.riskDistribution.low || 0,
                data.riskDistribution.medium || 0,
                data.riskDistribution.high || 0
            ];
            charts.risk.update();
        }
    }
    
    // Update top risk users
    const topUsersContainer = document.getElementById('top-risk-users');
    if (data.topUsers && topUsersContainer) {
        topUsersContainer.innerHTML = data.topUsers.map(user => `
            <div class="user-risk-item">
                <div class="user-info">
                    <div class="user-avatar">${user.name.charAt(0).toUpperCase()}</div>
                    <div>
                        <div class="user-name">${escapeHtml(user.name)}</div>
                        <div class="user-count">${user.count} transactions</div>
                    </div>
                </div>
                <div class="user-risk-score">${user.risk}%</div>
            </div>
        `).join('');
    }
}

// Export Functions
function updateExportPreview() {
    const status = document.getElementById('export-status').value;
    const startDate = document.getElementById('export-start-date').value;
    const endDate = document.getElementById('export-end-date').value;
    
    let preview = [];
    
    if (status === 'all') {
        preview.push('All transactions');
    } else if (status === 'ALLOW') {
        preview.push('Approved transactions only');
    } else {
        preview.push('Blocked transactions only');
    }
    
    if (startDate && endDate) {
        preview.push(`From ${startDate} to ${endDate}`);
    } else if (startDate) {
        preview.push(`From ${startDate}`);
    } else if (endDate) {
        preview.push(`Until ${endDate}`);
    }
    
    document.getElementById('export-preview-text').textContent = 
        preview.length ? preview.join(' • ') : 'No filters applied';
}

async function generateCSV() {
    showLoading(true);
    
    try {
        const status = document.getElementById('export-status').value;
        const startDate = document.getElementById('export-start-date').value;
        const endDate = document.getElementById('export-end-date').value;
        
        const params = new URLSearchParams();
        if (status !== 'all') params.append('status', status);
        if (startDate) params.append('start_date', startDate);
        if (endDate) params.append('end_date', endDate);
        
        const response = await fetch(`${API_BASE_URL}/export?${params}`);
        
        if (!response.ok) {
            throw new Error('Export failed');
        }
        
        const blob = await response.blob();
        const url = window.URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `transactions_${new Date().toISOString().split('T')[0]}.csv`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        window.URL.revokeObjectURL(url);
        
        showToast('success', 'CSV exported successfully');
        
    } catch (error) {
        console.error('Export error:', error);
        showToast('error', 'Failed to export CSV');
    } finally {
        showLoading(false);
    }
}

// Settings Functions
function saveSettings() {
    const settings = {
        velocityThreshold: document.getElementById('velocity-threshold').value,
        distanceThreshold: document.getElementById('distance-threshold').value,
        riskThreshold: document.getElementById('risk-threshold').value,
        modelSensitivity: document.getElementById('model-sensitivity').value
    };
    
    // Save to localStorage
    localStorage.setItem('fraudDetectionSettings', JSON.stringify(settings));
    
    showToast('success', 'Settings saved successfully');
}

// Utility Functions
function showLoading(show) {
    const overlay = document.getElementById('loading-overlay');
    if (overlay) {
        if (show) {
            overlay.classList.remove('hidden');
        } else {
            overlay.classList.add('hidden');
        }
    }
}

function showToast(type, message) {
    const container = document.getElementById('toast-container');
    
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    
    const icons = {
        success: 'fa-check-circle',
        error: 'fa-times-circle',
        warning: 'fa-exclamation-triangle',
        info: 'fa-info-circle'
    };
    
    toast.innerHTML = `
        <i class="fas ${icons[type]}"></i>
        <span class="toast-message">${escapeHtml(message)}</span>
    `;
    
    container.appendChild(toast);
    
    // Remove after 3 seconds
    setTimeout(() => {
        toast.style.animation = 'slideIn 0.3s ease reverse';
        setTimeout(() => toast.remove(), 300);
    }, 3000);
}

function formatTime(timestamp) {
    const date = new Date(timestamp * 1000);
    const now = new Date();
    const diff = now - date;
    
    if (diff < 60000) {
        return 'Just now';
    } else if (diff < 3600000) {
        const mins = Math.floor(diff / 60000);
        return `${mins}m ago`;
    } else if (diff < 86400000) {
        const hours = Math.floor(diff / 3600000);
        return `${hours}h ago`;
    } else {
        return date.toLocaleDateString();
    }
}

function escapeHtml(text) {
    if (!text) return '';
    const div = document.createElement('div');
    div.textContent = text;
    return div.innerHTML;
}

// API Health Check
async function checkApiHealth() {
    try {
        const response = await fetch(`${API_BASE_URL}/health`);
        if (response.ok) {
            document.getElementById('connection-status').textContent = 'Connected';
            document.querySelector('.status-dot').style.background = '#00ff99';
        } else {
            throw new Error('API not healthy');
        }
    } catch (error) {
        document.getElementById('connection-status').textContent = 'Disconnected';
        document.querySelector('.status-dot').style.background = '#ff4757';
    }
}

// Load saved settings on init
function loadSavedSettings() {
    const saved = localStorage.getItem('fraudDetectionSettings');
    if (saved) {
        const settings = JSON.parse(saved);
        
        if (document.getElementById('velocity-threshold')) {
            document.getElementById('velocity-threshold').value = settings.velocityThreshold || 5;
            document.getElementById('velocity-value').textContent = settings.velocityThreshold || 5;
        }
        
        if (document.getElementById('distance-threshold')) {
            document.getElementById('distance-threshold').value = settings.distanceThreshold || 500;
            document.getElementById('distance-value').textContent = settings.distanceThreshold || 500;
        }
        
        if (document.getElementById('risk-threshold')) {
            document.getElementById('risk-threshold').value = settings.riskThreshold || 50;
            document.getElementById('risk-value').textContent = settings.riskThreshold || 50;
        }
        
        if (document.getElementById('model-sensitivity')) {
            document.getElementById('model-sensitivity').value = settings.modelSensitivity || 'medium';
        }
    }
}

// Initialize saved settings
loadSavedSettings();

// Check API health periodically
setInterval(checkApiHealth, 30000);
checkApiHealth();

// Start auto-refresh
startAutoRefresh();

// Auto-refresh Functions
function startAutoRefresh() {
    if (autoRefreshTimer) {
        clearInterval(autoRefreshTimer);
    }
    
    autoRefreshTimer = setInterval(() => {
        if (autoRefreshEnabled && !document.hidden) {
            loadDashboardData();
            
            // Update analytics if on analytics tab
            const analyticsTab = document.getElementById('analytics-tab');
            if (analyticsTab && analyticsTab.classList.contains('active')) {
                loadAnalytics();
            }
        }
    }, AUTO_REFRESH_INTERVAL);
    
    console.log(`Auto-refresh started (every ${AUTO_REFRESH_INTERVAL/1000}s)`);
}

function stopAutoRefresh() {
    if (autoRefreshTimer) {
        clearInterval(autoRefreshTimer);
        autoRefreshTimer = null;
    }
    autoRefreshEnabled = false;
    console.log('Auto-refresh stopped');
}

function toggleAutoRefresh() {
    const toggle = document.getElementById('auto-refresh-toggle');
    if (toggle) {
        autoRefreshEnabled = toggle.checked;
        if (autoRefreshEnabled) {
            startAutoRefresh();
            showToast('info', 'Auto-refresh enabled');
        } else {
            stopAutoRefresh();
            showToast('info', 'Auto-refresh disabled');
        }
    }
}

function updateLastRefreshTime() {
    const lastRefreshEl = document.getElementById('last-refresh-time');
    if (lastRefreshEl) {
        const now = new Date();
        lastRefreshEl.textContent = now.toLocaleTimeString();
    }
}

// Override loadDashboardData to include auto-refresh
const originalLoadDashboardData = loadDashboardData;
loadDashboardData = async function() {
    showLoading(true);
    
    try {
        const response = await fetch(`${API_BASE_URL}/transactions`);
        const data = await response.json();
        
        transactions = data.transactions || [];
        updateDashboardStats();
        renderTransactionsTable();
        updateCharts();
        updateLastRefreshTime();
        
    } catch (error) {
        console.error('Error loading dashboard data:', error);
        showToast('error', 'Failed to load dashboard data');
    } finally {
        showLoading(false);
    }
};

