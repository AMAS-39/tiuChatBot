#!/usr/bin/env python3
"""
Quick Start Script for TIU Bot
Trains the model and starts servers with comprehensive error handling
"""

import subprocess
import time
import sys
import os
import requests
import json

def run_command(command, description, timeout=300):
    """Run a command with error handling"""
    print(f"\n🔄 {description}")
    print(f"Command: {command}")
    print("-" * 50)
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            capture_output=True,
            text=True,
            timeout=timeout
        )
        
        if result.returncode == 0:
            print(f"✅ {description} completed successfully")
            return True
        else:
            print(f"❌ {description} failed")
            print(f"Error: {result.stderr}")
            return False
            
    except subprocess.TimeoutExpired:
        print(f"⏰ {description} timed out after {timeout} seconds")
        return False
    except Exception as e:
        print(f"💥 {description} failed with exception: {str(e)}")
        return False

def check_dependencies():
    """Check if all required dependencies are installed"""
    print("🔍 Checking dependencies...")
    
    required_packages = [
        "rasa",
        "sentence-transformers",
        "faiss-cpu",
        "requests"
    ]
    
    missing_packages = []
    
    for package in required_packages:
        try:
            __import__(package.replace("-", "_"))
            print(f"✅ {package}")
        except ImportError:
            print(f"❌ {package} - MISSING")
            missing_packages.append(package)
    
    if missing_packages:
        print(f"\n⚠️  Missing packages: {', '.join(missing_packages)}")
        print("Run: pip install -r requirements.txt")
        return False
    
    print("✅ All dependencies are installed")
    return True

def train_model():
    """Train the Rasa model"""
    return run_command("rasa train", "Training Rasa model", timeout=600)

def start_servers():
    """Start Rasa server and action server"""
    print("\n🚀 Starting servers...")
    
    # Start action server in background
    action_server = subprocess.Popen(
        "rasa run actions",
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    print("✅ Action server started")
    
    # Wait a moment for action server to initialize
    time.sleep(3)
    
    # Start Rasa server in background
    rasa_server = subprocess.Popen(
        "rasa run --enable-api --cors '*' --port 5005",
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE
    )
    
    print("✅ Rasa server started")
    
    # Wait for servers to be ready
    print("⏳ Waiting for servers to be ready...")
    time.sleep(10)
    
    return action_server, rasa_server

def test_connection():
    """Test if the bot is responding"""
    print("\n🧪 Testing bot connection...")
    
    try:
        response = requests.post(
            "http://localhost:5005/webhooks/rest/webhook",
            json={"message": "hello", "sender": "test"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                print("✅ Bot is responding correctly")
                print(f"Response: {data[0].get('text', 'No text')}")
                return True
            else:
                print("❌ Bot responded but no message")
                return False
        else:
            print(f"❌ Bot server error: {response.status_code}")
            return False
            
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to bot server")
        return False
    except Exception as e:
        print(f"❌ Connection test failed: {str(e)}")
        return False

def open_web_interface():
    """Open the web interface"""
    print("\n🌐 Opening web interface...")
    
    try:
        import webbrowser
        webbrowser.open("http://localhost:5005/")
        print("✅ Web interface opened in browser")
    except Exception as e:
        print(f"⚠️  Could not open browser automatically: {str(e)}")
        print("🌐 Manual: Open http://localhost:5005/ in your browser")

def main():
    """Main function"""
    print("🚀 TIU Bot Quick Start")
    print("=" * 50)
    
    # Check dependencies
    if not check_dependencies():
        print("\n❌ Please install missing dependencies first")
        sys.exit(1)
    
    # Train model
    if not train_model():
        print("\n❌ Model training failed")
        sys.exit(1)
    
    # Start servers
    action_server, rasa_server = start_servers()
    
    # Test connection
    if not test_connection():
        print("\n❌ Bot is not responding correctly")
        print("Check server logs for errors")
        sys.exit(1)
    
    # Open web interface
    open_web_interface()
    
    print("\n🎉 TIU Bot is ready!")
    print("=" * 50)
    print("📱 Web Interface: http://localhost:5005/")
    print("🤖 API Endpoint: http://localhost:5005/webhooks/rest/webhook")
    print("⚙️  Action Server: http://localhost:5055/webhook")
    print("\n💡 Press Ctrl+C to stop the servers")
    
    try:
        # Keep servers running
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        print("\n🛑 Stopping servers...")
        action_server.terminate()
        rasa_server.terminate()
        print("✅ Servers stopped")

if __name__ == "__main__":
    main() 