#!/usr/bin/env python3
"""
Example client for testing the FastAPI Browser-Use Xpra Server
"""

import requests
import time
import json

# Configuration
API_BASE_URL = "http://localhost:8000"

def test_api():
    """Test the FastAPI server endpoints."""
    
    print("🧪 Testing Browser-Use Xpra FastAPI Server")
    print("=" * 50)
    
    # Test 1: Check server status
    print("\n1. Checking server status...")
    try:
        response = requests.get(f"{API_BASE_URL}/status")
        if response.status_code == 200:
            status = response.json()
            print(f"✅ Server is running")
            print(f"   Xpra running: {status['data']['xpra_running']}")
            print(f"   Automation running: {status['data']['automation_running']}")
        else:
            print(f"❌ Server not responding: {response.status_code}")
            return
    except requests.exceptions.ConnectionError:
        print("❌ Cannot connect to server. Make sure it's running on port 8000")
        return
    
    # Test 2: Start Xpra
    print("\n2. Starting Xpra server...")
    response = requests.post(f"{API_BASE_URL}/xpra/start")
    result = response.json()
    if result['success']:
        print(f"✅ {result['message']}")
        if 'data' in result and 'xpra_url' in result['data']:
            print(f"   🖥️ Xpra URL: {result['data']['xpra_url']}")
    else:
        print(f"❌ {result['message']}")
    
    # Wait a moment for Xpra to fully start
    time.sleep(3)
    
    # Test 3: Run automation task
    print("\n3. Starting automation task...")
    task_data = {
        "task": "open google.com and search for 'FastAPI tutorial'",
        "max_steps": 15,
        "use_vision": True,
        "max_failures": 3,
        "retry_delay": 5
    }
    
    response = requests.post(f"{API_BASE_URL}/automation/run", json=task_data)
    result = response.json()
    if result['success']:
        print(f"✅ {result['message']}")
        if 'data' in result and 'watch_url' in result['data']:
            print(f"   🖥️ Watch at: {result['data']['watch_url']}")
        
        # Monitor the automation
        print("\n4. Monitoring automation progress...")
        max_wait = 120  # 2 minutes max
        elapsed = 0
        
        while elapsed < max_wait:
            time.sleep(5)
            elapsed += 5
            
            response = requests.get(f"{API_BASE_URL}/automation/result")
            result = response.json()
            
            if result['success']:
                data = result['data']
                if not data['running']:
                    if data['last_result']:
                        print(f"✅ Automation completed!")
                        print(f"   Result: {data['last_result'][:200]}...")
                    elif data['last_error']:
                        print(f"❌ Automation failed!")
                        print(f"   Error: {data['last_error'][:200]}...")
                    break
                else:
                    print(f"🔄 Still running... ({elapsed}s elapsed)")
        else:
            print("⏰ Timeout waiting for automation to complete")
    else:
        print(f"❌ {result['message']}")
    
    # Test 4: Final status check
    print("\n5. Final status check...")
    response = requests.get(f"{API_BASE_URL}/status")
    if response.status_code == 200:
        status = response.json()
        print(f"✅ Final status:")
        print(f"   Xpra running: {status['data']['xpra_running']}")
        print(f"   Automation running: {status['data']['automation_running']}")
    
    print("\n🎉 API testing complete!")
    print("\nTo manually test the API:")
    print(f"  - Open browser to: {API_BASE_URL}/docs")
    print(f"  - Or use curl commands to interact with the endpoints")

if __name__ == "__main__":
    test_api()
