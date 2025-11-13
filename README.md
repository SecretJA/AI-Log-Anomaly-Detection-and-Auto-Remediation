# Virtual Lab - Complete Monitoring & AI Anomaly Detection System

A production-ready DevOps monitoring stack integrating Prometheus, Grafana, and ML-based log anomaly detection for large-scale distributed systems.

## Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Services](#services)
- [API Documentation](#api-documentation)
- [Configuration](#configuration)
- [Troubleshooting](#troubleshooting)
- [Project Structure](#project-structure)

## Architecture

```
Virtual Lab System Architecture

Traffic Generator
      |
      v
   Logs
      |
      v
Log Normalizer
      |
      +---> AI Service (Random Forest Model)
      |           |
      |           v
      |      Predictions + Confidence Score
      |           |
      |           v
      |    Decision Engine (5-layer)
      |
      v
Access Logs
      |
      +---> Node Exporter ---|
      +---> Blackbox Exporter-|---> Prometheus --> Grafana
                              |
                    Custom Metrics --|

AI Dashboard (Real-time Visualization)
      |
      v
Interactive Charts & Feedback Interface
```

## Features

### Monitoring Stack

- **Prometheus**: Time-series metrics collection and storage
- **Grafana**: Rich visualization dashboards with alerting
- **Node Exporter**: Hardware metrics (CPU, Memory, Disk, Network)
- **Blackbox Exporter**: HTTP/TCP endpoint monitoring and health checks
- **Alert Rules**: Pre-configured alerts for CPU, Memory, Disk, HTTP probes

### AI/ML Pipeline

- **Log Anomaly Detection**: ML-based pattern recognition using Random Forest
- **Multiple Algorithms**: Random Forest, Isolation Forest, Logistic Regression
- **Feedback Loop**: Continuous model improvement from user feedback
- **Real-time Predictions**: Sub-second anomaly detection response time
- **Confidence Scoring**: Prediction reliability metrics for each result
- **5-Layer Decision Engine**: Knowledge Base, Risk Assessment, Decision Path, LLM Fallback, Execution

### Dashboard Features

- **Real-time Visualization**: Live anomaly detection and system metrics
- **Interactive Charts**: Chart.js powered graphs with historical data
- **Feedback Interface**: One-click feedback submission for model improvement
- **Model Management**: Train, retrain, and monitor model performance
- **System Health Overview**: CPU, Memory, Disk usage and service status

## Prerequisites

### System Requirements

- OS: Debian 11+ or Ubuntu 20.04 or later
- RAM: 4GB minimum, 8GB recommended for optimal performance
- Disk Space: 10GB free space for data and logs
- CPU: 2+ cores

### Software Requirements

- Docker 20.10 or later
- Docker Compose 2.0 or later
- Git

## Quick Start

### 1. Clone Repository

```bash
git clone https://github.com/SecretJA/AI-Log-Anomaly-Detection-and-Auto-Remediation.git
cd virtual-lab
```

### 2. Install Docker (Debian/Ubuntu)

```bash
curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo apt install docker-compose-plugin -y
sudo usermod -aG docker $USER
```

### 3. Deploy System

```bash
cd /opt/virtual-lab
sudo chmod +x deploy.sh
sudo ./deploy.sh
```

### 4. Access Services

After deployment, access these services:

- Prometheus: http://localhost:9090
- Grafana: http://localhost:3000 (default: admin/admin)
- AI Dashboard: http://localhost:5001
- AI Service API: http://localhost:5000

## Services

### AI Service (Port 5000)

Flask-based machine learning service for anomaly detection and model management.

Available endpoints:
- POST /predict - Get anomaly prediction for a log message
- POST /feedback - Submit feedback to improve model accuracy
- GET /model_info - Get current model statistics and performance
- POST /retrain - Trigger model retraining with new feedback
- GET /health - Check service health status

### AI Dashboard (Port 5001)

Real-time web interface for monitoring and interacting with the AI service.

Features:
- Live anomaly detection feed with confidence scores
- Historical charts showing detection trends
- Feedback submission interface
- Model performance metrics and statistics
- System status overview

### Prometheus (Port 9090)

Metrics collection and querying service.

Features:
- Scrapes metrics from exporters every 15 seconds
- 7-day data retention by default
- Alert rule evaluation
- Web UI for querying metrics

### Grafana (Port 3000)

Visualization and dashboard service.

Default credentials:
- Username: admin
- Password: admin

Includes pre-configured dashboards:
- System Overview (CPU, Memory, Disk, Network)
- HTTP Probe Status
- Anomaly Detection Metrics
- Model Performance

## API Documentation

### Predict Endpoint

```bash
curl -X POST http://localhost:5000/predict \
  -H "Content-Type: application/json" \
  -d '{
    "log_message": "ERROR DataNode: Transfer failed"
  }'
```

Response:
```json
{
  "prediction": "anomaly",
  "confidence": 0.87,
  "risk_score": 0.72,
  "timestamp": "2025-11-13T10:30:45.123456"
}
```

### Feedback Endpoint

```bash
curl -X POST http://localhost:5000/feedback \
  -H "Content-Type: application/json" \
  -d '{
    "log_message": "ERROR: Connection timeout",
    "predicted_label": "anomaly",
    "actual_label": "anomaly",
    "feedback_timestamp": "2025-11-13T10:30:45"
  }'
```

### Model Info Endpoint

```bash
curl -X GET http://localhost:5000/model_info
```

Response:
```json
{
  "model_type": "RandomForest",
  "accuracy": 0.89,
  "precision": 0.91,
  "recall": 0.87,
  "total_predictions": 10856,
  "total_anomalies_detected": 6779,
  "anomaly_rate": 0.62,
  "last_retrained": "2025-11-11T08:30:00"
}
```

## Configuration

### Environment Variables

Create a `.env` file in the project root:

```env
# Prometheus Configuration
PROMETHEUS_RETENTION=7d
PROMETHEUS_SCRAPE_INTERVAL=15s
PROMETHEUS_EVALUATION_INTERVAL=15s

# Grafana Configuration
GRAFANA_ADMIN_PASSWORD=admin
GRAFANA_PROVISIONING_PATH=/etc/grafana/provisioning

# AI Service Configuration
FLASK_ENV=production
MODEL_BATCH_SIZE=32
PREDICTION_TIMEOUT=30
FEEDBACK_THRESHOLD=0.5
RETRAIN_FREQUENCY=daily

# Logging
LOG_LEVEL=INFO
LOG_PATH=/var/log/virtual-lab
```

### Docker Compose Override

To customize services, edit `docker-compose.override.yml`:

```yaml
version: '3.8'
services:
  prometheus:
    environment:
      - PROMETHEUS_RETENTION=30d
      - PROMETHEUS_SCRAPE_INTERVAL=10s
```

## Troubleshooting

### View Service Logs

```bash
# View logs for specific service
docker compose logs -f [service-name]

# View all logs
docker compose logs -f

# View last 50 lines
docker compose logs --tail=50
```

### Common Issues

**Services not starting:**
```bash
docker compose down
docker compose up -d
```

**Permission denied errors:**
```bash
sudo usermod -aG docker $USER
newgrp docker
```

**Port conflicts:**
```bash
# Check port usage
lsof -i :9090
lsof -i :3000
lsof -i :5000
lsof -i :5001
```

**High memory usage:**
```bash
# Check container resource usage
docker stats

# Reduce retention in Prometheus
docker compose exec prometheus \
  prometheus --storage.tsdb.retention.time=3d
```

### Restart Individual Services

```bash
docker compose restart prometheus
docker compose restart grafana
docker compose restart ai-service
docker compose restart ai-dashboard
```

### Stop All Services

```bash
docker compose down
```

### Reset and Start Fresh

```bash
docker compose down -v
docker compose up -d
```

## Project Structure

```
virtual-lab/
├── src/
│   ├── ai_service/          # Flask ML service
│   │   ├── app.py
│   │   ├── model.py
│   │   ├── predictor.py
│   │   └── requirements.txt
│   ├── dashboard/           # Web UI
│   │   ├── index.html
│   │   ├── styles.css
│   │   └── app.js
│   └── log_processor/       # Log normalization
│       ├── normalizer.py
│       └── parser.py
├── config/
│   ├── prometheus.yml       # Prometheus config
│   ├── grafana/
│   │   ├── dashboards/
│   │   └── provisioning/
│   └── alerting/
│       └── alert_rules.yml
├── data/
│   ├── models/              # Trained ML models
│   ├── logs/                # Application logs
│   └── metrics/             # Metrics storage
├── docker-compose.yml
├── Dockerfile
├── deploy.sh
├── README.md
└── requirements.txt
```

## Performance Metrics

Based on testing with production workloads:

- Anomaly Detection: 86-92% accuracy
- Response Time: < 100ms per prediction
- Log Processing: 10,000+ logs per hour
- Memory Usage: 2-3GB typical operation
- CPU Usage: 20-30% under normal load

## License

MIT License - See LICENSE file for details

## Contributing

Contributions are welcome. Please follow these steps:

1. Fork the repository
2. Create a feature branch (git checkout -b feature/AmazingFeature)
3. Commit your changes (git commit -m 'Add some AmazingFeature')
4. Push to the branch (git push origin feature/AmazingFeature)
5. Open a Pull Request

## Support

For issues, questions, or suggestions:
- Open an issue on GitHub
- Check existing documentation in /docs
- Review troubleshooting section above

---

Built for DevOps engineers and ML practitioners working with distributed systems monitoring.
