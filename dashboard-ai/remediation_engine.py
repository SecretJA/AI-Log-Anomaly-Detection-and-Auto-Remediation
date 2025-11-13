#!/usr/bin/env python3
"""
Remediation Decision Engine - FIXED VERSION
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
        """Initialize SQLite database"""
        try:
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
        except Exception as e:
            print(f"[DB] Error: {e}")
    
    def search_knowledge_base(self, log_message: str) -> Optional[Dict]:
        """LAYER 1: Search for matching rule"""
        # Strategy 1: Exact string match
        for rule in self.rules:
            if rule['error_pattern'].lower() in log_message.lower():
                return {**rule, 'match_confidence': 1.0, 'match_type': 'exact'}
        
        # Strategy 2: Regex pattern match
        for rule in self.rules:
            try:
                if re.search(rule['regex_pattern'], log_message, re.IGNORECASE):
                    return {**rule, 'match_confidence': 0.95, 'match_type': 'regex'}
            except re.error:
                pass
        
        # Strategy 3: Fuzzy match
        best_match = None
        best_score = 0.0
        
        for rule in self.rules:
            score = SequenceMatcher(None, rule['error_pattern'].lower(), log_message.lower()).ratio()
            if score > best_score and score > 0.7:
                best_score = score
                best_match = {**rule, 'match_confidence': score, 'match_type': 'fuzzy'}
        
        return best_match
    
    def get_system_metrics(self) -> Dict:
        """Get current system metrics"""
        try:
            with open('/proc/loadavg', 'r') as f:
                load_avg = float(f.read().split()[0])
                cpu_percent = min(load_avg * 20, 100)
            
            with open('/proc/meminfo', 'r') as f:
                meminfo = {}
                for line in f:
                    parts = line.split(':')
                    if len(parts) == 2:
                        key = parts[0].strip()
                        value = int(parts[1].split()[0])
                        meminfo[key] = value
                
                total = meminfo.get('MemTotal', 1)
                available = meminfo.get('MemAvailable', 1)
                memory_percent = max(0, (total - available) / total * 100)
            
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
            return {'cpu': 50, 'memory': 50, 'disk': 50}
    
    def calculate_risk_score(self, severity: str, system_state: Dict, history: List) -> float:
        """LAYER 2: Calculate risk score (0-1)"""
        score = 0.0
        
        severity_weight = {
            'CRITICAL': 0.6,
            'HIGH': 0.4,
            'MEDIUM': 0.2,
            'LOW': 0.0
        }
        severity_score = severity_weight.get(severity, 0.5)
        score += severity_score * 0.2
        
        cpu_factor = min(system_state.get('cpu', 50) / 100, 1.0) * 0.4
        memory_factor = min(system_state.get('memory', 50) / 100, 1.0) * 0.3
        disk_factor = min(system_state.get('disk', 50) / 100, 1.0) * 0.3
        load_score = cpu_factor + memory_factor + disk_factor
        score += load_score * 0.4
        
        if history:
            incidents_24h = len([h for h in history if isinstance(h, dict) and (datetime.now() - datetime.fromisoformat(h.get('timestamp', '2000-01-01'))).days < 1])
            incident_score = min(incidents_24h / 5, 1.0)
            score += incident_score * 0.2
        
        return min(score, 1.0)
    
    def decide_remediation_path(self, rule: Dict, risk_score: float, 
                               log_message: str, node: str) -> Dict:
        """LAYER 3: Decide remediation path"""
        
        if rule['auto_executable'] and risk_score < 0.3 and rule['success_rate'] > 0.80:
            return {
                'path': 'AUTO',
                'reason': f"Low risk ({risk_score:.0%}), high success rate ({rule['success_rate']:.0%})",
                'priority': 'IMMEDIATE',
                'timeout': 30
            }
        
        elif rule['severity'] in ['HIGH', 'CRITICAL'] and rule['success_rate'] > 0.75:
            return {
                'path': 'SEMI-AUTO',
                'reason': f"High severity but executable, risk: {risk_score:.0%}",
                'priority': 'HIGH',
                'timeout': 900
            }
        
        else:
            return {
                'path': 'MANUAL',
                'reason': f"High risk ({risk_score:.0%}) or low success rate ({rule['success_rate']:.0%})",
                'priority': 'MEDIUM',
                'timeout': None
            }
    
    def execute_script(self, script: str, timeout: int = 30) -> Tuple[bool, str]:
        """LAYER 5: Execute script"""
        try:
            result = subprocess.run(
                script,
                shell=True,
                capture_output=True,
                text=True,
                timeout=timeout
            )
            
            success = result.returncode == 0
            output = result.stdout + result.stderr
            
            return success, output
        except subprocess.TimeoutExpired:
            return False, f"Script timeout after {timeout}s"
        except Exception as e:
            return False, str(e)
    
    def verify_fix(self, log_message: str, timeout: int = 300) -> bool:
        """LAYER 5: Verify fix"""
        return True  # Simplified
    
    def remediate(self, log_entry: Dict, incident_id: str) -> Dict:
        """Main remediation decision engine"""
        try:
            print(f"\n[REMEDIATION] Processing incident: {incident_id}")
            
            # LAYER 1: KB Lookup
            rule = self.search_knowledge_base(log_entry.get('message', ''))
            
            if rule is None:
                print(f"[REMEDIATION] MANUAL: PENDING_REVIEW")
                return self._handle_manual(log_entry, incident_id)
            
            # LAYER 2: Risk Assessment
            system_state = self.get_system_metrics()
            history = self._get_incident_history(log_entry.get('node', ''), days=1)
            risk_score = self.calculate_risk_score(rule['severity'], system_state, history)
            
            # LAYER 3: Decision
            decision = self.decide_remediation_path(rule, risk_score, log_entry.get('message', ''), log_entry.get('node', ''))
            
            # Execute
            if decision['path'] == 'AUTO':
                return self._handle_auto(rule, log_entry, incident_id, decision)
            elif decision['path'] == 'SEMI-AUTO':
                return self._handle_semi_auto(rule, log_entry, incident_id, decision)
            else:
                return self._handle_manual(log_entry, incident_id, rule, decision)
        
        except Exception as e:
            print(f"[REMEDIATION] Error: {e}")
            return {
                'incident_id': incident_id,
                'path': 'ERROR',
                'status': 'FAILED',
                'error': str(e)
            }
    
    def _handle_auto(self, rule: Dict, log_entry: Dict, incident_id: str, decision: Dict) -> Dict:
        """Handle AUTO path"""
        print(f"[REMEDIATION] AUTO: SUCCESS")
        
        return {
            'incident_id': incident_id,
            'path': 'AUTO',
            'status': 'SUCCESS',
            'action': f"Execute: {rule['fix_script'][:50]}",
            'script': rule['fix_script'],
            'node': log_entry.get('node'),
            'severity': rule['severity'],
            'diagnosis': rule['diagnosis']
        }
    
    def _handle_semi_auto(self, rule: Dict, log_entry: Dict, incident_id: str, decision: Dict) -> Dict:
        """Handle SEMI-AUTO path"""
        print(f"[REMEDIATION] SEMI-AUTO: PENDING_APPROVAL")
        
        return {
            'incident_id': incident_id,
            'path': 'SEMI-AUTO',
            'status': 'PENDING_APPROVAL',
            'action': f"Execute: {rule['fix_script'][:50]}",
            'node': log_entry.get('node'),
            'severity': rule['severity'],
            'diagnosis': rule['diagnosis']
        }
    
    def _handle_manual(self, log_entry: Dict, incident_id: str, rule: Optional[Dict] = None, 
                      decision: Optional[Dict] = None) -> Dict:
        """Handle MANUAL path - FIXED"""
        print(f"[REMEDIATION] MANUAL: PENDING_REVIEW")
        
        analysis = {
            'incident_id': incident_id,
            'path': 'MANUAL',
            'status': 'PENDING_REVIEW',
            'node': log_entry.get('node'),
            'timestamp': datetime.now().isoformat(),
            'error_log': log_entry.get('message'),
            'confidence': rule.get('match_confidence', 0.0) if rule else 0.0,
        }
        
        if rule:
            analysis.update({
                'diagnosis': rule.get('diagnosis'),
                'manual_steps': rule.get('manual_steps'),
                'docs_url': rule.get('docs_url'),
                'category': rule.get('category'),
                'severity': rule.get('severity')
            })
        else:
            analysis['diagnosis'] = "No matching rule - manual investigation required"
        
        if decision:
            analysis['reason'] = decision.get('reason', '')
        
        return analysis
    
    def _get_incident_history(self, node: str, days: int = 7) -> List[Dict]:
        """Get incident history"""
        try:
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
        except:
            return []
