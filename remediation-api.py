#!/usr/bin/env python3
"""
Thêm vào app.py - Remediation API endpoints
"""

from remediation_engine import RemediationEngine
import json
from datetime import datetime

# Initialize remediation engine (add to __init__ of Flask app)
remediation_engine = RemediationEngine(
    rules_file='/opt/virtual-lab/remediation-rules.csv',
    db_file='/app/training_data/remediation.db'
)

# ===== NEW ENDPOINTS =====

@app.route('/api/remediation/analyze', methods=['POST'])
def analyze_anomaly():
    """
    Analyze anomaly and generate remediation plan
    Input: {anomaly_id, node, log_message, predicted, confidence}
    """
    try:
        data = request.json
        log_entry = {
            'node': data.get('node'),
            'message': data.get('log_message')
        }
        
        incident_id = f"INC-{datetime.now().strftime('%Y%m%d%H%M%S')}-{data.get('anomaly_id', 'auto')}"
        
        # Run remediation engine
        result = remediation_engine.remediate(log_entry, incident_id)
        
        return jsonify({
            'incident_id': incident_id,
            'remediation': result,
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/remediation/rules', methods=['GET'])
def get_remediation_rules():
    """Get all remediation rules"""
    try:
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


@app.route('/api/remediation/history', methods=['GET'])
def get_remediation_history():
    """Get remediation history"""
    try:
        node = request.args.get('node', None)
        days = int(request.args.get('days', 7))
        
        conn = sqlite3.connect('/app/training_data/remediation.db')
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


@app.route('/api/remediation/approve', methods=['POST'])
def approve_remediation():
    """Admin approves and executes SEMI-AUTO remediation"""
    try:
        data = request.json
        incident_id = data.get('incident_id')
        
        # Execute the approved script
        # In production, retrieve the script from DB
        result = remediation_engine.execute_script(
            script=data.get('script'),
            timeout=30
        )
        
        conn = sqlite3.connect('/app/training_data/remediation.db')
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


@app.route('/api/remediation/stats', methods=['GET'])
def get_remediation_stats():
    """Get remediation statistics"""
    try:
        conn = sqlite3.connect('/app/training_data/remediation.db')
        cursor = conn.cursor()
        
        # Stats queries
        cursor.execute('SELECT COUNT(*) FROM remediation_log WHERE status="SUCCESS"')
        success_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM remediation_log WHERE status="FAILED"')
        failed_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT COUNT(*) FROM remediation_log')
        total_count = cursor.fetchone()[0]
        
        cursor.execute('SELECT DISTINCT remediation_path, COUNT(*) FROM remediation_log GROUP BY remediation_path')
        path_stats = {row[0]: row[1] for row in cursor.fetchall()}
        
        conn.close()
        
        success_rate = (success_count / total_count * 100) if total_count > 0 else 0
        
        return jsonify({
            'total_remediations': total_count,
            'successful': success_count,
            'failed': failed_count,
            'success_rate': f"{success_rate:.1f}%",
            'by_path': path_stats
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500
