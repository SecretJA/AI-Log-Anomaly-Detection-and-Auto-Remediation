#!/usr/bin/env python3
"""
CSV Validation Script for Log Anomaly Detection
Usage: python validate_csv.py --file training_data/your_data.csv
"""

import argparse
import pandas as pd
import numpy as np
import sys
import os

class CSVValidator:
    def __init__(self, file_path):
        self.file_path = file_path
        self.df = None
        self.errors = []
        self.warnings = []

    def validate(self):
        """Run all validations"""
        print(f"🔍 Validating CSV file: {self.file_path}")
        print("=" * 50)
        
        # Check file exists
        if not os.path.exists(self.file_path):
            self.errors.append(f"File not found: {self.file_path}")
            return False
        
        # Try to read file
        try:
            self.df = pd.read_csv(self.file_path)
            print(f"✅ File loaded successfully")
            print(f"   Shape: {self.df.shape}")
        except Exception as e:
            self.errors.append(f"Failed to read CSV: {str(e)}")
            return False
        
        # Run validations
        self._validate_structure()
        self._validate_required_columns()
        self._validate_log_messages()
        self._validate_labels()
        self._check_duplicates()
        
        # Print results
        print("\n" + "=" * 50)
        print("VALIDATION RESULTS")
        print("=" * 50)
        
        if self.errors:
            print(f"\n❌ ERRORS ({len(self.errors)}):")
            for error in self.errors:
                print(f"   - {error}")
        
        if self.warnings:
            print(f"\n⚠️  WARNINGS ({len(self.warnings)}):")
            for warning in self.warnings:
                print(f"   - {warning}")
        
        if not self.errors and not self.warnings:
            print("\n✅ All validations passed!")
        
        return len(self.errors) == 0

    def _validate_structure(self):
        """Validate basic structure"""
        if self.df.empty:
            self.errors.append("CSV file is empty")
        
        if len(self.df) < 10:
            self.warnings.append(f"Very few samples ({len(self.df)}), recommend at least 100")

    def _validate_required_columns(self):
        """Check required columns exist"""
        required = ['log_message', 'label']
        alt_names = {
            'log_message': ['LogMessage', 'message', 'log'],
            'label': ['Label', 'class', 'category']
        }
        
        for col in required:
            if col not in self.df.columns:
                # Check alternatives
                found = False
                for alt in alt_names.get(col, []):
                    if alt in self.df.columns:
                        self.warnings.append(f"Using '{alt}' as '{col}'")
                        self.df.rename(columns={alt: col}, inplace=True)
                        found = True
                        break
                
                if not found:
                    self.errors.append(f"Required column missing: '{col}'")

    def _validate_log_messages(self):
        """Validate log message content"""
        if 'log_message' not in self.df.columns:
            return
        
        # Check for null/empty
        null_count = self.df['log_message'].isnull().sum()
        if null_count > 0:
            self.errors.append(f"{null_count} null log messages found")
        
        # Check for empty strings
        empty_count = (self.df['log_message'].str.strip() == '').sum()
        if empty_count > 0:
            self.errors.append(f"{empty_count} empty log messages found")
        
        # Check message length
        avg_length = self.df['log_message'].str.len().mean()
        if avg_length < 10:
            self.warnings.append(f"Very short log messages (avg: {avg_length:.1f} chars)")

    def _validate_labels(self):
        """Validate labels"""
        if 'label' not in self.df.columns:
            return
        
        # Check valid labels
        valid_labels = ['normal', 'anomaly', 'Normal', 'Anomaly', '0', '1']
        invalid = ~self.df['label'].astype(str).isin(valid_labels)
        
        if invalid.any():
            invalid_values = self.df.loc[invalid, 'label'].unique()
            self.errors.append(f"Invalid labels found: {invalid_values}")
        
        # Normalize labels
        self.df['label'] = self.df['label'].astype(str).str.lower()
        self.df['label'] = self.df['label'].replace({'0': 'normal', '1': 'anomaly'})
        
        # Check distribution
        dist = self.df['label'].value_counts()
        print(f"\n📊 Label Distribution:")
        print(dist)
        
        # Check imbalance
        if len(dist) > 1:
            ratio = dist.max() / dist.min()
            if ratio > 10:
                self.warnings.append(f"Severe class imbalance (ratio: {ratio:.1f}:1)")

    def _check_duplicates(self):
        """Check for duplicate log messages"""
        if 'log_message' not in self.df.columns:
            return
        
        dup_count = self.df['log_message'].duplicated().sum()
        if dup_count > 0:
            dup_pct = dup_count / len(self.df) * 100
            self.warnings.append(f"{dup_count} duplicate log messages ({dup_pct:.1f}%)")

def main():
    parser = argparse.ArgumentParser(description='Validate CSV for Log Anomaly Detection')
    parser.add_argument('--file', type=str, required=True, help='Path to CSV file')
    parser.add_argument('--fix', action='store_true', help='Auto-fix issues and save')
    
    args = parser.parse_args()
    
    validator = CSVValidator(args.file)
    is_valid = validator.validate()
    
    if args.fix and validator.df is not None:
        # Save fixed version
        output_file = args.file.replace('.csv', '_fixed.csv')
        validator.df.to_csv(output_file, index=False)
        print(f"\n💾 Fixed version saved to: {output_file}")
    
    sys.exit(0 if is_valid else 1)

if __name__ == "__main__":
    main()
