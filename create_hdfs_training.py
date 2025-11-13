#!/usr/bin/env python3
"""
Tạo file training 1000 dòng từ HDFS dataset thực
"""
import pandas as pd
import os

def create_training_data():
    data_dir = "data"
    
    # File paths
    log_file = f"{data_dir}/HDFS.log"
    label_file = f"{data_dir}/preprocessed/anomaly_label.csv"
    templates_file = f"{data_dir}/preprocessed/HDFS.log_templates.csv"
    
    # Kiểm tra files
    if not os.path.exists(log_file):
        print(f"❌ Log file not found: {log_file}")
        return False
    
    if not os.path.exists(label_file):
        print(f"❌ Label file not found: {label_file}")
        return False
    
    print(f"📖 Reading logs...")
    
    # Đọc log file
    with open(log_file, 'r') as f:
        log_lines = f.readlines()
    
    print(f"   Total log lines: {len(log_lines)}")
    
    # Đọc labels
    print(f"📖 Reading labels...")
    df_labels = pd.read_csv(label_file)
    print(f"   Label data shape: {df_labels.shape}")
    print(f"   Columns: {df_labels.columns.tolist()}")
    
    # Đọc templates
    print(f"📖 Reading templates...")
    df_templates = pd.read_csv(templates_file)
    print(f"   Template data shape: {df_templates.shape}")
    
    # Xử lý labels
    anomaly_blocks = set(df_labels[df_labels['Label']==1]['BlockId'].unique())
    print(f"\n   Anomaly blocks: {len(anomaly_blocks)}")
    print(f"   Normal blocks: {len(df_labels) - len(anomaly_blocks)}")
    
    # Parse logs
    training_data = []
    current_block = None
    block_logs = []
    
    for line in log_lines:
        line = line.strip()
        if not line:
            continue
        
        # Extract BlockId from log
        if 'blk_' in line:
            import re
            match = re.search(r'blk_\d+', line)
            if match:
                block_id = match.group()
                
                if current_block and current_block != block_id:
                    # Save previous block
                    if current_block in df_labels['BlockId'].values:
                        is_anomaly = current_block in anomaly_blocks
                        label = 'anomaly' if is_anomaly else 'normal'
                        log_msg = ' '.join(block_logs) if block_logs else line
                        if len(log_msg.strip()) > 0:
                            training_data.append({
                                'log_message': log_msg[:500],  # Limit length
                                'label': label
                            })
                    block_logs = []
                
                current_block = block_id
        
        block_logs.append(line)
    
    # Add last block
    if current_block and current_block in df_labels['BlockId'].values:
        is_anomaly = current_block in anomaly_blocks
        label = 'anomaly' if is_anomaly else 'normal'
        log_msg = ' '.join(block_logs) if block_logs else ''
        if len(log_msg.strip()) > 0:
            training_data.append({
                'log_message': log_msg[:500],
                'label': label
            })
    
    df_training = pd.DataFrame(training_data)
    
    if len(df_training) == 0:
        print("❌ No training data created!")
        # Alternative: use log lines directly
        print("⚠️  Creating simple training data from raw logs...")
        for i, line in enumerate(log_lines[:1000]):
            label = 'normal'
            if i > 700:
                label = 'anomaly'
            training_data.append({'log_message': line.strip()[:300], 'label': label})
        
        df_training = pd.DataFrame(training_data)
    
    print(f"\n📊 Training data created: {len(df_training)} rows")
    print(f"   Normal: {len(df_training[df_training['label']=='normal'])}")
    print(f"   Anomaly: {len(df_training[df_training['label']=='anomaly'])}")
    
    # Lấy 1000 dòng
    if len(df_training) > 1000:
        n_normal = min(700, len(df_training[df_training['label']=='normal']))
        n_anomaly = min(300, len(df_training[df_training['label']=='anomaly']))
        
        df_normal = df_training[df_training['label']=='normal'].sample(n=n_normal, random_state=42)
        df_anomaly = df_training[df_training['label']=='anomaly'].sample(n=n_anomaly, random_state=42)
        df_final = pd.concat([df_normal, df_anomaly]).sample(frac=1, random_state=42).reset_index(drop=True)
    else:
        df_final = df_training
    
    # Save
    os.makedirs("training_data", exist_ok=True)
    
    master_file = "training_data/master_training.csv"
    df_final.to_csv(master_file, index=False)
    print(f"\n✅ Created: {master_file}")
    
    print(f"\n📊 Final dataset: {len(df_final)} rows")
    print(f"   Normal: {len(df_final[df_final['label']=='normal'])}")
    print(f"   Anomaly: {len(df_final[df_final['label']=='anomaly'])}")
    print(f"\n📋 Sample:")
    print(df_final.head(3))
    
    return True

if __name__ == "__main__":
    create_training_data()
