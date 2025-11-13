"""
Enhanced Log Anomaly Detection Pipeline
Integrates with existing codebase and optimized for production
"""

import pandas as pd
import numpy as np
import re
import os
import json
import pickle
from datetime import datetime
import warnings
warnings.filterwarnings('ignore')

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier, IsolationForest
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, accuracy_score
from sklearn.preprocessing import StandardScaler
import joblib

MASTER_TRAIN_PATH = "training_data/master_training.csv"

def create_sample_hdfs_data():
    """Create sample HDFS log data"""
    np.random.seed(42)
    
    normal_patterns = [
        "Received block {bid} of size {size} from /{ip}",
        "PacketResponder: Received block {bid}",
        "Verification succeeded for {bid}",
        "Served block {bid} to /{ip}",
    ]
    
    anomaly_patterns = [
        "ERROR DataNode: Transfer of block {bid} failed",
        "FATAL NameNode: Error reading transaction log",
        "ERROR DataNode: Corrupted block {bid}",
    ]
    
    logs = []
    for _ in range(700):
        pattern = np.random.choice(normal_patterns)
        bid = np.random.randint(1000000, 9999999)
        size = np.random.randint(1000, 100000)
        ip = f"{np.random.randint(1,255)}.{np.random.randint(1,255)}.{np.random.randint(1,255)}.{np.random.randint(1,255)}"
        logs.append({'log_message': pattern.format(bid=bid, size=size, ip=ip), 'label': 'normal'})
    
    for _ in range(300):
        pattern = np.random.choice(anomaly_patterns)
        bid = np.random.randint(1000000, 9999999)
        logs.append({'log_message': pattern.format(bid=bid), 'label': 'anomaly'})
    
    return pd.DataFrame(logs)

class LogAnomalyPipeline:
    def __init__(self, model_path='model_artifacts/'):
        self.model_path = model_path
        self.vectorizer = None
        self.scaler = None
        self.model = None
        self.model_version = 0
        self.model_type = 'RandomForest'
        
        os.makedirs(model_path, exist_ok=True)
        os.makedirs('training_data', exist_ok=True)
        os.makedirs('logs', exist_ok=True)
        
        if not os.path.exists(MASTER_TRAIN_PATH):
            df = create_sample_hdfs_data()
            df.to_csv(MASTER_TRAIN_PATH, index=False)
    
    def train_model(self, data_path=None, model_type='RandomForest', test_size=0.2):
        """Train anomaly detection model"""
        if data_path:
            df = pd.read_csv(data_path)
        else:
            df = pd.read_csv(MASTER_TRAIN_PATH)
        
        X_raw = df['log_message'].values
        y = df['label'].values
        
        self.vectorizer = TfidfVectorizer(max_features=500, ngram_range=(1, 3), min_df=2)
        X_tfidf = self.vectorizer.fit_transform(X_raw).toarray()
        
        self.scaler = StandardScaler()
        X_scaled = self.scaler.fit_transform(X_tfidf)
        
        X_train, X_test, y_train, y_test = train_test_split(X_scaled, y, test_size=test_size, random_state=42, stratify=y)
        
        self.model_type = model_type
        
        if model_type == 'RandomForest':
            self.model = RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42, n_jobs=-1)
        elif model_type == 'LogisticRegression':
            self.model = LogisticRegression(max_iter=1000, random_state=42)
        elif model_type == 'IsolationForest':
            self.model = IsolationForest(contamination=0.3, random_state=42, n_jobs=-1)
        
        self.model.fit(X_train, y_train if model_type != 'IsolationForest' else y_train)
        
        if model_type != 'IsolationForest':
            y_pred = self.model.predict(X_test)
            accuracy = accuracy_score(y_test, y_pred)
        
        self.model_version += 1
        self.save_model()
        
        return {'status': 'success', 'version': self.model_version, 'samples': len(df), 'model_type': model_type}
    
    def predict_with_confidence(self, log_message):
        """Predict if log is anomaly"""
        if self.model is None:
            return {'prediction': 'unknown', 'confidence': 0.0, 'remediation': 'Model not trained'}
        
        X_tfidf = self.vectorizer.transform([log_message]).toarray()
        X_scaled = self.scaler.transform(X_tfidf)
        
        if self.model_type == 'IsolationForest':
            prediction = self.model.predict(X_scaled)[0]
            label = 'anomaly' if prediction == -1 else 'normal'
            confidence = 0.7
        else:
            prediction = self.model.predict(X_scaled)[0]
            label = prediction
            proba = self.model.predict_proba(X_scaled)[0] if hasattr(self.model, 'predict_proba') else [0.5, 0.5]
            confidence = max(proba)
        
        confidence = min(max(float(confidence), 0.0), 1.0)
        remediation = "Check logs" if label == 'anomaly' else "No action"
        
        return {'prediction': label, 'confidence': confidence, 'remediation': remediation}
    
    def add_feedback(self, log_message, predicted_label, actual_label, user_feedback=''):
        """Add feedback"""
        feedback_file = os.path.join(self.model_path, 'feedback_data.csv')
        feedback_data = {'timestamp': datetime.now().isoformat(), 'log_message': log_message, 'predicted_label': predicted_label, 'actual_label': actual_label, 'user_feedback': user_feedback}
        df_feedback = pd.DataFrame([feedback_data])
        if os.path.exists(feedback_file):
            df_feedback.to_csv(feedback_file, mode='a', header=False, index=False)
        else:
            df_feedback.to_csv(feedback_file, index=False)
        return {'status': 'success', 'message': 'Feedback recorded'}
    
    def retrain_with_feedback(self):
        """Retrain with feedback"""
        feedback_file = os.path.join(self.model_path, 'feedback_data.csv')
        if not os.path.exists(feedback_file):
            return {'status': 'error', 'message': 'No feedback'}
        return self.train_model(model_type=self.model_type)
    
    def save_model(self):
        """Save model"""
        model_file = os.path.join(self.model_path, f'model_v{self.model_version}.pkl')
        model_data = {'vectorizer': self.vectorizer, 'scaler': self.scaler, 'model': self.model, 'version': self.model_version, 'model_type': self.model_type, 'timestamp': datetime.now().isoformat()}
        joblib.dump(model_data, model_file)
    
    def load_model(self, version=None):
        """Load model"""
        if version is None:
            model_files = [f for f in os.listdir(self.model_path) if f.startswith('model_v') and f.endswith('.pkl')]
            if not model_files:
                return {'status': 'error', 'message': 'No models'}
            latest = sorted(model_files)[-1]
            model_file = os.path.join(self.model_path, latest)
        else:
            model_file = os.path.join(self.model_path, f'model_v{version}.pkl')
        
        if not os.path.exists(model_file):
            return {'status': 'error', 'message': 'Not found'}
        
        model_data = joblib.load(model_file)
        self.vectorizer = model_data['vectorizer']
        self.scaler = model_data['scaler']
        self.model = model_data['model']
        self.model_version = model_data['version']
        self.model_type = model_data.get('model_type', 'Unknown')
        return {'status': 'success', 'version': self.model_version}
    
    def get_model_info(self):
        """Get model info"""
        if self.model is None:
            return {'status': 'not_trained', 'version': 0}
        
        training_count = len(pd.read_csv(MASTER_TRAIN_PATH)) if os.path.exists(MASTER_TRAIN_PATH) else 0
        feedback_file = os.path.join(self.model_path, 'feedback_data.csv')
        feedback_count = len(pd.read_csv(feedback_file)) if os.path.exists(feedback_file) else 0
        
        return {'status': 'trained', 'version': self.model_version, 'model_type': self.model_type, 'training_samples': training_count, 'feedback_samples': feedback_count}
