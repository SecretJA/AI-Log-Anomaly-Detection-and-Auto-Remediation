import pandas as pd
import numpy as np
from datetime import datetime, timedelta

def create_large_dataset(n_samples=10000):
    """Generate large dataset for training"""
    np.random.seed(42)

    # Normal patterns
    normal_patterns = [
        "Received block {block_id} of size {size} from /{ip}",
        "PacketResponder: Received block {block_id} of size {size}",
        "Verification succeeded for {block_id}",
        "Served block {block_id} to /{ip}",
        "BLOCK* NameSystem.allocateBlock: {path} blk_{block_id}",
        "Starting thread to transfer block {block_id} to {ip}",
        "Deleting block {block_id} file {path}",
        "BLOCK* NameSystem.addStoredBlock: {ip} is added to blk_{block_id}",
        "PacketResponder: PacketResponder for block {block_id} terminating",
        "INFO DataNode: Receiving block {block_id}",
        "INFO NameNode: allocateBlock {path} for {ip}",
        "Served block blk_{block_id} to client {ip}"
    ]

    # Anomaly patterns
    anomaly_patterns = [
        "ERROR DataNode: Transfer of block {block_id} failed",
        "FATAL NameNode: Error reading transaction log",
        "WARN DataNode: Connection timeout while reading block {block_id}",
        "ERROR DataNode: Corrupted block {block_id} detected",
        "FATAL DataNode: Out of memory while processing block {block_id}",
        "ERROR NameNode: Unable to write to transaction log",
        "WARN DataNode: Disk error on {path}",
        "ERROR DataNode: IOException in BlockReceiver",
        "FATAL NameNode: Cannot start NameNode service",
        "ERROR DataNode: Block {block_id} verification failed",
        "FATAL DataNode: Disk failure on {path}",
        "ERROR NameNode: Transaction log corrupted"
    ]

    def generate_log(pattern, is_anomaly=False):
        block_id = np.random.randint(1000000, 9999999)
        size = np.random.randint(1000, 100000)
        ip = f"{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}.{np.random.randint(1, 255)}"
        path = f"/user/data/file_{np.random.randint(1, 1000)}.txt"

        log = pattern.format(block_id=block_id, size=size, ip=ip, path=path)
        return {
            'log_message': log,
            'label': 'anomaly' if is_anomaly else 'normal'
        }

    logs = []

    # 70% normal, 30% anomaly
    n_normal = int(n_samples * 0.7)
    n_anomaly = n_samples - n_normal

    # Generate normal logs
    for _ in range(n_normal):
        pattern = np.random.choice(normal_patterns)
        logs.append(generate_log(pattern, False))

    # Generate anomaly logs
    for _ in range(n_anomaly):
        pattern = np.random.choice(anomaly_patterns)
        logs.append(generate_log(pattern, True))

    df = pd.DataFrame(logs)
    df = df.sample(frac=1).reset_index(drop=True)  # Shuffle

    return df

if __name__ == "__main__":
    print("Generating large dataset...")
    df = create_large_dataset(n_samples=10000)

    output_file = "training_data/large_dataset.csv"
    df.to_csv(output_file, index=False)

    print(f"Generated {len(df)} samples")
    print(f"Label distribution:\n{df['label'].value_counts()}")
    print(f"Saved to: {output_file}")
