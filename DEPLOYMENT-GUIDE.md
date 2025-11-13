# 📋 TRIỂN KHAI REMEDIATION ENGINE - HƯỚNG DẪN CHI TIẾT

## Step 1: Copy Files to Dashboard Container

```bash
# Copy remediation rules CSV
cp /tmp/remediation-rules.csv /opt/virtual-lab/dashboard-ai/

# Copy Python engine
cp /tmp/remediation_engine.py /opt/virtual-lab/dashboard-ai/

# Copy API endpoints
cp /tmp/remediation-api.py /opt/virtual-lab/dashboard-ai/
```

---

## Step 2: Update Flask app.py

Add these lines to `/opt/virtual-lab/dashboard-ai/app.py`:

```python
# At the top after imports
from remediation_engine import RemediationEngine
import sqlite3
from datetime import datetime, timedelta

# After initialization of Flask app
remediation_engine = RemediationEngine(
    rules_file='/app/remediation-rules.csv',
    db_file='/app/training_data/remediation.db'
)

# Then add all the NEW ENDPOINTS from remediation-api.py
```

---

## Step 3: Restart Docker Container

```bash
# Restart dashboard
docker compose restart dashboard-ai

# Check logs
docker compose logs dashboard-ai --tail 20

# Should see: [REMEDIATION] Loaded 11 rules
```

---

## Step 4: Test the System

### Test 1: Get remediation rules

```bash
curl http://localhost:5001/api/remediation/rules | python -m json.tool
```

Expected output:
```json
{
  "total_rules": 11,
  "rules_by_category": {
    "network": [...],
    "resource": [...],
    ...
  }
}
```

### Test 2: Analyze an anomaly

```bash
curl -X POST http://localhost:5001/api/remediation/analyze \
  -H "Content-Type: application/json" \
  -d '{
    "anomaly_id": "TEST-001",
    "node": "node-1",
    "log_message": "ERROR DataNode: Transfer of block 123456 failed - connection timeout",
    "predicted": "anomaly",
    "confidence": 0.91
  }' | python -m json.tool
```

Expected output:
```json
{
  "incident_id": "INC-20251103080000-TEST-001",
  "remediation": {
    "path": "AUTO",
    "status": "SUCCESS",
    "action": "Script executed and fix verified",
    "script": "systemctl restart hdfs-datanode && ...",
    "execution_time": 8.5
  }
}
```

### Test 3: Get remediation history

```bash
curl "http://localhost:5001/api/remediation/history?node=node-1&days=7" | python -m json.tool
```

### Test 4: Get statistics

```bash
curl http://localhost:5001/api/remediation/stats | python -m json.tool
```

Expected:
```json
{
  "total_remediations": 5,
  "successful": 4,
  "failed": 1,
  "success_rate": "80.0%",
  "by_path": {
    "AUTO": 4,
    "MANUAL": 1
  }
}
```

---

## Step 5: Integrate with Anomaly Detection

Modify the `/api/submit-prediction` endpoint to call remediation:

```python
@app.route('/api/submit-prediction', methods=['POST'])
def submit_prediction():
    try:
        data = request.json
        
        # ... existing code ...
        
        # NEW: If anomaly detected, analyze remediation
        if data.get('predicted') == 'anomaly':
            # Call remediation engine
            remediation_result = remediation_engine.remediate(
                log_entry={'node': data.get('node'), 'message': data.get('log')},
                incident_id=f"AUTO-{data.get('timestamp')[:10]}"
            )
            
            print(f"[REMEDIATION] {remediation_result['path']}: {remediation_result['status']}")
        
        return jsonify({'status': 'ok'})
    except Exception as e:
        print(f"[ERROR] {e}")
        return jsonify({'error': str(e)}), 500
```

---

## Step 6: Create Admin Dashboard Page

Add to monitoring dashboard to show remediation actions:

```html
<!-- Add to monitoring.html -->
<div class="remediation-panel">
  <h3>🔧 Recent Remediations</h3>
  <div id="remediationList"></div>
</div>

<script>
function loadRemediations() {
  fetch('/api/remediation/history?days=1')
    .then(r => r.json())
    .then(d => {
      const html = d.history.map(r => `
        <div class="remediation-item ${r.status.toLowerCase()}">
          <span class="status">${r.status}</span>
          <span class="path">${r.remediation_path}</span>
          <span class="node">${r.node}</span>
          <span class="time">${new Date(r.timestamp).toLocaleTimeString()}</span>
        </div>
      `).join('');
      document.getElementById('remediationList').innerHTML = html;
    });
}

setInterval(loadRemediations, 5000);
loadRemediations();
</script>
```

---

## Step 7: Add More Rules (Optional)

Edit `/opt/virtual-lab/remediation-rules.csv` to add more error patterns:

```csv
"Specific Error Pattern","regex_pattern","category","severity","auto_executable","fix_script","diagnosis","manual_steps","docs_url","success_rate","version"
```

---

## Step 8: Test with Simulator

The logs from simulator will now trigger remediation automatically:

```bash
# Terminal 1: Run simulator
python3 /opt/virtual-lab/log-simulator.py

# Terminal 2: Watch remediation logs
docker compose logs dashboard-ai -f | grep REMEDIATION

# Terminal 3: Check remediation stats
watch -n 5 'curl -s http://localhost:5001/api/remediation/stats | python -m json.tool'
```

---

## 📊 EXPECTED FLOW

```
Simulator generates log
  ↓
Flask receives via /api/submit-prediction
  ↓
AI predicts: ANOMALY (91%)
  ↓
NEW: Call remediation_engine.remediate()
  ↓
├─ LAYER 1: KB Lookup → Find matching rule
├─ LAYER 2: Risk Assessment → risk_score = 0.25
├─ LAYER 3: Decision → Path = AUTO
├─ LAYER 4: (skipped - rule found)
└─ LAYER 5: Execute → systemctl restart hdfs-datanode
           ↓
           Verify fix → SUCCESS ✅
           ↓
           Save to DB + Dashboard shows "RESOLVED"
```

---

## 🎯 MONITORING & ALERTS

### Check remediation stats regularly:

```bash
# Every 5 minutes
*/5 * * * * curl -s http://localhost:5001/api/remediation/stats >> /var/log/remediation-stats.log
```

### Alert if too many failures:

```bash
# In your monitoring script
if [ $(curl -s http://localhost:5001/api/remediation/stats | jq .failed) -gt 3 ]; then
  send_alert "Too many failed remediations"
fi
```

---

## 🔧 TROUBLESHOOTING

### Issue: "No matching rule found"
- ✅ Add new pattern to remediation-rules.csv
- ✅ Check regex syntax

### Issue: Script fails to execute
- ✅ Check script syntax: `bash -n script.sh`
- ✅ Verify permissions: `chmod +x script`
- ✅ Check timeouts not exceeded

### Issue: False positives (wrong remediation)
- ✅ Lower auto_executable flag in CSV
- ✅ Increase required success_rate threshold
- ✅ Adjust risk_score threshold (0.3)

---

## 📈 NEXT STEPS

1. **Add more rules** - Expand remediation-rules.csv (target: 50+ rules)
2. **Test in staging** - Run 1 week in SEMI-AUTO mode
3. **Enable AUTO** - Gradually increase auto_executable rules
4. **LLM Fallback** - Integrate GPT/Gemini for unknown errors (Optional)
5. **Machine Learning** - Train model to predict best remediation path

---

## 💰 COST ESTIMATE

- **CSV Rules Only**: Free
- **Add LLM Fallback**: ~$0.01-0.05 per unknown error
- **Infrastructure**: Included in existing Docker setup
- **Estimated ROI**: 50% reduction in manual incident handling

---

**Ready to deploy?** Run:

```bash
cd /opt/virtual-lab
docker compose restart dashboard-ai
sleep 5
curl http://localhost:5001/api/remediation/stats
```
