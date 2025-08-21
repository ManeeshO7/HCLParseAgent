#!/usr/bin/env python3
"""
Test script for the ServiceNow webhook bridge
"""
import asyncio
import json
import httpx
from bridge import app, servicenow_webhook

# Sample ServiceNow change request data
SAMPLE_CHANGE_REQUEST = {
    "sys_id": "b4afeff347d3a290eed1565a516d4319",
    "short_description": "Configuring Firewall",
    "description": "Configure firewall to deny IPSec VPN traffic (UDP 500, ESP protocol) between HQ firewall (203.0.113.5) and remote office firewall (198.51.120.10)",
    "state": "-5",
    "state_display": "New",
    "type": "normal",
    "priority": "4",
    "priority_display": "4 - Low",
    "risk": "",
    "risk_display": "",
    "requested_by": "6816f79cc0a8016401c5a33be04be441",
    "requested_by_display": "System Administrator",
    "start_date": "",
    "end_date": "",
    "approval": "not requested",
    "approval_display": "Not Yet Requested",
    "sys_updated_by": "admin",
    "sys_updated_on": "2025-08-20 19:00:37",
    "table": "change_request"
}

async def test_webhook():
    """Test the webhook endpoint with sample data"""
    print("Testing ServiceNow webhook bridge...")
    
    # Create a mock request object
    class MockRequest:
        def __init__(self, data):
            self.data = data
        
        async def json(self):
            return self.data
        
        async def form(self):
            return {}
    
    mock_request = MockRequest(SAMPLE_CHANGE_REQUEST)
    
    try:
        # Call the webhook function directly
        response = await servicenow_webhook(mock_request)
        print("✅ Webhook processed successfully!")
        print(f"Response: {response.body.decode() if hasattr(response, 'body') else response}")
    except Exception as e:
        print(f"❌ Webhook failed: {e}")
        print(f"Error type: {type(e).__name__}")

async def test_adk_connection():
    """Test connection to ADK system"""
    import os
    from dotenv import load_dotenv
    
    load_dotenv()
    
    adk_base_url = os.getenv("ADK_BASE_URL", "http://localhost:8000")
    adk_run_path = os.getenv("ADK_RUN_PATH", "/run")
    
    print(f"\nTesting ADK connection to: {adk_base_url}{adk_run_path}")
    
    try:
        async with httpx.AsyncClient(timeout=10) as client:
            # Test basic connectivity
            response = await client.get(f"{adk_base_url}/health")
            print(f"✅ ADK health check: {response.status_code}")
            
            # Test the run endpoint
            test_payload = {
                "app_name": "app",
                "user_id": "servicenow-webhook",
                "session_id": "test-session",
                "new_message": {"role": "user", "parts": [{"text": "Hello ADK!"}]},
                "streaming": False
            }
            
            response = await client.post(f"{adk_base_url}{adk_run_path}", json=test_payload)
            print(f"✅ ADK run endpoint: {response.status_code}")
            if response.status_code != 200:
                print(f"Response: {response.text[:500]}")
                
    except Exception as e:
        print(f"❌ ADK connection failed: {e}")

if __name__ == "__main__":
    print("ServiceNow Webhook Bridge Test")
    print("=" * 40)
    
    # Run tests
    asyncio.run(test_webhook())
    asyncio.run(test_adk_connection())
    
    print("\nTest completed!")
