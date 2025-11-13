#!/usr/bin/env python3
"""
API Client for testing Log Anomaly Detection API
Usage: python api_client.py
"""

import requests
import json

class LogAnomalyClient:
    def __init__(self, base_url="http://localhost:5000"):
        self.base_url = base_url
    
    def predict(self, log_message):
        """Predict log anomaly"""
        url = f"{self.base_url}/predict"
        data = {"log_message": log_message}
        response = requests.post(url, json=data)
        return response.json()
    
    def submit_feedback(self, log_message, predicted_label, actual_label, user_feedback=""):
        """Submit feedback"""
        url = f"{self.base_url}/feedback"
        data = {
            "log_message": log_message,
            "predicted_label": predicted_label,
            "actual_label": actual_label,
            "user_feedback": user_feedback
        }
        response = requests.post(url, json=data)
        return response.json()
    
    def get_model_info(self):
        """Get model information"""
        url = f"{self.base_url}/model_info"
        response = requests.get(url)
        return response.json()
    
    def retrain_model(self):
        """Trigger model retraining"""
        url = f"{self.base_url}/retrain"
        response = requests.post(url)
        return response.json()
    
    def train_model(self, model_type="RandomForest"):
        """Train model manually"""
        url = f"{self.base_url}/train"
        data = {"model_type": model_type}
        response = requests.post(url, json=data)
        return response.json()

def main():
    print("=" * 60)
    print("Log Anomaly Detection API Client")
    print("=" * 60)
    
    client = LogAnomalyClient()
    
    # Test logs
    test_logs = [
        "Received block 1234567 of size 45000 from /192.168.1.100",
        "ERROR DataNode: Transfer of block 7654321 failed",
        "PacketResponder: Received block 9876543 of size 23000",
        "FATAL NameNode: Error reading transaction log",
    ]
    
    print("\nTesting predictions...")
    for log in test_logs:
        print(f"\nLog: {log}")
        result = client.predict(log)
        print(f"Prediction: {result['prediction']}")
        print(f"Confidence: {result['confidence']:.2%}")
        print(f"Remediation: {result['remediation']}")
    
    # Get model info
    print("\n" + "=" * 60)
    print("Model Information")
    print("=" * 60)
    info = client.get_model_info()
    print(json.dumps(info, indent=2))

if __name__ == "__main__":
    main()
