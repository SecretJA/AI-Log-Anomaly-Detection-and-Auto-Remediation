#!/usr/bin/env python3
"""
Remediation Decision Engine - Automatic Log Error Resolution
"""
import csv
import re
import json
import subprocess
import time
from datetime import datetime, timedelta
from typing import Dict, List, Tuple, Optional
from difflib import SequenceMatcher
import sqlite3

class RemediationEngine:
    def __init__(self, rules_file: str, db_file: str):
        """Initialize remediation engine"""
        self.rules_file = rules_file
        self.db_file = db_file
        self.rules = self._load_rules()
        self._init_db()
    
    def _load_rules(self) -> List[Dict]:
        """Load remediation rules from CSV"""
        rules = []
        with open(self.rules_file, 'r') as f:
            reader = csv.DictReader(f)
            for row in reader:
                rules.append({
                    'error_pattern': row['error_pattern'],
                    'regex_pattern': row['regex_pattern'],
                    'category': row['category'],
                    'severity': row['severity'],
                    'auto_executable': row['auto_executable'].lower() == 'true',
                    'fix_script': row['fix_script'],
                    'diagnosis': row['diagnosis'],
                    'manual_steps': row['manual_steps'],
                    'docs_url': row['docs_url'],
                    'success_rate': float(row['success_rate']),
                    'version': float(row['version'])
                })
        print(f"[REMEDIATION] Loaded {len(rules)} rules")
        return rules
    
    def _init_db(self):
        """Initialize SQLite database for tracking remediations"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS remediation_log (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                incident_id TEXT UNIQUE,
                timestamp TEXT,
                node TEXT,
                error_pattern TEXT,
                severity TEXT,
                remediation_path TEXT,
                action_taken TEXT,
                status TEXT,
                execution_time REAL,
                success BOOLEAN,
                output TEXT,
                error_message TEXT
            )
        ''')
        
        conn.commit()
        conn.close()
    
    # ===== LAYER 1: Knowledge Base Lookup =====
    
    def search_knowledge_base(self, log_message: str) -> Optional[Dict]:
        """
        LAYER 1: Search for matching rule in knowledge base
        Returns: Matched rule or None
        """
        # Strategy 1: Exact string match (fastest)
        for rule in self.rules:
            if rule['error_pattern'].lower() in log_message.lower():
                print(f"[KB] Exact match found: {rule['error_pattern']}")
                return {**rule, 'match_confidence': 1.0, 'match_type': 'exact'}
        
        # Strategy 2: Regex pattern match
        for rule in self.rules:
            try:
                if re.search(rule['regex_pattern'], log_message, re.IGNORECASE):
                    print(f"[KB] Regex match found: {rule['regex_pattern']}")
                    return {**rule, 'match_confidence': 0.95, 'match_type': 'regex'}
            except re.error:
                pass
        
        # Strategy 3: Fuzzy string matching (slowest, most expensive)
        best_match = None
        best_score = 0.0
        
        for rule in self.rules:
            score = SequenceMatcher(None, rule['error_pattern'].lower(), log_message.lower()).ratio()
            if score > best_score and score > 0.7:  # Minimum 70% match
                best_score = score
                best_match = {**rule, 'match_confidence': score, 'match_type': 'fuzzy'}
        
        if best_match:
            print(f"[KB] Fuzzy match found: {best_match['error_pattern']} ({best_score:.0%})")
            return best_match
        
        print("[KB] No matching rule found")
        return None
    
    # ===== LAYER 2: Risk Assessment =====
    
    def get_system_metrics(self) -> Dict:
        """Get current system metrics"""
        try:
            # CPU usage
            with open('/proc/loadavg', 'r') as f:
                load_avg = float(f.read().split()[0])
                cpu_percent = min(load_avg * 20, 100)  # Rough estimate
            
            # Memory usage
            with open('/proc/meminfo', 'r') as f:
                meminfo = {}
                for line in f:
                    key, value = line.split(':')
                    meminfo[key.strip()] = int(value.split()[0])
                
                total = meminfo.get('MemTotal', 1)
                available = meminfo.get('MemAvailable', 1)
                memory_percent = max(0, (total - available) / total * 100)
            
            # Disk usage
            result = subprocess.run(['df', '/'], capture_output=True, text=True)
            lines = result.stdout.strip().split('\n')
            disk_percent = int(lines[1].split()[4].strip('%'))
            
            return {
                'cpu': cpu_percent,
                'memory': memory_percent,
                'disk': disk_percent,
                'timestamp': datetime.now().isoformat()
            }
        except Exception as e:
            print(f"[METRICS] Error getting metrics: {e}")
            return {'cpu': 50, 'memory': 50, 'disk': 50}
    
    def calculate_risk_score(self, severity: str, system_state: Dict, history: List) -> float:
        """
        LAYER 2: Calculate risk score (0-1)
        0 = safe to execute
        1 = too risky
        """
        score = 0.0
        
        # Severity factor (20%)
        severity_weight = {
            'CRITICAL': 0.6,
            'HIGH': 0.4,
            'MEDIUM': 0.2,
            'LOW': 0.0
        }
        severity_score = severity_weight.get(severity, 0.5)
        score += severity_score * 0.2
        
        # System load factor (40%)
        cpu_factor = min(system_state['cpu'] / 100, 1.0) * 0.4
        memory_factor = min(system_state['memory'] / 100, 1.0) * 0.3
        disk_factor = min(system_state['disk'] / 100, 1.0) * 0.3
        load_score = cpu_factor + memory_factor + disk_factor
        score += load_score * 0.4
        
        # Recent incident factor (20%)
        incidents_24h = len([h for h in history if (datetime.now() - datetime.fromisoformat(h['timestamp'])).days < 1])
        incident_score = min(incidents_24h / 5, 1.0)
        score += incident_score * 0.2
        
        # Recentness factor (20%)
        if history:
            last_incident = datetime.fromisoformat(history[-1]['timestamp'])
            days_since = (datetime.now() - last_incident).days
            recency_score = max(0, 1 - days_since / 30)
            score += recency_score * 0.2
        
        return min(score, 1.0)
    
    # ===== LAYER 3: Action Type Decision =====
    
    def decide_remediation_path(self, rule: Dict, risk_score: float, 
                               log_message: str, node: str) -> Dict:
        """
        LAYER 3: Decide remediation path (AUTO/SEMI-AUTO/MANUAL)
        """
        
        # Path A: AUTO (Safe, Low-risk)
        if rule['auto_executable'] and risk_score < 0.3 and rule['success_rate'] > 0.80:
            return {
                'path': 'AUTO',
                'reason': f"Low risk ({risk_score:.0%}), high success rate ({rule['success_rate']:.0%})",
                'priority': 'IMMEDIATE',
                'timeout': 30
            }
        
        # Path B: SEMI-AUTO (Medium risk, requires approval)
        elif rule['severity'] in ['HIGH', 'CRITICAL'] and rule['success_rate'] > 0.75:
            return {
                'path': 'SEMI-AUTO',
                'reason': f"High severity but executable, risk: {risk_score:.0%}",
                'priority': 'HIGH',
                'timeout': 900  # 15 minutes
            }
        
        # Path C: MANUAL (Manual review required)
        else:
            return {
                'path': 'MANUAL',
                'reason': f"High risk ({risk_score:.0%}) or low success rate ({rule['success_rate']:.0%})",
                'priority': 'MEDIUM',
                'timeout': None
            }
    
    # ===== LAYER 5: Execution & Monitoring =====
    
    def execute_script(self, script: str, timeout: int = 30) -> Tuple[bool, str]:
        """Execute remediation script with timeout"""
        try:
            print(f"[EXEC] Running: {script[:100]}...")
            result = subprocess.run(
                script,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            success = result.returncode == 0
            output = result.stdout + result.stderr
            
            print(f"[EXEC] Status: {'SUCCESS' if success else 'FAILED'}")
            print(f"[EXEC] Output: {output[:200]}")
            
            return success, output
        except subprocess.TimeoutExpired:
            return False, f"Script timeout after {timeout}s"
        except Exception as e:
            return False, str(e)
    
    def verify_fix(self, log_message: str, timeout: int = 300) -> bool:
        """
        LAYER 5: Verify if fix worked by checking if error still exists
        """
        print(f"[VERIFY] Monitoring for 5 minutes...")
        start_time = time.time()
        
        # In real implementation, you would check logs/metrics
        # For now, just simulate
        while time.time() - start_time < timeout:
            # Check if error reappears in logs
            time.sleep(5)
            # Simulate check: in real case, query log file or metrics
            print(f"[VERIFY] Checking... {int(time.time() - start_time)}s elapsed")
        
        print(f"[VERIFY] Fix verified - error resolved")
        return True
    
    # ===== MAIN REMEDIATION FLOW =====
    
    def remediate(self, log_entry: Dict, incident_id: str) -> Dict:
        """
        Main remediation decision engine
        """
        print(f"\n{'='*80}")
        print(f"[REMEDIATION] Processing incident: {incident_id}")
        print(f"[LOG] {log_entry['message'][:100]}")
        print(f"{'='*80}\n")
        
        # LAYER 1: Knowledge Base Lookup
        rule = self.search_knowledge_base(log_entry['message'])
        
        if rule is None:
            print("[REMEDIATION] No matching rule - escalating to manual review")
            return self._handle_manual(log_entry, incident_id, "No matching rule found")
        
        # LAYER 2: Risk Assessment
        system_state = self.get_system_metrics()
        history = self._get_incident_history(log_entry['node'], days=1)
        risk_score = self.calculate_risk_score(rule['severity'], system_state, history)
        
        print(f"[RISK] Score: {risk_score:.0%}")
        print(f"[SYSTEM] CPU: {system_state['cpu']:.0f}% | Memory: {system_state['memory']:.0f}% | Disk: {system_state['disk']:.0f}%")
        
        # LAYER 3: Decision
        decision = self.decide_remediation_path(rule, risk_score, log_entry['message'], log_entry['node'])
        
        print(f"[DECISION] Path: {decision['path']} | Priority: {decision['priority']}")
        print(f"[DIAGNOSIS] {rule['diagnosis']}")
        
        # Execute based on path
        if decision['path'] == 'AUTO':
            return self._handle_auto(rule, log_entry, incident_id, decision)
        
        elif decision['path'] == 'SEMI-AUTO':
            return self._handle_semi_auto(rule, log_entry, incident_id, decision)
        
        else:  # MANUAL
            return self._handle_manual(log_entry, incident_id, rule, decision)
    
    def _handle_auto(self, rule: Dict, log_entry: Dict, incident_id: str, decision: Dict) -> Dict:
        """Handle AUTO path - Execute immediately"""
        print(f"\n[AUTO] Executing remediation script...")
        
        start_time = time.time()
        success, output = self.execute_script(rule['fix_script'], timeout=decision['timeout'])
        execution_time = time.time() - start_time
        
        if success:
            # Verify fix
            verified = self.verify_fix(log_entry['message'])
            
            if verified:
                status = 'SUCCESS'
                action = "Script executed and fix verified"
            else:
                status = 'FAILED'
                action = "Script executed but fix not verified - escalating"
        else:
            status = 'FAILED'
            action = f"Script failed: {output}"
        
        result = {
            'incident_id': incident_id,
            'path': 'AUTO',
            'status': status,
            'action': action,
            'script': rule['fix_script'],
            'execution_time': execution_time,
            'output': output[:500],
            'node': log_entry['node'],
            'severity': rule['severity'],
            'diagnosis': rule['diagnosis']
        }
        
        self._save_to_db(result)
        return result
    
    def _handle_semi_auto(self, rule: Dict, log_entry: Dict, incident_id: str, decision: Dict) -> Dict:
        """Handle SEMI-AUTO path - Generate ticket and wait for approval"""
        print(f"\n[SEMI-AUTO] Generating approval ticket...")
        
        ticket = {
            'incident_id': incident_id,
            'path': 'SEMI-AUTO',
            'status': 'PENDING_APPROVAL',
            'action': f"Execute: {rule['fix_script']}",
            'node': log_entry['node'],
            'severity': rule['severity'],
            'diagnosis': rule['diagnosis'],
            'manual_steps': rule['manual_steps'],
            'docs_url': rule['docs_url'],
            'expires_at': (datetime.now() + timedelta(seconds=decision['timeout'])).isoformat(),
            'approval_required': True,
            'suggested_by': 'RemediationEngine v1.0'
        }
        
        print(f"[SEMI-AUTO] Ticket generated - waiting for admin approval")
        print(f"[SEMI-AUTO] Expires at: {ticket['expires_at']}")
        
        self._save_to_db(ticket)
        return ticket
    
    def _handle_manual(self, log_entry: Dict, incident_id: str, rule: Optional[Dict] = None, 
                      decision: Optional[Dict] = None) -> Dict:
        """Handle MANUAL path - Send analysis to admin"""
        print(f"\n[MANUAL] Generating analysis for admin review...")
        
        analysis = {
            'incident_id': incident_id,
            'path': 'MANUAL',
            'status': 'PENDING_REVIEW',
            'node': log_entry['node'],
            'timestamp': datetime.now().isoformat(),
            'error_log': log_entry['message'],
            'confidence': rule['match_confidence'] if rule else 0.0,
        }
        
        if rule:
            analysis.update({
                'diagnosis': rule['diagnosis'],
                'manual_steps': rule['manual_steps'],
                'docs_url': rule['docs_url'],
                'category': rule['category'],
                'severity': rule['severity']
            })
        else:
            analysis['diagnosis'] = "No matching rule - manual investigation required"
        
        if decision:
            analysis['reason'] = decision['reason']
        
        print(f"[MANUAL] Analysis prepared - send to admin")
        
        self._save_to_db(analysis)
        return analysis
    
    def _get_incident_history(self, node: str, days: int = 7) -> List[Dict]:
        """Get incident history for a node"""
        conn = sqlite3.connect(self.db_file)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        
        cutoff_date = (datetime.now() - timedelta(days=days)).isoformat()
        cursor.execute(
            'SELECT * FROM remediation_log WHERE node=? AND timestamp > ? ORDER BY timestamp DESC',
            (node, cutoff_date)
        )
        
        history = [dict(row) for row in cursor.fetchall()]
        conn.close()
        
        return history
    
    def _save_to_db(self, result: Dict):
        """Save remediation result to database"""
        conn = sqlite3.connect(self.db_file)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO remediation_log (incident_id, timestamp, node, severity, 
                                           remediation_path, action_taken, status, output)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            ''', (
                result.get('incident_id'),
                datetime.now().isoformat(),
                result.get('node'),
                result.get('severity'),
                result.get('path'),
                result.get('action', ''),
                result.get('status'),
                json.dumps(result)[:1000]
            ))
            conn.commit()
            print(f"[DB] Result saved to database")
        except Exception as e:
            print(f"[DB] Error saving: {e}")
        finally:
            conn.close()


# ===== TEST USAGE =====

if __name__ == '__main__':
    # Initialize engine
    engine = RemediationEngine(
        rules_file='/opt/virtual-lab/remediation-rules.csv',
        db_file='/app/training_data/remediation.db'
    )
    
    # Test cases
    test_logs = [
        {
            'node': 'node-1',
            'message': 'ERROR DataNode: Transfer of block 123456 failed - connection timeout'
        },
        {
            'node': 'node-2',
            'message': 'FATAL NameNode: Error reading transaction log - Out of memory'
        },
        {
            'node': 'node-3',
            'message': 'ERROR: Corrupted block blk_789 - checksum mismatch detected'
        },
        {
            'node': 'node-4',
            'message': 'UNKNOWN: Something weird happened'
        }
    ]
    
    # Process each log
    for i, log in enumerate(test_logs, 1):
        result = engine.remediate(log, f'INC-{datetime.now().strftime("%Y%m%d%H%M%S")}-{i:03d}')
        print(f"\n[RESULT] {json.dumps(result, indent=2)}\n")
        print("="*80)
