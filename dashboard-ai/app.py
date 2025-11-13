#!/usr/bin/env python3
"""
Complete Flask App - AI Log Anomaly Detection + Remediation Engine
Production Ready
"""
from flask import Flask, render_template, jsonify, request
import requests
import os
import csv
import json
from datetime import datetime, timedelta
import io
import threading
import sqlite3
import hashlib

# Import remediation engine
try:
    from remediation_engine import RemediationEngine
    print("[APP] Remediation engine imported successfully")
except ImportError as e:
    print(f"[APP] Warning: Remediation engine not available: {e}")
    RemediationEngine = None

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 100 * 1024 * 1024
app.config['UPLOAD_FOLDER'] = '/tmp/uploads'

AI_API = 'http://ai-service:5000'
TRAINING_DATA_FILE = '/app/training_data/master_training.csv'
FEEDBACK_FILE = '/app/feedback.json'
LOG_DB = '/app/training_data/logs_history.db'
REMEDIATION_DB = '/app/training_data/remediation.db'

os.makedirs('/app/training_data', exist_ok=True)
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Global metrics storage
anomaly_metrics = []
metrics_lock = threading.Lock()

# Initialize remediation engine
if RemediationEngine:
    try:
        remediation_engine = RemediationEngine(
            rules_file='/app/remediation-rules.csv',
            db_file=REMEDIATION_DB
        )
        print("[APP] Remediation engine initialized")
    except Exception as e:
        print(f"[APP] Error initializing remediation: {e}")
        remediation_engine = None
else:
    remediation_engine = None

# ===== DATABASE SETUP =====

def init_db():
    """Initialize SQLite databases"""
    conn = sqlite3.connect(LOG_DB)
    cursor = conn.cursor()
    
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS logs_history (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            node TEXT NOT NULL,
            log_message TEXT NOT NULL,
            predicted TEXT NOT NULL,
            confidence REAL NOT NULL,
            timestamp TEXT NOT NULL,
            date TEXT NOT NULL,
            log_hash TEXT NOT NULL,
            UNIQUE(node, log_hash, date)
        )
    ''')
    
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_date ON logs_history(date)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_node ON logs_history(node)')
    cursor.execute('CREATE INDEX IF NOT EXISTS idx_predicted ON logs_history(predicted)')
    
    conn.commit()
    conn.close()

init_db()

def cleanup_old_logs():
    """Remove logs older than 7 days"""
    cutoff_date = (datetime.now() - timedelta(days=7)).strftime('%Y-%m-%d')
    conn = sqlite3.connect(LOG_DB)
    cursor = conn.cursor()
    cursor.execute('DELETE FROM logs_history WHERE date < ?', (cutoff_date,))
    deleted = cursor.rowcount
    conn.commit()
    conn.close()
    
    if deleted > 0:
        print(f"[DB] Cleaned up {deleted} logs older than 7 days")

def save_log_to_db(data):
    """Save log with deduplication"""
    try:
        node = data.get('node', 'unknown')
        log = data.get('log', '')
        predicted = data.get('predicted', 'unknown')
        confidence = data.get('confidence', 0)
        timestamp = data.get('timestamp', datetime.now().isoformat())
        date = datetime.fromisoformat(timestamp).strftime('%Y-%m-%d')
        
        log_hash = hashlib.md5(log.encode()).hexdigest()
        
        conn = sqlite3.connect(LOG_DB)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO logs_history (node, log_message, predicted, confidence, timestamp, date, log_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (node, log, predicted, confidence, timestamp, date, log_hash))
            conn.commit()
            result = 'inserted'
        except sqlite3.IntegrityError:
            result = 'duplicate_skipped'
        
        conn.close()
        return result
    except Exception as e:
        print(f"[DB] Error saving log: {e}")
        return 'error'

# Cleanup thread
def auto_cleanup():
    import time
    while True:
        time.sleep(3600)
        cleanup_old_logs()

cleanup_thread = threading.Thread(target=auto_cleanup, daemon=True)
cleanup_thread.start()

# ===== ROUTES =====

@app.route('/')
def index():
    return render_template('dashboard.html')

@app.route('/monitoring')
def monitoring():
    return render_template('monitoring.html')

@app.route('/api/system')
def system():
    try:
        resp = requests.get(f'{AI_API}/health', timeout=3)
        health_status = resp.json().get('status', 'offline')
    except:
        health_status = 'offline'

    try:
        resp = requests.get(f'{AI_API}/model_info', timeout=3)
        model = resp.json()
    except:
        model = {}

    feedback_count = 0
    if os.path.exists(FEEDBACK_FILE):
        try:
            with open(FEEDBACK_FILE) as f:
                feedback_count = len(json.load(f))
        except:
            pass

    training_count = 0
    if os.path.exists(TRAINING_DATA_FILE):
        try:
            with open(TRAINING_DATA_FILE) as f:
                training_count = len(f.readlines()) - 1
        except:
            pass

    conn = sqlite3.connect(LOG_DB)
    cursor = conn.cursor()
    cursor.execute('SELECT COUNT(*) FROM logs_history')
    total_logs = cursor.fetchone()[0]
    cursor.execute("SELECT COUNT(*) FROM logs_history WHERE predicted='anomaly'")
    total_anomalies = cursor.fetchone()[0]
    conn.close()

    return jsonify({
        'health': health_status,
        'model_version': model.get('version', 0),
        'training_samples': model.get('training_samples', 0),
        'feedback_count': feedback_count,
        'file_size': training_count,
        'stored_logs': total_logs,
        'stored_anomalies': total_anomalies
    })

@app.route('/api/predict', methods=['POST'])
def predict():
    try:
        resp = requests.post(f'{AI_API}/predict', json=request.json, timeout=5)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/upload-training', methods=['POST'])
def upload_training():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file'}), 400

        file = request.files['file']
        if not file.filename.endswith('.csv'):
            return jsonify({'error': 'CSV only'}), 400

        stream = io.StringIO(file.stream.read().decode('utf-8'))
        reader = csv.DictReader(stream)
        rows = list(reader)

        if not rows:
            return jsonify({'error': 'Empty file'}), 400

        existing = []
        if os.path.exists(TRAINING_DATA_FILE):
            try:
                with open(TRAINING_DATA_FILE) as f:
                    existing = list(csv.DictReader(f))
            except:
                pass

        all_data = existing + rows

        with open(TRAINING_DATA_FILE, 'w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=['label', 'log_message'])
            writer.writeheader()
            writer.writerows(all_data)

        return jsonify({'added': len(rows), 'total': len(all_data)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/train', methods=['POST'])
def train():
    try:
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE) as f:
                feedback_list = json.load(f)

            existing = []
            if os.path.exists(TRAINING_DATA_FILE):
                with open(TRAINING_DATA_FILE) as f:
                    existing = list(csv.DictReader(f))

            for fb in feedback_list:
                existing.append({
                    'label': fb['correct'],
                    'log_message': fb['log']
                })

            seen = {}
            for row in existing:
                key = row['log_message']
                seen[key] = row

            unique_data = list(seen.values())

            with open(TRAINING_DATA_FILE, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['label', 'log_message'])
                writer.writeheader()
                writer.writerows(unique_data)

        resp = requests.post(f'{AI_API}/train', json={'model_type': 'RandomForest'}, timeout=120)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/feedback', methods=['POST'])
def feedback():
    try:
        data = request.json
        feedback_list = []
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE) as f:
                feedback_list = json.load(f)

        feedback_list.append({
            'timestamp': datetime.now().isoformat(),
            'log': data.get('log', ''),
            'predicted': data.get('predicted', ''),
            'correct': data.get('correct', ''),
            'reason': data.get('reason', '')
        })

        with open(FEEDBACK_FILE, 'w') as f:
            json.dump(feedback_list, f, indent=2)

        return jsonify({'message': f'Feedback recorded!'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/feedback/list')
def get_feedback():
    if not os.path.exists(FEEDBACK_FILE):
        return jsonify({'feedback': []})
    try:
        with open(FEEDBACK_FILE) as f:
            feedback = json.load(f)
        return jsonify({'feedback': feedback[-20:]})
    except:
        return jsonify({'feedback': []})

@app.route('/api/retrain', methods=['POST'])
def retrain():
    try:
        if os.path.exists(FEEDBACK_FILE):
            with open(FEEDBACK_FILE) as f:
                feedback_list = json.load(f)

            existing = []
            if os.path.exists(TRAINING_DATA_FILE):
                with open(TRAINING_DATA_FILE) as f:
                    existing = list(csv.DictReader(f))

            for fb in feedback_list:
                existing.append({
                    'label': fb['correct'],
                    'log_message': fb['log']
                })

            seen = {}
            for row in existing:
                key = row['log_message']
                seen[key] = row

            unique_data = list(seen.values())

            with open(TRAINING_DATA_FILE, 'w', newline='') as f:
                writer = csv.DictWriter(f, fieldnames=['label', 'log_message'])
                writer.writeheader()
                writer.writerows(unique_data)

        resp = requests.post(f'{AI_API}/retrain', timeout=120)
        return jsonify(resp.json())
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/download-template')
def download_template():
    csv_data = 'label,log_message\nnormal,Received block 1234567\nanomaly,ERROR DataNode: Transfer failed'
    return csv_data, 200, {'Content-Disposition': 'attachment; filename=template.csv', 'Content-Type': 'text/csv'}

# ===== MONITORING ENDPOINTS =====

@app.route('/api/metrics/anomaly-rate')
def get_anomaly_rate():
    with metrics_lock:
        return jsonify({'data': anomaly_metrics[-200:]})

@app.route('/api/logs/history')
def get_logs_history():
    try:
        days = int(request.args.get('days', 7))
        node = request.args.get('node', None)
        anomaly_only = request.args.get('anomaly_only', 'false') == 'true'
        
        conn = sqlite3.connect(LOG_DB)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).strftime('%Y-%m-%d')
        query = 'SELECT * FROM logs_history WHERE date >= ?'
        params = [cutoff_date]
        
        if node:
            query += ' AND node = ?'
            params.append(node)
        
        if anomaly_only:
            query += " AND predicted = 'anomaly'"
        
        query += ' ORDER BY timestamp DESC LIMIT 100'
        
        cursor.execute(query, params)
        logs = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return jsonify({'logs': logs, 'count': len(logs)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/submit-prediction', methods=['POST'])
def submit_prediction():
    try:
        data = request.json
        
        # Save to persistent database
        save_log_to_db(data)
        
        # Add to real-time metrics
        with metrics_lock:
            anomaly_metrics.append({
                'timestamp': data.get('timestamp'),
                'node': data.get('node'),
                'log': data.get('log', 'N/A'),
                'is_anomaly': data.get('predicted') == 'anomaly',
                'confidence': data.get('confidence', 0)
            })

            if len(anomaly_metrics) > 500:
                anomaly_metrics.pop(0)

        # Call remediation engine if anomaly
        if remediation_engine and data.get('predicted') == 'anomaly':
            log_entry = {
                'node': data.get('node'),
                'message': data.get('log', '')
            }
            incident_id = f"AUTO-{datetime.now().strftime('%Y%m%d%H%M%S')}"
            
            try:
                result = remediation_engine.remediate(log_entry, incident_id)
                print(f"[REMEDIATION] {result['path']}: {result['status']}")
            except Exception as e:
                print(f"[REMEDIATION] Error: {e}")

        return jsonify({'status': 'ok'})
    except Exception as e:
        print(f"[ERROR] {e}")
        return jsonify({'error': str(e)}), 500

# ===== REMEDIATION ENDPOINTS =====

@app.route('/api/remediation/rules', methods=['GET'])
def get_remediation_rules():
    """Get all remediation rules"""
    try:
        if not remediation_engine:
            return jsonify({'error': 'Remediation engine not available'}), 503
        
        rules_by_category = {}
        for rule in remediation_engine.rules:
            cat = rule['category']
            if cat not in rules_by_category:
                rules_by_category[cat] = []
            rules_by_category[cat].append({
                'pattern': rule['error_pattern'],
                'severity': rule['severity'],
                'auto_executable': rule['auto_executable'],
                'success_rate': rule['success_rate']
            })
        
        return jsonify({
            'total_rules': len(remediation_engine.rules),
            'rules_by_category': rules_by_category
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/remediation/analyze', methods=['POST'])
def analyze_anomaly():
    """Analyze anomaly and generate remediation plan"""
    try:
        if not remediation_engine:
            return jsonify({'error': 'Remediation engine not available'}), 503
        
        data = request.json
        log_entry = {
            'node': data.get('node'),
            'message': data.get('log_message')
        }
        
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{data.get('anomaly_id', 'manual')}"
        
        result = remediation_engine.remediate(log_entry, incident_id)
        
        return jsonify({
            'incident_id': incident_id,
            'remediation': result,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/remediation/history', methods=['GET'])
def get_remediation_history():
    """Get remediation history"""
    try:
        if not remediation_engine:
            return jsonify({'error': 'Remediation engine not available'}), 503
        
        node = request.args.get('node', None)
        days = int(request.args.get('days', 7))
        
        conn = sqlite3.connect(REMEDIATION_DB)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        
        if node:
            cursor.execute(
                'SELECT * FROM remediation_log WHERE node=? AND timestamp > ? ORDER BY timestamp DESC LIMIT 100',
                (node, cutoff_date)
            )
        else:
            cursor.execute(
                'SELECT * FROM remediation_log WHERE timestamp > ? ORDER BY timestamp DESC LIMIT 100',
                (cutoff_date,)
            )
        
        history = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return jsonify({'history': history, 'count': len(history)})
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/remediation/stats', methods=['GET'])
def get_remediation_stats():
    """Get remediation statistics - FIXED"""
    try:
        if not remediation_engine:
            return jsonify({'error': 'Remediation engine not available'}), 503
        
        try:
            conn = sqlite3.connect(REMEDIATION_DB)
            cursor = conn.cursor()
            
            # Check if table exists and has data
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='remediation_log'")
            if not cursor.fetchone():
                # Table doesn't exist yet
                return jsonify({
                    'total_remediations': 0,
                    'successful': 0,
                    'failed': 0,
                    'success_rate': '0%',
                    'by_path': {}
                })
            
            # Safe queries with error handling
            cursor.execute('SELECT COUNT(*) FROM remediation_log WHERE status="SUCCESS"')
            result = cursor.fetchone()
            success_count = result[0] if result else 0
            
            cursor.execute('SELECT COUNT(*) FROM remediation_log WHERE status="FAILED"')
            result = cursor.fetchone()
            failed_count = result[0] if result else 0
            
            cursor.execute('SELECT COUNT(*) FROM remediation_log')
            result = cursor.fetchone()
            total_count = result[0] if result else 0
            
            cursor.execute('SELECT remediation_path, COUNT(*) FROM remediation_log GROUP BY remediation_path')
            path_results = cursor.fetchall()
            path_stats = {row[0]: row[1] for row in path_results} if path_results else {}
            
            conn.close()
            
            success_rate = (success_count / total_count * 100) if total_count > 0 else 0
            
            return jsonify({
                'total_remediations': total_count,
                'successful': success_count,
                'failed': failed_count,
                'success_rate': f"{success_rate:.1f}%",
                'by_path': path_stats
            })
        except Exception as db_error:
            print(f"[DB Error in stats]: {db_error}")
            return jsonify({
                'total_remediations': 0,
                'successful': 0,
                'failed': 0,
                'success_rate': '0%',
                'by_path': {}
            })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/remediation/approve', methods=['POST'])
def approve_remediation():
    """Admin approves and executes SEMI-AUTO remediation"""
    try:
        if not remediation_engine:
            return jsonify({'error': 'Remediation engine not available'}), 503
        
        data = request.json
        incident_id = data.get('incident_id')
        
        # Execute the approved script
        result = remediation_engine.execute_script(
            script=data.get('script'),
            timeout=30
        )
        
        conn = sqlite3.connect(REMEDIATION_DB)
        cursor = conn.cursor()
        cursor.execute(
            'UPDATE remediation_log SET status=? WHERE incident_id=?',
            ('EXECUTED', incident_id)
        )
        conn.commit()
        conn.close()
        
        return jsonify({
            'incident_id': incident_id,
            'status': 'EXECUTED',
            'success': result[0],
            'output': result[1][:500]
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5001, debug=False, threaded=True)
