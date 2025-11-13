#!/bin/bash

# Virtual Lab Deployment Script
# Automated deployment for complete system

set -e  # Exit on error

echo "=========================================="
echo "🚀 Virtual Lab System Deployment"
echo "=========================================="

# Check if running as root
if [ "$EUID" -ne 0 ]; then 
    echo "⚠️  Please run as root or with sudo"
    exit 1
fi

# Check Docker is installed
if ! command -v docker &> /dev/null; then
    echo "❌ Docker not found. Please install Docker first."
    exit 1
fi

if ! command -v docker compose &> /dev/null; then
    echo "❌ Docker Compose not found. Please install Docker Compose first."
    exit 1
fi

echo ""
echo "✅ Prerequisites check passed"
echo ""

# Create directory structure
echo "📁 Creating directory structure..."
mkdir -p prometheus/rules
mkdir -p blackbox
mkdir -p grafana/provisioning/datasources
mkdir -p grafana/provisioning/dashboards
mkdir -p log-normalizer
mkdir -p ai-service
mkdir -p dashboard-ai/templates
mkdir -p dashboard-ai/static
mkdir -p traffic-generator
mkdir -p logs/nginx
mkdir -p training_data
mkdir -p model_artifacts
mkdir -p data
mkdir -p uploads

echo "✅ Directory structure created"

# Initialize log file
echo "📝 Initializing log file..."
touch logs/nginx/access.log

# Initialize training data
if [ ! -f training_data/master_training.csv ]; then
    echo "📊 Initializing master training data..."
    echo "label,log_message" > training_data/master_training.csv
fi

# Initialize feedback data
if [ ! -f model_artifacts/feedback_data.csv ]; then
    echo "📊 Initializing feedback data..."
    echo "timestamp,log_message,predicted_label,actual_label,user_feedback" > model_artifacts/feedback_data.csv
fi

echo "✅ Data files initialized"

# Set permissions
echo "🔐 Setting permissions..."
chmod -R 755 .
chmod +x traffic-generator/generator.sh 2>/dev/null || true

echo "✅ Permissions set"

# Build and start services
echo ""
echo "🐳 Building and starting Docker services..."
echo "This may take several minutes..."
echo ""

docker compose down 2>/dev/null || true
docker compose build --no-cache
docker compose up -d

echo ""
echo "⏳ Waiting for services to start..."
sleep 10

# Check service status
echo ""
echo "📊 Checking service status..."
docker compose ps

echo ""
echo "=========================================="
echo "✅ Deployment Complete!"
echo "=========================================="
echo ""
echo "🌐 Access the services at:"
echo ""
echo "  📊 Prometheus:      http://localhost:9090"
echo "  📈 Grafana:         http://localhost:3000"
echo "     Username: admin"
echo "     Password: admin"
echo ""
echo "  🔍 Node Exporter:   http://localhost:9100"
echo "  🔍 Blackbox:        http://localhost:9115"
echo ""
echo "  🤖 AI Service:      http://localhost:5000"
echo "     Health:          http://localhost:5000/health"
echo "     API Docs:        http://localhost:5000/"
echo ""
echo "  📊 AI Dashboard:    http://localhost:5001"
echo ""
echo "=========================================="
echo "📚 Useful Commands:"
echo "=========================================="
echo ""
echo "  View logs:          docker compose logs -f [service-name]"
echo "  Stop services:      docker compose down"
echo "  Restart services:   docker compose restart"
echo "  View status:        docker compose ps"
echo ""
echo "=========================================="
echo "📖 Import Grafana Dashboard:"
echo "=========================================="
echo ""
echo "1. Go to http://localhost:3000"
echo "2. Login with admin/admin"
echo "3. Navigate to: Create → Import"
echo "4. Enter Dashboard ID: 1860"
echo "5. Select Prometheus datasource"
echo "6. Click Import"
echo ""
echo "=========================================="
echo "🎯 Next Steps:"
echo "=========================================="
echo ""
echo "1. Wait 30-60 seconds for all services to fully start"
echo "2. Check AI Dashboard: http://localhost:5001"
echo "3. Monitor logs: docker compose logs -f log-normalizer"
echo "4. View Prometheus targets: http://localhost:9090/targets"
echo ""
echo "The system will automatically:"
echo "  ✓ Generate HTTP traffic every 0.5s"
echo "  ✓ Parse logs in real-time"
echo "  ✓ Detect anomalies using ML"
echo "  ✓ Display results on dashboard"
echo "  ✓ Allow feedback for continuous improvement"
echo ""
echo "=========================================="
echo "Happy monitoring! 🎉"
echo "=========================================="
