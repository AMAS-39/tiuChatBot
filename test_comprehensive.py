#!/usr/bin/env python3
"""
Comprehensive Test Script for TIU Bot
Tests all 25 departments and various question types
"""

import requests
import json
import time

# Test configuration
RASA_SERVER_URL = "http://localhost:5005/webhooks/rest/webhook"
ACTION_SERVER_URL = "http://localhost:5055/webhook"

def send_message(message, sender_id="test_user"):
    """Send a message to the Rasa server"""
    payload = {
        "message": message,
        "sender": sender_id
    }
    
    try:
        response = requests.post(RASA_SERVER_URL, json=payload)
        if response.status_code == 200:
            return response.json()
        else:
            return [{"text": f"Error: {response.status_code}"}]
    except Exception as e:
        return [{"text": f"Connection error: {str(e)}"}]

def test_departments():
    """Test all 25 departments"""
    departments = [
        "Law", "Pharmacy", "Dentistry", "Nursing", "Accounting",
        "Business and Management", "Entrepreneurship and Marketing", 
        "Finance and Banking", "International Relations and Diplomacy",
        "International Trade and Logistics", "English Language Teaching",
        "Mathematics Education", "Biology Education", "Physics Education",
        "Computer Education", "Information Technology", "Medical Analysis",
        "Computer Engineering", "Aviation Engineering", "Architectural Engineering",
        "Civil Engineering", "Interior Design Engineering", "Mechatronics Engineering",
        "Petroleum & Mining Engineering", "Surveying and Geomatics Engineering"
    ]
    
    question_types = [
        "Tell me about {dept}",
        "What can I become after studying {dept}?",
        "What courses will I study in {dept}?",
        "What are the requirements for {dept}?",
        "Where do {dept} students do internships?",
        "What facilities are available for {dept}?"
    ]
    
    results = {
        "total_tests": 0,
        "successful_tests": 0,
        "failed_tests": 0,
        "errors": []
    }
    
    print("🧪 Starting Comprehensive Department Tests...")
    print("=" * 60)
    
    for dept in departments:
        print(f"\n📚 Testing Department: {dept}")
        print("-" * 40)
        
        for question_type in question_types:
            question = question_type.format(dept=dept)
            results["total_tests"] += 1
            
            print(f"❓ Question: {question}")
            
            response = send_message(question)
            
            if response and len(response) > 0:
                bot_response = response[0].get("text", "No response")
                print(f"🤖 Response: {bot_response[:100]}...")
                
                # Check if response is meaningful (not error messages)
                error_indicators = [
                    "Sorry, I couldn't parse",
                    "Sorry, I couldn't find",
                    "Which department would you like to know about",
                    "I'm specifically designed to help"
                ]
                
                is_error = any(indicator in bot_response for indicator in error_indicators)
                
                if is_error:
                    results["failed_tests"] += 1
                    results["errors"].append({
                        "department": dept,
                        "question": question,
                        "response": bot_response
                    })
                    print("❌ FAILED")
                else:
                    results["successful_tests"] += 1
                    print("✅ SUCCESS")
            else:
                results["failed_tests"] += 1
                results["errors"].append({
                    "department": dept,
                    "question": question,
                    "response": "No response received"
                })
                print("❌ FAILED - No response")
            
            time.sleep(1)  # Avoid overwhelming the server
    
    return results

def test_special_cases():
    """Test special cases like IT variations and comparisons"""
    print("\n🔍 Testing Special Cases...")
    print("=" * 40)
    
    special_tests = [
        "Tell me about IT",
        "What is Information Technology like?",
        "What can I become after studying Computer Science?",
        "Compare Computer Engineering vs Computer Education",
        "What's the difference between Law and International Relations?",
        "I want to work in healthcare",
        "I love technology and programming",
        "I'm good at teaching and I like tech"
    ]
    
    for test in special_tests:
        print(f"❓ Question: {test}")
        response = send_message(test)
        
        if response and len(response) > 0:
            bot_response = response[0].get("text", "No response")
            print(f"🤖 Response: {bot_response[:100]}...")
        else:
            print("❌ No response")
        
        time.sleep(1)

def print_results(results):
    """Print test results"""
    print("\n" + "=" * 60)
    print("📊 TEST RESULTS SUMMARY")
    print("=" * 60)
    print(f"Total Tests: {results['total_tests']}")
    print(f"Successful: {results['successful_tests']}")
    print(f"Failed: {results['failed_tests']}")
    
    success_rate = (results['successful_tests'] / results['total_tests']) * 100 if results['total_tests'] > 0 else 0
    print(f"Success Rate: {success_rate:.1f}%")
    
    if results['errors']:
        print(f"\n❌ ERRORS ({len(results['errors'])}):")
        for error in results['errors'][:5]:  # Show first 5 errors
            print(f"  - {error['department']}: {error['question']}")
        if len(results['errors']) > 5:
            print(f"  ... and {len(results['errors']) - 5} more errors")

def main():
    """Main test function"""
    print("🚀 TIU Bot Comprehensive Test Suite")
    print("=" * 60)
    
    # Wait for servers to be ready
    print("⏳ Waiting for servers to be ready...")
    time.sleep(5)
    
    # Test all departments
    results = test_departments()
    
    # Test special cases
    test_special_cases()
    
    # Print results
    print_results(results)
    
    # Save results to file
    with open("test_results_comprehensive.json", "w") as f:
        json.dump(results, f, indent=2)
    
    print(f"\n💾 Results saved to test_results_comprehensive.json")
    
    if results['successful_tests'] / results['total_tests'] >= 0.8:
        print("🎉 BOT IS WORKING WELL! (80%+ success rate)")
    else:
        print("⚠️  BOT NEEDS IMPROVEMENT (Below 80% success rate)")

if __name__ == "__main__":
    main() 