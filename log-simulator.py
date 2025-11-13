#!/usr/bin/env python3
"""
Improved Log Generator - 70% Normal, 30% Anomaly
"""
import requests
import random
import time
from datetime import datetime

AI_API = 'http://localhost:5000'
DASHBOARD_API = 'http://localhost:5001'

NODES = ['node-1', 'node-2', 'node-3', 'node-4', 'node-5']

# NORMAL logs (70%)
NORMAL_LOGS = [
    "Received block {} of size 67108864 from {}",
    "Sent block blk_{} to /192.168.1.100:50010",
    "Heartbeat received from DataNode /10.0.0.{}",
    "Block report from DataNode /192.168.1.{} - 2048 blocks",
    "FSNamesystem initialized - {} datanodes available",
    "Datanode {} registered with Namenode",
    "Successfully received replicated block blk_{}",
    "Processing replication work for block {}",
    "Block report contains {} blocks of size 67108864",
    "Received block {} from /192.168.1.{} successfully",
]

# ANOMALY logs (30%)
ANOMALY_LOGS = [
    "ERROR DataNode: Transfer of block {} failed - connection timeout",
    "FATAL NameNode: Error reading transaction log - corrupted file",
    "ERROR: Corrupted block blk_{} - checksum mismatch detected",
    "CRITICAL: Datanode {} down for more than 10 minutes",
    "ERROR: Replication failed for block {} - no available replicas",
    "WARNING: Disk error detected in DataNode {} - I/O error",
    "FATAL: Namenode exiting - Out of memory ({}MB used)",
    "ERROR: Cannot connect to NameNode - connection refused",
    "WARNING: DataNode {} slow block recovery - timeout {}s",
    "ERROR: Block {} under-replicated - only {} replicas available",
]

def generate_log(node):
    """Generate random log with 70% normal, 30% anomaly"""
    # 70% normal, 30% anomaly
    if random.random() < 0.7:
        template = random.choice(NORMAL_LOGS)
        is_anomaly = False
    else:
        template = random.choice(ANOMALY_LOGS)
        is_anomaly = True
    
    # Fill placeholders
    block_id = random.randint(100000, 999999)
    port = random.randint(1, 254)
    memory = random.randint(1024, 8192)
    replicas = random.randint(1, 3)
    timeout_s = random.randint(30, 300)
    
    log = template.format(block_id, port, memory, replicas, timeout_s)
    
    return {
        'node': node,
        'timestamp': datetime.now().isoformat(),
        'log': log,
        'is_anomaly': is_anomaly
    }

def send_log(log_entry):
    """Send log to AI for prediction"""
    try:
        # Ask AI to predict
        resp = requests.post(f'{AI_API}/predict', 
            json={'log_message': log_entry['log']},
            timeout=3
        )
        result = resp.json()
        
        # Add prediction result
        log_entry['predicted'] = result.get('prediction', 'unknown')
        log_entry['confidence'] = result.get('confidence', 0)
        
        # Send to dashboard
        requests.post(f'{DASHBOARD_API}/api/submit-prediction',
            json=log_entry,
            timeout=2
        )
        
        return log_entry
    except Exception as e:
        print(f"Error: {e}")
        return None

def main():
    print("=" * 80)
    print("LOG SIMULATOR - Real-time Log Generation")
    print(f"AI API: {AI_API}")
    print(f"Dashboard: {DASHBOARD_API}/monitoring")
    print("Distribution: 70% Normal, 30% Anomaly")
    print("=" * 80)
    print()
    
    iteration = 0
    while True:
        iteration += 1
        for node in NODES:
            # Generate log
            log_entry = generate_log(node)
            
            # Send to AI & get prediction
            result = send_log(log_entry)
            
            if result:
                status = '🚨 ANOMALY' if result['predicted'] == 'anomaly' else '✅ NORMAL'
                conf = result['confidence']
                actual = '(actual anomaly)' if log_entry['is_anomaly'] else '(actual normal)'
                print(f"[{iteration:4d}] {status} ({conf:.0%}) {actual:18s} | {result['node']:6s} | {result['log'][:60]}")
        
        time.sleep(2)

if __name__ == '__main__':
    main()
