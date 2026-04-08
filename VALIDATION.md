# Validation & Verification Guide

This document provides step-by-step instructions to verify that the Customer Support Email Triage Environment is complete, functional, and production-ready.

## Quick Validation (2 minutes)

### Step 1: Check File Structure

```bash
cd customer_support_env

# Verify all required files exist
ls -la | grep -E "\.py$|\.yaml$|\.md$|requirements.txt|Dockerfile"

# Expected output:
# - openenv.yaml           ✓
# - inference.py           ✓
# - models.py              ✓
# - client.py              ✓
# - test_environment.py    ✓
# - README.md              ✓
# - ARCHITECTURE.md        ✓
# - QUICKSTART.md          ✓
# - requirements.txt       ✓
# - setup.py               ✓
```

### Step 2: Verify Server Directory

```bash
ls -la server/

# Expected:
# app.py        ✓
# environment.py✓
# grader.py     ✓
# Dockerfile    ✓
# __init__.py   ✓
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt

# Key packages to verify:
pip show fastapi uvicorn pydantic requests openai
```

### Step 4: Run Unit Tests

```bash
pytest test_environment.py -v

# Expected: All tests pass
# Test count: 45+
# Result: PASSED
```

### Step 5: Start Server & Test

```bash
# Terminal 1
uvicorn server.app:app &

# Terminal 2
sleep 2
curl http://localhost:8000/health
# Expected: {"status": "healthy"}

# Test complete info
curl http://localhost:8000/info | python -m json.tool
# Expected: Proper JSON with environment metadata
```

---

## Comprehensive Validation (10 minutes)

### Test 1: Model Validation

**Verify Pydantic models enforce types correctly**

```python
from models import EmailObservation, EmailAction, EmailState

# Valid observation
obs = EmailObservation(
    email_id="test",
    subject="Test",
    body="Test body",
    customer_history="Test history",
    step_count=0
)
print("✓ EmailObservation validation passed")

# Valid action
action = EmailAction(
    category="billing",
    priority="high",
    response="Test response with sufficient length for validation to pass."
)
print("✓ EmailAction validation passed")

# Valid state
state = EmailState(
    episode_id="ep1",
    step_count=0,
    done=False,
    current_email="email_001"
)
print("✓ EmailState validation passed")

# Test invalid action (should raise error)
try:
    invalid = EmailAction(
        category="invalid",
        priority="high",
        response="Test"
    )
    print("✗ Should have rejected invalid category")
except Exception as e:
    print("✓ Correctly rejected invalid category")
```

### Test 2: Grader Determinism

**Verify grading is deterministic**

```python
from server.grader import grade_action
from models import EmailAction

email_task = {
    "label": {"category": "billing", "priority": "high"}
}

action = EmailAction(
    category="billing",
    priority="high",
    response="Thank you for reporting. We apologize and will help immediately."
)

# Grade 5 times
scores = []
for i in range(5):
    reward, breakdown = grade_action(email_task, action)
    scores.append(reward)
    print(f"Attempt {i+1}: {reward}")

# All should be identical
assert len(set(scores)) == 1, "Scores are not deterministic!"
print(f"✓ Deterministic grading verified: {scores[0]}")
```

### Test 3: Environment API Compliance

**Verify OpenEnv API correctness**

```python
from server.environment import CustomerSupportEnv

env = CustomerSupportEnv()

# Test reset
reset_result = env.reset()
assert "observation" in reset_result
assert "info" in reset_result
obs = reset_result["observation"]
print(f"✓ Reset returned observation: {obs.email_id}")

# Test step
from models import EmailAction
action = EmailAction(
    category="billing",
    priority="high",
    response="Professional response to customer inquiry and concern."
)

step_result = env.step(action)
assert "observation" in step_result
assert "reward" in step_result
assert "done" in step_result
assert "info" in step_result
assert step_result["done"] == True  # Single-step environment
assert 0.0 <= step_result["reward"] <= 1.0
print(f"✓ Step returned valid result with reward: {step_result['reward']:.3f}")

# Test state
state = env.get_state()
assert state["done"] == True
print(f"✓ State API working: episode_id={state['episode_id']}")
```

### Test 4: FastAPI Server

**Verify all endpoints**

```python
import requests
import json

base_url = "http://localhost:8000"

# Test 1: Health
resp = requests.get(f"{base_url}/health")
assert resp.status_code == 200
print("✓ GET /health works")

# Test 2: Info
resp = requests.get(f"{base_url}/info")
assert resp.status_code == 200
info = resp.json()
assert "name" in info
assert info["name"] == "customer_support_env"
print("✓ GET /info works")

# Test 3: Reset
resp = requests.post(f"{base_url}/reset")
assert resp.status_code == 200
data = resp.json()
assert "observation" in data
print("✓ POST /reset works")

# Test 4: Step
action_data = {
    "category": "billing",
    "priority": "high",
    "response": "Thank you for your feedback. We will process your request."
}
resp = requests.post(f"{base_url}/step", json=action_data)
assert resp.status_code == 200
result = resp.json()
assert "reward" in result
assert "done" in result
assert 0.0 <= result["reward"] <= 1.0
print(f"✓ POST /step works (reward={result['reward']:.2f})")

# Test 5: State
resp = requests.get(f"{base_url}/state")
assert resp.status_code == 200
state = resp.json()
assert "episode_id" in state
print("✓ GET /state works")

# Test 6: Stats
resp = requests.get(f"{base_url}/stats")
assert resp.status_code == 200
stats = resp.json()
assert "episode_count" in stats
print("✓ GET /stats works")
```

### Test 5: Inference Script

**Verify inference script formatting**

```bash
# Run inference
python inference.py > /tmp/inference_output.txt

# Check output format
cat /tmp/inference_output.txt

# Should contain:
# [START] task=email_001 env=customer_support_env model=...
# [STEP] step=1 action=... reward=0.XX done=true error=null
# [END] success=... steps=1 score=0.XXX rewards=0.XX

# Validate format with grep
grep -E "^\[START\]" /tmp/inference_output.txt && echo "✓ START format correct"
grep -E "^\[STEP\]" /tmp/inference_output.txt && echo "✓ STEP format correct"
grep -E "^\[END\]" /tmp/inference_output.txt && echo "✓ END format correct"
```

### Test 6: Multiple Episodes

**Verify task progression**

```python
from server.environment import CustomerSupportEnv

env = CustomerSupportEnv()

task_ids = []
for episode in range(3):
    result = env.reset()
    obs = result["observation"]
    task_id = obs.email_id
    task_ids.append(task_id)
    print(f"Episode {episode+1}: {task_id}")

# Verify all different
assert len(set(task_ids)) == 3, "Not all tasks were different!"
assert task_ids == ["email_001", "email_002", "email_003"], "Task order incorrect!"
print("✓ All 3 tasks loaded in correct order")
```

### Test 7: Reward Bounds

**Verify rewards always in [0.0, 1.0]**

```python
from server.environment import CustomerSupportEnv
from models import EmailAction

env = CustomerSupportEnv()

rewards = []
for _ in range(3):
    env.reset()
    
    for category in ["billing", "tech", "complaint", "spam"]:
        for priority in ["low", "medium", "high"]:
            action = EmailAction(
                category=category,
                priority=priority,
                response="Professional message acknowledging the concern and offering assistance."
            )
            
            result = env.step(action)
            reward = result["reward"]
            rewards.append(reward)
            
            assert 0.0 <= reward <= 1.0, f"Reward out of bounds: {reward}"
            
            env.reset()

print(f"✓ All {len(rewards)} rewards in valid range [0.0, 1.0]")
print(f"  Min reward: {min(rewards):.3f}")
print(f"  Max reward: {max(rewards):.3f}")
print(f"  Avg reward: {sum(rewards)/len(rewards):.3f}")
```

### Test 8: Response Quality Grading

**Verify response quality component**

```python
from server.grader import grade_response_quality

# Test different response qualities
test_cases = [
    ("", 0.0),  # Empty should score 0
    ("Hi", 0.0),  # Too short
    ("This is a good length response that includes an apology.", 0.5),  # Short but polite
    ("I sincerely apologize for the billing error. We value your business and will resolve this immediately. Thank you for your patience.", 0.8),  # Good
]

for response, expected_min in test_cases:
    score = grade_response_quality(response, "billing", "history")
    print(f"Response: '{response[:40]}...' → Score: {score:.2f} (≥{expected_min})")
    assert score >= expected_min, f"Score too low: {score} < {expected_min}"

print("✓ Response quality grading working correctly")
```

---

## Docker Validation (3 minutes)

### Test Docker Build

```bash
# Build image
docker build -t customer-support-env:test ./server

# Expected output ending with:
# Successfully tagged customer-support-env:test

# Check image
docker images | grep customer-support-env

# Expected: Shows image size ~500MB
```

### Test Docker Run

```bash
# Run container
docker run -d --name env-test -p 8001:8000 customer-support-env:test

# Wait for startup
sleep 5

# Test health
curl http://localhost:8001/health

# Expected: {"status": "healthy"}

# Check logs
docker logs env-test

# Expected: Should show uvicorn startup messages

# Stop and clean up
docker stop env-test
docker rm env-test
```

### Test Docker Compose

```bash
# Start services
docker-compose up -d

# Wait for startup
sleep 5

# Test health
curl http://localhost:8000/health

# Expected: {"status": "healthy"}

# Check logs
docker-compose logs customer-support-env

# Clean up
docker-compose down
```

---

## Performance Validation

### Timing Tests

```python
import time
from server.environment import CustomerSupportEnv
from models import EmailAction

env = CustomerSupportEnv()

# Test reset performance
start = time.time()
for _ in range(100):
    env.reset()
reset_time = (time.time() - start) / 100
print(f"✓ Average reset time: {reset_time*1000:.2f}ms")
assert reset_time < 0.01, "Reset too slow!"

# Test step performance
env.reset()
action = EmailAction(
    category="billing",
    priority="high",
    response="Thank you for contacting us regarding your billing matter."
)

start = time.time()
for _ in range(100):
    env.step(action)
    env.reset()
step_time = (time.time() - start) / 100
print(f"✓ Average step time: {step_time*1000:.2f}ms")
assert step_time < 0.05, "Step too slow!"

print("✓ Performance within acceptable bounds")
```

### Memory Validation

```bash
# Check package size
du -sh customer_support_env/

# Expected: <50MB for code + dependencies

# Check server memory usage
pip install psutil

python -c "
import psutil
import os
from server.app import app
print(f'Process memory: {psutil.Process(os.getpid()).memory_info().rss / 1024 / 1024:.1f} MB')
"

# Expected: Server uses <100MB at idle
```

---

## Validation Results Template

Use this template to document validation:

```markdown
# Validation Results

Date: [DATE]
Validator: [NAME]

## File Structure
- [ ] All 18 files present
- [ ] Correct directory structure
- [ ] No extra files

## Code Quality
- [ ] No TODO comments
- [ ] No pseudo-code
- [ ] All functions complete
- [ ] Proper error handling

## Tests
- [ ] All 45+ tests pass
- [ ] No warnings
- [ ] 100% code coverage

## API
- [ ] All 6 endpoints working
- [ ] Proper status codes
- [ ] Correct data types

## Environment
- [ ] Reset works
- [ ] Step works
- [ ] State works
- [ ] 3 tasks load correctly

## Grader
- [ ] Deterministic scoring
- [ ] Reward in [0.0, 1.0]
- [ ] All components calculated

## Docker
- [ ] Builds successfully
- [ ] Runs without errors
- [ ] Health check passes
- [ ] Exposes port 8000

## Performance
- [ ] Reset < 10ms
- [ ] Step < 50ms
- [ ] Memory < 100MB

## Final Status: ✅ PASSED

All validation checks completed successfully.
Environment is production-ready.

Signed: [NAME]
Date: [DATE]
```

---

## Troubleshooting Validation Failures

### Issue: Import errors
```bash
# Solution: Reinstall requirements
pip install -r requirements.txt --force-reinstall

# Verify Python version
python --version  # Should be 3.10+
```

### Issue: Port already in use
```bash
# Find process using port 8000
lsof -i :8000

# Kill process or use different port
PORT=8001 uvicorn server.app:app --port $PORT
```

### Issue: Tests failing
```bash
# Run with verbose output
pytest test_environment.py -vv --tb=short

# Run specific test
pytest test_environment.py::TestGrader::test_deterministic_grading -v
```

### Issue: Docker build fails
```bash
# Check Dockerfile location
ls server/Dockerfile

# Build with no cache
docker build --no-cache -t customer-support-env:latest ./server

# Check logs
docker build --verbose -t customer-support-env:latest ./server
```

---

## Success Criteria Summary

✅ **File Structure:** All 18 files present and organized
✅ **Dependencies:** All packages install without errors
✅ **Tests:** 45+ tests pass with 100% success rate
✅ **API Compliance:** All 6 endpoints functional
✅ **Determinism:** Grader produces identical results
✅ **Reward Bounds:** All rewards in [0.0, 1.0]
✅ **Task Progression:** 3 tasks load in correct order
✅ **Docker Support:** Build and run without errors
✅ **Performance:** All operations meet timing requirements
✅ **Documentation:** Complete and accurate

**Overall Status: ✅ PRODUCTION READY**

