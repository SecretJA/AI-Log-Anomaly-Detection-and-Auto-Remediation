#!/usr/bin/env python3
"""
Log Normalizer for Virtual Lab
Tails nginx access.log, parses CLF format, converts to JSON, and sends to AI service
"""

import re
import time
import json
import requests
import os
from datetime import datetime
from dateutil import parser as date_parser

# Configuration
LOG_FILE = "/var/log/nginx/access.log"
AI_SERVICE_URL = os.getenv("AI_SERVICE_URL", "http://ai-service:5000")
CHECK_INTERVAL = 1  # seconds

# CLF log pattern
LOG_PATTERN = re.compile(
    r'(?P<client_ip>\S+) - - \[(?P<timestamp>[^\]]+)\] '
    r'"(?P<method>\S+) (?P<path>\S+) (?P<protocol>\S+)" '
    r'(?P<status>\d+) (?P<bytes>\d+) '
    r'"(?P<referrer>[^"]*)" "(?P<user_agent>[^"]*)"'
    r'(?: rt=(?P<response_time>[\d.]+))?'
)


class LogNormalizer:
    def __init__(self, log_file, ai_service_url):
        self.log_file = log_file
        self.ai_service_url = ai_service_url
        self.file_pos = 0
        self.processed_count = 0
        print(f"=" * 60)
        print(f"Log Normalizer initialized")
        print(f"Watching: {log_file}")
        print(f"AI Service: {ai_service_url}")
        print(f"=" * 60)

    def parse_log_line(self, line):
        """Parse CLF format log line to JSON"""
        match = LOG_PATTERN.match(line.strip())
        if not match:
            return None
        
        data = match.groupdict()
        
        # Parse timestamp
        try:
            dt = date_parser.parse(data['timestamp'], fuzzy=True)
            timestamp = dt.isoformat()
        except:
            timestamp = data['timestamp']
        
        # Build JSON structure
        log_json = {
            'timestamp': timestamp,
            'client_ip': data['client_ip'],
            'method': data['method'],
            'path': data['path'],
            'protocol': data['protocol'],
            'status': int(data['status']),
            'bytes': int(data['bytes']),
            'referrer': data['referrer'],
            'user_agent': data['user_agent'],
            'response_time': float(data.get('response_time', 0) or 0)
        }
        
        return log_json

    def send_to_ai_service(self, log_json):
        """Send parsed log to AI service for prediction"""
        try:
            # Create log message string for ML processing
            log_message = (f"{log_json['timestamp']} {log_json['client_ip']} "
                          f"{log_json['method']} {log_json['path']} "
                          f"{log_json['status']} {log_json['bytes']}")
            
            payload = {
                'log_message': log_message,
                'log_data': log_json
            }
            
            response = requests.post(
                f"{self.ai_service_url}/predict",
                json=payload,
                timeout=5
            )
            
            if response.status_code == 200:
                result = response.json()
                
                # Log result
                if result.get('prediction') == 'anomaly':
                    print(f"🚨 ANOMALY DETECTED:")
                    print(f"   IP: {log_json['client_ip']}")
                    print(f"   Path: {log_json['path']} ")
                    print(f"   Status: {log_json['status']}")
                    print(f"   Confidence: {result.get('confidence', 0):.2%}")
                    print(f"   Remediation: {result.get('remediation', 'N/A')}")
                    print(f"   Time: {log_json['timestamp']}")
                    print("-" * 60)
                else:
                    print(f"✓ Normal: {log_json['client_ip']} {log_json['method']} {log_json['path']} {log_json['status']}")
                
                # Send to dashboard for real-time display
                self.send_to_dashboard(result, log_message, log_json)
                
            else:
                print(f"❌ AI Service error: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Failed to send to AI service: {e}")
        except Exception as e:
            print(f"❌ Error processing log: {e}")

    def send_to_dashboard(self, prediction_result, log_message, log_json):
        """Send prediction result to dashboard"""
        try:
            dashboard_url = self.ai_service_url.replace(":5000", ":5001")
            payload = {
                'log_message': log_message,
                'prediction': prediction_result.get('prediction'),
                'confidence': prediction_result.get('confidence', 0),
                'remediation': prediction_result.get('remediation', ''),
                'status': log_json['status'],
                'client_ip': log_json['client_ip'],
                'path': log_json['path']
            }
            
            requests.post(
                f"{dashboard_url}/api/report_prediction",
                json=payload,
                timeout=2
            )
        except:
            pass  # Don't fail if dashboard is not available

    def tail_log(self):
        """Tail log file and process new entries"""
        # Wait for log file to exist
        while not os.path.exists(self.log_file):
            print(f"⏳ Waiting for log file: {self.log_file}")
            time.sleep(5)
        
        print(f"📁 Log file found. Starting to tail...")
        
        with open(self.log_file, 'r') as f:
            # Move to end of file
            f.seek(0, 2)
            self.file_pos = f.tell()
            
            while True:
                # Read new lines
                line = f.readline()
                
                if line:
                    log_json = self.parse_log_line(line)
                    if log_json:
                        self.send_to_ai_service(log_json)
                        self.processed_count += 1
                        
                        # Log progress every 50 entries
                        if self.processed_count % 50 == 0:
                            print(f"📊 Processed {self.processed_count} log entries")
                    
                    self.file_pos = f.tell()
                else:
                    # No new data, wait
                    time.sleep(CHECK_INTERVAL)
                    # Check if file was rotated
                    try:
                        current_size = os.path.getsize(self.log_file)
                        if current_size < self.file_pos:
                            print("🔄 Log file rotated, reopening...")
                            f.close()
                            return self.tail_log()
                    except OSError:
                        print("❌ Log file disappeared, waiting...")
                        time.sleep(5)
                        return self.tail_log()


def main():
    print("=" * 60)
    print("🚀 Virtual Lab Log Normalizer Service Starting")
    print("=" * 60)
    
    # Wait for AI service to be ready
    print("⏳ Waiting for AI service to be ready...")
    max_retries = 30
    for i in range(max_retries):
        try:
            response = requests.get(f"{AI_SERVICE_URL}/health", timeout=2)
            if response.status_code == 200:
                print("✅ AI service is ready!")
                break
        except:
            pass
        time.sleep(2)
        print(f"   Retry {i+1}/{max_retries}...")
    else:
        print("⚠️  Warning: AI service not responding, continuing anyway...")
    
    normalizer = LogNormalizer(LOG_FILE, AI_SERVICE_URL)
    normalizer.tail_log()


if __name__ == "__main__":
    main()
