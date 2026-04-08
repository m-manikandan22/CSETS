# Docker Local Testing Guide

## Prerequisites

**Ensure Docker Desktop is running:**
```bash
docker --version
# Should output: Docker version 29.x or higher
```

---

## Step 1: Build the Docker Image

```bash
# Navigate to repo root
cd customer_support_env

# Build the image (tagged for HF submission)
docker build -t customer-env .
```

**Expected output:**
```
[+] Building 120.5s (10/10) FINISHED
 => [internal] load build context
 => [1/6] FROM python:3.10-slim
 => [2/6] WORKDIR /app
 => [3/6] COPY requirements.txt .
 => [4/6] RUN pip install --no-cache-dir -r requirements.txt
 => [5/6] COPY . .
 => [6/6] EXPOSE 8000 / CMD uvicorn...
 => exporting to image
 => => naming to docker.io/library/customer-env:latest

Successfully built abc123def456
```

**If build fails:**

| Error | Fix |
|-------|-----|
| `No such file or directory: requirements.txt` | Ensure you're in `customer_support_env` root |
| `Package not found` | Requirements may be outdated; check Python 3.10 compatibility |
| `Permission denied` | Try: `sudo docker build -t customer-env .` |

---

## Step 2: Run the Container

```bash
# Start container in foreground (shows logs)
docker run -p 8000:8000 customer-env
```

**Expected output:**
```
INFO:     Started server process [1]
INFO:     Waiting for application startup.
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000 (Press CTRL+C to quit)
```

**If container starts but seems hung:**
- Give it 5-10 seconds (dependencies loading)
- If still stuck, stop with `CTRL+C`

---

## Step 3: Test the Endpoints (New Terminal)

### Test 3a: Health Check
```bash
curl http://localhost:8000/health
```

**Expected:**
```json
{"status": "healthy"}
```

### Test 3b: Reset Endpoint
```bash
curl -X POST http://localhost:8000/reset \
  -H "Content-Type: application/json"
```

**Expected:** HTTP 200 + valid observation JSON
```json
{
  "observation": {
    "email_id": "email_001",
    "subject": "...",
    "body": "...",
    ...
  },
  "info": {...}
}
```

### Test 3c: Step Endpoint
```bash
curl -X POST http://localhost:8000/step \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "classify",
    "content": "billing"
  }'
```

**Expected:** HTTP 200 + response with reward
```json
{
  "observation": {...},
  "reward": 0.30,
  "done": false,
  "info": {...}
}
```

### Test 3d: Info Endpoint
```bash
curl http://localhost:8000/info
```

**Expected:** Environment metadata

---

## Step 4: Run Inference Script

In another terminal:
```bash
# Test inference against running container
python inference.py
```

**Expected output (formatted correctly):**
```
[START] task=email_001 env=customer_support_env model=llama2
[STEP] step=1 action=classify:billing reward=0.30 done=false error=null
[STEP] step=2 action=prioritize:high reward=0.20 done=false error=null
[STEP] step=3 action=decide_strategy:offer_refund reward=0.20 done=false error=null
[STEP] step=4 action=respond:I sincerely apologize... reward=0.13 done=true error=null
[END] success=false steps=4 score=0.334 rewards=0.30,0.20,0.20,0.13
```

---

## Step 5: Cleanup

### Stop running container
```bash
# Press CTRL+C in the container terminal, or in another terminal:
docker stop $(docker ps -q --filter ancestor=customer-env)
```

### List built images
```bash
docker images | grep customer-env
# Output: customer-env    latest    abc123def456    1 minute ago    950MB
```

### Remove image (if needed)
```bash
docker rmi customer-env
```

### Clean up dangling layers
```bash
docker system prune
```

---

## Full Integration Test Script

Save as `test_docker.sh`:

```bash
#!/bin/bash
set -e

echo "=== Docker Integration Test ==="
echo

# 1. Build
echo "[1/5] Building image..."
docker build -t customer-env . > /dev/null 2>&1
echo "  ✓ Build successful"

# 2. Start container
echo "[2/5] Starting container..."
docker run -d -p 8000:8000 --name test-env customer-env > /dev/null
sleep 5
echo "  ✓ Container started"

# 3. Test health
echo "[3/5] Testing /health endpoint..."
HEALTH=$(curl -s http://localhost:8000/health)
if [[ $HEALTH == *"healthy"* ]]; then
  echo "  ✓ Health check passed"
else
  echo "  ✗ Health check failed: $HEALTH"
  docker stop test-env
  exit 1
fi

# 4. Test reset
echo "[4/5] Testing /reset endpoint..."
RESET=$(curl -s -X POST http://localhost:8000/reset)
if [[ $RESET == *"email_id"* ]]; then
  echo "  ✓ Reset endpoint passed"
else
  echo "  ✗ Reset endpoint failed"
  docker stop test-env
  exit 1
fi

# 5. Test step
echo "[5/5] Testing /step endpoint..."
STEP=$(curl -s -X POST http://localhost:8000/step \
  -H "Content-Type: application/json" \
  -d '{"action_type":"classify","content":"billing"}')
if [[ $STEP == *"reward"* ]]; then
  echo "  ✓ Step endpoint passed"
else
  echo "  ✗ Step endpoint failed"
  docker stop test-env
  exit 1
fi

# Cleanup
docker stop test-env > /dev/null
docker rm test-env > /dev/null

echo
echo "=== All Tests Passed ==="
echo "Ready for HF Space deployment"
```

**Run it:**
```bash
chmod +x test_docker.sh
./test_docker.sh
```

---

## Docker Commands Reference

| Command | Purpose |
|---------|---------|
| `docker build -t NAME .` | Build image from Dockerfile |
| `docker run -p 8000:8000 IMAGE` | Run container with port mapping |
| `docker run -d ...` | Run in detached mode (background) |
| `docker ps` | List running containers |
| `docker logs CONTAINER` | View container logs |
| `docker stop CONTAINER` | Stop running container |
| `docker rm CONTAINER` | Remove stopped container |
| `docker images` | List built images |
| `docker rmi IMAGE` | Remove image |

---

## Verification Checklist

Before proceeding to HF Space:

- [ ] `docker build` completes successfully
- [ ] `docker run` starts without errors
- [ ] Container logs show "Application startup complete"
- [ ] `/health` returns `{"status":"healthy"}`
- [ ] `/reset` returns HTTP 200 + valid JSON
- [ ] `/step` returns HTTP 200 + reward field
- [ ] `inference.py` runs against container
- [ ] Output formatting is correct (2 decimals for rewards, 3 for score)

✓ **If all pass, ready for HF deployment**

---

## Performance Notes

**Expected container startup:** 3-5 seconds
**Expected /reset latency:** <500ms
**Expected /step latency:** <500ms
**Container memory usage:** ~300-500MB

---

## Troubleshooting

### Container exits immediately
**Check logs:**
```bash
docker run customer-env
# See error output before exit
```

**Common cause:** Syntax error in Python
- Fix error in source
- Rebuild: `docker build -t customer-env .`

### Permission denied
```bash
sudo docker build -t customer-env .
sudo docker run -p 8000:8000 customer-env
```

### Port already in use
```bash
# Use different port
docker run -p 8001:8000 customer-env

# Then test on 8001
curl http://localhost:8001/health
```

### Need to inspect running container
```bash
docker exec -it $(docker ps -q) /bin/bash
# Now inside container shell
cd /app
ls
```

---

## Next: HF Space Deployment

Once Docker local testing passes, follow [HF_SPACE_DEPLOYMENT.md](HF_SPACE_DEPLOYMENT.md) to deploy to Hugging Face Spaces.

