#!/usr/bin/env python3
import os, sys, logging
from datetime import datetime
from flask import Flask, request, jsonify
from flask_cors import CORS
from log_anomaly_pipeline import LogAnomalyPipeline

logging.basicConfig(level=os.getenv('LOG_LEVEL', 'INFO'), format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', handlers=[logging.StreamHandler(sys.stdout)])
logger = logging.getLogger(__name__)

app = Flask(__name__)
CORS(app)
app.config.update(SECRET_KEY=os.getenv('SECRET_KEY', 'secret'), MODEL_PATH='model_artifacts/', DATA_PATH='data/', MAX_CONTENT_LENGTH=50*1024*1024)

try:
    pipeline = LogAnomalyPipeline(model_path=app.config['MODEL_PATH'])
    logger.info("Pipeline initialized")
except Exception as e:
    logger.error(f"Error: {e}")
    pipeline = None

metrics = {'total_predictions': 0, 'anomaly_count': 0, 'normal_count': 0, 'api_calls': 0, 'start_time': datetime.now().isoformat()}

@app.route('/health', methods=['GET'])
def health():
    return jsonify({'status': 'healthy', 'service': 'ai-service', 'model_loaded': pipeline.model is not None if pipeline else False}), 200

@app.route('/predict', methods=['POST'])
def predict():
    try:
        if not pipeline:
            return jsonify({'error': 'Pipeline not initialized'}), 500
        data = request.get_json()
        if not data or 'log_message' not in data:
            return jsonify({'error': 'log_message required'}), 400
        result = pipeline.predict_with_confidence(data['log_message'])
        metrics['total_predictions'] += 1
        if result['prediction'] == 'anomaly':
            metrics['anomaly_count'] += 1
        else:
            metrics['normal_count'] += 1
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/train', methods=['POST'])
def train():
    try:
        if not pipeline:
            return jsonify({'error': 'Pipeline not initialized'}), 500
        data = request.get_json() or {}
        model_type = data.get('model_type', 'RandomForest')
        logger.info(f"Training {model_type}...")
        result = pipeline.train_model(model_type=model_type)
        logger.info(f"Training complete: {result}")
        return jsonify(result), 200
    except Exception as e:
        logger.error(f"Error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/feedback', methods=['POST'])
def feedback():
    try:
        if not pipeline:
            return jsonify({'error': 'Pipeline not initialized'}), 500
        data = request.get_json()
        if not all(field in data for field in ['log_message', 'predicted_label', 'actual_label']):
            return jsonify({'error': 'Missing fields'}), 400
        result = pipeline.add_feedback(data['log_message'], data['predicted_label'], data['actual_label'], data.get('user_feedback', ''))
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/retrain', methods=['POST'])
def retrain():
    try:
        if not pipeline:
            return jsonify({'error': 'Pipeline not initialized'}), 500
        result = pipeline.retrain_with_feedback()
        return jsonify(result), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/model_info', methods=['GET'])
def model_info():
    try:
        if not pipeline:
            return jsonify({'status': 'not_initialized'}), 500
        info = pipeline.get_model_info()
        info['metrics'] = metrics
        return jsonify(info), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/', methods=['GET'])
def index():
    return jsonify({'service': 'Log Anomaly API', 'endpoints': {'/health': 'Health', '/predict': 'Predict', '/feedback': 'Feedback', '/retrain': 'Retrain', '/model_info': 'Info', '/train': 'Train'}}), 200

if __name__ == '__main__':
    logger.info("Starting AI Service on 0.0.0.0:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
