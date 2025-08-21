# ServiceNow Webhook Bridge Troubleshooting Guide

## Problem: "Not Found" Error

You're encountering a `{"detail":"Not Found"}` error when trying to forward ServiceNow change request data to the ADK system.

## Root Causes & Solutions

### 1. **ADK System Not Running**

**Symptoms:**
- `{"detail":"Not Found"}` error
- Connection timeouts
- ADK endpoints unreachable

**Solution:**
```bash
cd my-sample-agent
make install
make playground
```

This starts the ADK web interface on port 8501.

### 2. **Incorrect ADK Base URL**

**Check your environment variables:**
```bash
cd my-sample-agent
cat .env
```

**Expected .env file:**
```env
ADK_BASE_URL=http://localhost:8000
ADK_RUN_PATH=/run
ADK_APP_NAME=app
ADK_USER_ID=servicenow-webhook
ADK_SESSION_ID=cr-session
```

**If .env doesn't exist, create it:**
```bash
touch .env
# Add the above environment variables
```

### 3. **Port Conflicts**

**Check if ports are already in use:**
```bash
# Check port 8000
lsof -i :8000

# Check port 8501
lsof -i :8501
```

**If ports are busy, kill the processes or change ports in .env**

### 4. **Missing Dependencies**

**Install required packages:**
```bash
cd my-sample-agent
make install
```

**Install additional dependencies for the bridge:**
```bash
uv add fastapi uvicorn httpx python-dotenv
```

## Testing Steps

### Step 1: Test ADK System
```bash
cd my-sample-agent
make playground
```
- Open http://localhost:8501 in your browser
- Verify the ADK interface loads

### Step 2: Test Bridge Locally
```bash
cd my-sample-agent
python run_bridge.py
```
- Bridge should start on http://localhost:8000
- Test health endpoint: http://localhost:8000/healthz

### Step 3: Test Webhook Processing
```bash
cd my-sample-agent
python test_bridge.py
```
- This tests the webhook logic with sample data
- Identifies where the failure occurs

### Step 4: Test End-to-End
```bash
# In one terminal
cd my-sample-agent
make playground

# In another terminal
cd my-sample-agent
python run_bridge.py

# In a third terminal, test the webhook
curl -X POST http://localhost:8000/servicenow/webhook \
  -H "Content-Type: application/json" \
  -d '{
    "sys_id": "test123",
    "short_description": "Test Change",
    "description": "Test Description",
    "state": "New",
    "type": "normal"
  }'
```

## Common Issues & Fixes

### Issue: ModuleNotFoundError for 'bridge'
**Fix:** Run from the correct directory
```bash
cd my-sample-agent
python -m app.bridge
```

### Issue: ADK connection timeout
**Fix:** Ensure ADK is running first
```bash
make playground
# Wait for ADK to fully start, then run bridge
```

### Issue: Session creation fails
**Fix:** Check ADK session endpoints
```bash
curl http://localhost:8000/apps/app/users/servicenow-webhook/sessions
```

### Issue: Environment variables not loaded
**Fix:** Verify .env file location and format
```bash
cd my-sample-agent
ls -la .env
cat .env
```

## Debug Mode

**Enable verbose logging:**
```bash
export PYTHONPATH=.
export LOG_LEVEL=DEBUG
python run_bridge.py
```

**Check ADK logs:**
- Look at the terminal where you ran `make playground`
- Check for any error messages or connection issues

## Next Steps

1. **Verify ADK is running** on port 8501
2. **Create .env file** with correct configuration
3. **Test bridge locally** using the provided scripts
4. **Check logs** for specific error messages
5. **Verify network connectivity** between bridge and ADK

## Getting Help

If you're still experiencing issues:

1. Run `python test_bridge.py` and share the output
2. Check the ADK logs from `make playground`
3. Verify all environment variables are set correctly
4. Ensure no firewall or network restrictions are blocking localhost connections

## Expected Success Flow

1. ✅ ADK system starts on port 8501
2. ✅ Bridge starts on port 8000
3. ✅ Webhook receives ServiceNow data
4. ✅ Bridge creates/updates ADK session
5. ✅ Data is forwarded to ADK successfully
6. ✅ Response returned with event IDs
