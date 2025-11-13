#!/usr/bin/env python3
"""
Training script for Log Anomaly Detection Pipeline
Usage: python train_model.py [--data-path DATA_PATH] [--model-type MODEL_TYPE]
"""

import argparse
import pandas as pd
from log_anomaly_pipeline import LogAnomalyPipeline

def main():
    parser = argparse.ArgumentParser(description='Train Log Anomaly Detection Model')
    parser.add_argument('--data-path', type=str, help='Path to CSV training data')
    parser.add_argument('--model-type', type=str, default='RandomForest',
                       choices=['RandomForest', 'IsolationForest', 'LogisticRegression'],
                       help='Type of model to train')
    parser.add_argument('--model-path', type=str, default='model_artifacts/',
                       help='Path to save model artifacts')
    
    args = parser.parse_args()
    
    # Initialize pipeline
    pipeline = LogAnomalyPipeline(model_path=args.model_path)
    
    # Train model
    print("=" * 60)
    print("Starting Model Training")
    print("=" * 60)
    print(f"Model Type: {args.model_type}")
    print(f"Data Path: {args.data_path or 'Using master training data'}")
    print(f"Model Save Path: {args.model_path}")
    
    result = pipeline.train_model(
        data_path=args.data_path,
        model_type=args.model_type
    )
    
    print("\n" + "=" * 60)
    print("Training Complete!")
    print("=" * 60)
    print(f"Status: {result['status']}")
    print(f"Version: {result['version']}")
    print(f"Samples: {result['samples']}")
    print(f"Model Type: {result['model_type']}")

if __name__ == "__main__":
    main()
