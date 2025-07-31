#!/usr/bin/env python3
"""
Simple test to check if the bot is working
"""

import requests
import time

def test_bot():
    """Test if the bot is responding"""
    print("🧪 Testing bot connection...")
    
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

def test_department():
    """Test a specific department"""
    print("\n📚 Testing department query...")
    
    try:
        response = requests.post(
            "http://localhost:5005/webhooks/rest/webhook",
            json={"message": "Tell me about Computer Engineering", "sender": "test"},
            timeout=10
        )
        
        if response.status_code == 200:
            data = response.json()
            if data and len(data) > 0:
                bot_response = data[0].get('text', 'No text')
                print("✅ Department query successful")
                print(f"Response: {bot_response[:200]}...")
                return True
            else:
                print("❌ No response to department query")
                return False
        else:
            print(f"❌ Department query failed: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"❌ Department test failed: {str(e)}")
        return False

if __name__ == "__main__":
    print("🚀 Simple Bot Test")
    print("=" * 30)
    
    # Wait for servers to be ready
    print("⏳ Waiting for servers to be ready...")
    time.sleep(5)
    
    # Test basic connection
    if test_bot():
        # Test department query
        test_department()
    else:
        print("❌ Bot is not responding. Check if servers are running.")
        print("💡 Try running: rasa run actions --port 5055")
        print("💡 And: rasa run --enable-api --cors '*' --port 5005") 