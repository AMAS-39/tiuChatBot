#!/usr/bin/env python3
"""
Startup script for the enhanced TIU Advisor Rasa bot
This script starts both the Rasa server and action server
"""

import subprocess
import time
import sys
import os
from pathlib import Path

def check_dependencies():
    """Check if required files exist"""
    required_files = [
        "TIU_Remaining_Faculties_Detailed.json",
        "final_handbook_embeddings.json",
        "final_department_embeddings.json"
    ]
    
    missing_files = []
    for file in required_files:
        if not Path(file).exists():
            missing_files.append(file)
    
    if missing_files:
        print("❌ Missing required files:")
        for file in missing_files:
            print(f"   - {file}")
        print("\nPlease run generate_final_embeddings.py first to create the required embedding files.")
        return False
    
    return True

def train_model():
    """Train the Rasa model"""
    print("🤖 Training Rasa model...")
    try:
        result = subprocess.run(["rasa", "train"], capture_output=True, text=True)
        if result.returncode == 0:
            print("✅ Model training completed successfully!")
            return True
        else:
            print("❌ Model training failed:")
            print(result.stderr)
            return False
    except FileNotFoundError:
        print("❌ Rasa not found. Please install Rasa first:")
        print("   pip install rasa")
        return False

def start_servers():
    """Start both Rasa server and action server"""
    print("🚀 Starting TIU Advisor Bot servers...")
    
    # Start action server in background
    print("📡 Starting action server on port 5055...")
    action_server = subprocess.Popen([
        "rasa", "run", "actions", "--port", "5055"
    ])
    
    # Wait a moment for action server to start
    time.sleep(3)
    
    # Start Rasa server
    print("🌐 Starting Rasa server on port 5005...")
    try:
        subprocess.run([
            "rasa", "run", "--port", "5005", "--cors", "*"
        ])
    except KeyboardInterrupt:
        print("\n🛑 Shutting down servers...")
        action_server.terminate()
        action_server.wait()
        print("✅ Servers stopped.")

def main():
    print("🎓 TIU Advisor Bot - Enhanced Rasa Version")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        sys.exit(1)
    
    # Train model
    if not train_model():
        sys.exit(1)
    
    # Start servers
    start_servers()

if __name__ == "__main__":
    main() 