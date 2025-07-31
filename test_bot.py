#!/usr/bin/env python3
"""
Test script for the TIU Advisor Rasa bot
"""

import requests
import json
import time

def test_bot():
    """Test the bot with various queries"""
    
    # Wait for servers to start
    print("⏳ Waiting for servers to start...")
    time.sleep(5)
    
    # Test cases
    test_cases = [
        {
            "message": "Hello",
            "expected_intent": "greet"
        },
        {
            "message": "Tell me about Computer Engineering",
            "expected_intent": "ask_department_info"
        },
        {
            "message": "What can I become after studying Law?",
            "expected_intent": "ask_career_outcomes"
        },
        {
            "message": "I like technology and programming, which department should I choose?",
            "expected_intent": "ask_personality_match"
        },
        {
            "message": "Compare Computer Engineering and Computer Education",
            "expected_intent": "ask_department_comparison"
        },
        {
            "message": "What are the requirements for Pharmacy?",
            "expected_intent": "ask_requirements"
        },
        {
            "message": "Goodbye",
            "expected_intent": "goodbye"
        }
    ]
    
    print("🧪 Testing TIU Advisor Bot...")
    print("=" * 50)
    
    for i, test_case in enumerate(test_cases, 1):
        print(f"\n📝 Test {i}: {test_case['message']}")
        
        try:
            response = requests.post(
                "http://localhost:5005/webhooks/rest/webhook",
                json={
                    "sender": f"test_user_{i}",
                    "message": test_case['message']
                },
                timeout=10
            )
            
            if response.status_code == 200:
                data = response.json()
                if data:
                    print(f"✅ Response: {data[0].get('text', 'No text')[:100]}...")
                else:
                    print("⚠️ No response received")
            else:
                print(f"❌ Error: {response.status_code}")
                
        except requests.exceptions.RequestException as e:
            print(f"❌ Connection error: {e}")
        except Exception as e:
            print(f"❌ Error: {e}")
    
    print("\n🎉 Testing completed!")
    print("\n🌐 You can now test the bot via:")
    print("   - Web interface: Open static/rasa_chat.html in your browser")
    print("   - Direct API: http://localhost:5005/webhooks/rest/webhook")
    print("   - Rasa shell: rasa shell")

if __name__ == "__main__":
    test_bot() 