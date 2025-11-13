FROM python:3.10-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY log_anomaly_pipeline.py .
COPY flask_api.py .
COPY generate_large_dataset.py .
COPY validate_csv.py .
COPY train_model.py .
COPY api_client.py .

# Create necessary directories
RUN mkdir -p /app/training_data /app/model_artifacts /app/data /app/logs /app/uploads

EXPOSE 5000

CMD ["python", "flask_api.py"]
