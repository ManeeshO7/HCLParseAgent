#!/usr/bin/env python3
"""
Simple script to run the ServiceNow webhook bridge locally
"""
import uvicorn
from bridge import app

if __name__ == "__main__":
    print("🚀 Starting ServiceNow Webhook Bridge...")
    print("📍 Webhook endpoint: http://localhost:8000/servicenow/webhook")
    print("🔍 Health check: http://localhost:8000/healthz")
    print("📝 Press Ctrl+C to stop")
    print("=" * 60)
    
    uvicorn.run(
        app,
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
