// Dashboard JavaScript for real-time updates

let anomalyChart;
let anomalyData = [];
let timeLabels = [];
const MAX_DATA_POINTS = 20;

// Initialize chart
function initChart() {
    const ctx = document.getElementById('anomalyChart').getContext('2d');
    anomalyChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: timeLabels,
            datasets: [{
                label: 'Anomaly Rate (%)',
                data: anomalyData,
                borderColor: 'rgb(245, 87, 108)',
                backgroundColor: 'rgba(245, 87, 108, 0.1)',
                tension: 0.4,
                fill: true,
                pointRadius: 5,
                pointHoverRadius: 7
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    ticks: {
                        callback: function(value) {
                            return value + '%';
                        }
                    }
                }
            },
            plugins: {
                legend: {
                    display: true,
                    position: 'top'
                },
                tooltip: {
                    callbacks: {
                        label: function(context) {
                            return 'Anomaly Rate: ' + context.parsed.y.toFixed(2) + '%';
                        }
                    }
                }
            }
        }
    });
}

// Update statistics
function updateStats(stats) {
    document.getElementById('totalPredictions').textContent = stats.total_predictions;
    document.getElementById('anomalyCount').textContent = stats.anomaly_count;
    document.getElementById('normalCount').textContent = stats.normal_count;
    document.getElementById('anomalyRate').textContent = stats.anomaly_rate + '%';
    
    // Update chart
    const currentTime = new Date().toLocaleTimeString();
    timeLabels.push(currentTime);
    anomalyData.push(stats.anomaly_rate);
    
    // Limit data points
    if (timeLabels.length > MAX_DATA_POINTS) {
        timeLabels.shift();
        anomalyData.shift();
    }
    
    anomalyChart.update();
}

// Update anomaly table
function updateAnomalyTable(anomalies) {
    const tbody = document.getElementById('anomalyTableBody');
    
    if (anomalies.length === 0) {
        tbody.innerHTML = '<tr><td colspan="7" class="empty-state">No anomalies detected yet. System is monitoring...</td></tr>';
        return;
    }
    
    tbody.innerHTML = '';
    
    // Show last 15 anomalies
    anomalies.slice(-15).reverse().forEach(anomaly => {
        const row = document.createElement('tr');
        
        const confidence = anomaly.confidence * 100;
        let confidenceClass = 'confidence-low';
        if (confidence > 80) confidenceClass = 'confidence-high';
        else if (confidence > 50) confidenceClass = 'confidence-medium';
        
        const statusClass = 'status-' + Math.floor(anomaly.status / 100) + '00';
        
        row.innerHTML = `
            <td>${new Date(anomaly.timestamp).toLocaleString()}</td>
            <td><code>${anomaly.client_ip || 'N/A'}</code></td>
            <td style="max-width: 300px; overflow: hidden; text-overflow: ellipsis;">
                <code>${anomaly.path || 'N/A'}</code>
            </td>
            <td><span class="status-badge ${statusClass}">${anomaly.status || 'N/A'}</span></td>
            <td><span class="confidence-badge ${confidenceClass}">${confidence.toFixed(0)}%</span></td>
            <td>${anomaly.remediation}</td>
            <td>
                <button class="btn-feedback" onclick="provideFeedback('${encodeURIComponent(anomaly.log_message)}')">
                    ✓ Feedback
                </button>
            </td>
        `;
        
        tbody.appendChild(row);
    });
}

// Fetch and update data
async function refreshData() {
    try {
        // Fetch statistics
        const statsResponse = await fetch('/api/stats');
        const stats = await statsResponse.json();
        updateStats(stats);
        
        // Fetch anomalies
        const anomaliesResponse = await fetch('/api/anomalies');
        const data = await anomaliesResponse.json();
        updateAnomalyTable(data.anomalies);
        
        // Fetch model info
        const modelResponse = await fetch('/api/model_info');
        const modelInfo = await modelResponse.json();
        
        let modelText = `Model: ${modelInfo.model_type || 'N/A'} v${modelInfo.version || 0}`;
        if (modelInfo.training_samples) {
            modelText += ` | Training: ${modelInfo.training_samples} samples`;
        }
        if (modelInfo.feedback_samples) {
            modelText += ` | Feedback: ${modelInfo.feedback_samples}`;
        }
        
        document.getElementById('modelInfo').innerHTML = `<span>${modelText}</span>`;
        
    } catch (error) {
        console.error('Error fetching data:', error);
    }
}

// Retrain model
async function retrainModel() {
    if (!confirm('Are you sure you want to retrain the model? This may take a few seconds.')) {
        return;
    }
    
    try {
        const response = await fetch('/api/retrain', { method: 'POST' });
        const result = await response.json();
        
        if (result.status === 'success') {
            alert(`Model retrained successfully!\n\nVersion: ${result.version}\nSamples: ${result.samples}\nFeedback: ${result.feedback_samples || 0}`);
            refreshData();
        } else {
            alert(`Retrain failed: ${result.message}`);
        }
    } catch (error) {
        alert('Error retraining model: ' + error.message);
    }
}

// Provide feedback
async function provideFeedback(encodedLogMessage) {
    const logMessage = decodeURIComponent(encodedLogMessage);
    
    const actualLabel = prompt('Was this actually an anomaly?\n\nEnter:\n  - "anomaly" if yes\n  - "normal" if no');
    
    if (!actualLabel || !['anomaly', 'normal'].includes(actualLabel.toLowerCase())) {
        alert('Invalid input. Please enter "anomaly" or "normal".');
        return;
    }
    
    const feedback = {
        log_message: logMessage,
        predicted_label: 'anomaly',
        actual_label: actualLabel.toLowerCase(),
        user_feedback: ''
    };
    
    try {
        const response = await fetch('/api/feedback', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(feedback)
        });
        
        const result = await response.json();
        
        if (result.status === 'success') {
            alert('✅ Feedback submitted successfully!\nThank you for improving the model.');
        } else {
            alert('❌ Failed to submit feedback: ' + result.message);
        }
    } catch (error) {
        alert('❌ Error submitting feedback: ' + error.message);
    }
}

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    console.log('🚀 Dashboard initializing...');
    initChart();
    refreshData();
    
    // Auto-refresh every 5 seconds
    setInterval(refreshData, 5000);
    console.log('✅ Dashboard ready!');
});
