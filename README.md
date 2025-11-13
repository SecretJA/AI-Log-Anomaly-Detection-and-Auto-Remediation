# 🚀 Virtual Lab - Complete Monitoring & AI Anomaly Detection System

A production-ready DevOps monitoring stack integrating Prometheus, Grafana, and ML-based log anomaly detection.

## 📋 Table of Contents

- [Architecture](#architecture)
- [Features](#features)
- [Prerequisites](#prerequisites)
- [Quick Start](#quick-start)
- [Services](#services)
- [API Documentation](#api-documentation)
- [Troubleshooting](#troubleshooting)

## 🏗️ Architecture

┌─────────────────────────────────────────────────────────────┐
│ Virtual Lab System │
├─────────────────────────────────────────────────────────────┤
│ │
│ Traffic Generator → Logs → Log Normalizer → AI Service │
│ ↓ ↓ │
│ Access Logs Predictions │
│ ↓ │
│ Node Exporter ──┐ AI Dashboard │
│ Blackbox ───────┤→ Prometheus → Grafana │
│ │
└─────────────────────────────────────────────────────────────┘

## ✨ Features

### Monitoring Stack
- **Prometheus**: Time-series metrics collection
- **Grafana**: Rich visualization dashboards
- **Node Exporter**: Hardware metrics (CPU, RAM, Disk)
- **Blackbox Exporter**: HTTP/TCP endpoint monitoring
- **Alert Rules**: CPU, Memory, Disk, HTTP probe alerts

### AI/ML Pipeline
- **Log Anomaly Detection**: ML-based pattern recognition
- **Multiple Algorithms**: RandomForest, IsolationForest, LogisticRegression
- **Feedback Loop**: Continuous model improvement
- **Real-time Predictions**: Sub-second response time
- **Confidence Scoring**: Prediction reliability metrics

### Dashboard
- **Real-time Visualization**: Live anomaly detection
- **Interactive Charts**: Chart.js powered graphs
- **Feedback Interface**: One-click feedback submission
- **Model Management**: Train, retrain, and monitor models

## 🔧 Prerequisites

### System Requirements
- **OS**: Debian 11+ / Ubuntu 20.04+
- **RAM**: 4GB minimum, 8GB recommended
- **Disk**: 10GB free space
- **CPU**: 2+ cores

### Software Requirements
- Docker 20.10+
- Docker Compose 2.0+

## 🚀 Quick Start

### 1. Install Docker (Debian)

curl -fsSL https://get.docker.com -o get-docker.sh
sudo sh get-docker.sh
sudo apt install docker-compose-plugin -y

### 2. Deploy System

cd /opt/virtual-lab
sudo ./deploy.sh

### 3. Access Services

- **Prometheus**: http://localhost:9090
- **Grafana**: http://localhost:3000 (admin/admin)
- **AI Dashboard**: http://localhost:5001
- **AI Service**: http://localhost:5000

## 📦 Services

### AI Service (Port 5000)
Flask-based ML service:
- `/predict` - Anomaly detection
- `/feedback` - Model improvement
- `/retrain` - Model retraining
- `/model_info` - Model statistics

### AI Dashboard (Port 5001)
Real-time web dashboard:
- Live anomaly feed
- Historical charts
- Feedback interface

## 📚 API Documentation

### POST /predict

curl -X POST http://localhost:5000/predict
-H "Content-Type: application/json"
-d '{"log_message": "ERROR DataNode: Transfer failed"}'

### POST /feedback

curl -X POST http://localhost:5000/feedback
-H "Content-Type: application/json"
-d '{
"log_message": "...",
"predicted_label": "anomaly",
"actual_label": "normal"
}'


## 🔧 Troubleshooting

### View Logs

docker compose logs -f [service-name]

### Restart Service

docker compose restart [service-name]


### Stop All Services

docker compose down

## 📄 License

MIT License

---

**Built with ❤️ for DevOps Engineers and ML Practitioners**
