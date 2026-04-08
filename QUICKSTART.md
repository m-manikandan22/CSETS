# Quick Start Guide

Get the Customer Support Email Triage Environment running in 5 minutes.

## Option 1: Local Setup (Fastest)

```bash
# 1. Install Python dependencies
pip install -r requirements.txt

# 2. Terminal 1 - Start the server
uvicorn server.app:app --host 0.0.0.0 --port 8000 --reload

# 3. Terminal 2 - Run inference
python inference.py
```

**Expected output:**
```
[START] task=email_001 env=customer_support_env model=llama2
[STEP] step=1 action={...} reward=0.82 done=true error=null
[END] success=true steps=1 score=0.820 rewards=0.82
```

## Option 2: Docker Setup

```bash
# 1. Build image
docker build -t customer-support-env:latest ./server

# 2. Run container
docker run -d -p 8000:8000 --name env customer-support-env:latest

# 3. Verify health
curl http://localhost:8000/health

# 4. Run inference (from project root)
python inference.py
```

## Option 3: Using the Client Library

```python
from client import EnvironmentClient
from models import EmailAction

# Connect to server
client = EnvironmentClient("http://localhost:8000")

# Reset and get observation
reset_result = client.reset()
obs = reset_result["observation"]

print(f"Email: {obs['subject']}")
print(f"Body: {obs['body'][:100]}...")

# Take action
action = EmailAction(
    category="billing",
    priority="high",
    response="I sincerely apologize and will resolve this immediately."
)

result = client.step(action)
print(f"Reward: {result['reward']:.2f}")
print(f"Done: {result['done']}")

client.close()
```

## Testing

```bash
# Run all tests
pytest test_environment.py -v

# Run specific test
pytest test_environment.py::TestGrader::test_deterministic_grading -v

# Run with coverage
pytest test_environment.py --cov=server --cov-report=html
```

## Troubleshooting

**Q: Port 8000 already in use?**
```bash
# Use different port
uvicorn server.app:app --port 8001
```

**Q: Getting import errors?**
```bash
# Ensure virtual environment is active
source venv/bin/activate  # Unix/Mac
venv\Scripts\activate     # Windows

# Reinstall
pip install -r requirements.txt --force-reinstall
```

**Q: Want to use a local LLM (Ollama)?**
```bash
# Install Ollama from https://ollama.ai
# Pull a model: ollama pull llama2
# Run Ollama: ollama serve

# Then run inference with:
export API_BASE_URL=http://localhost:11434/v1
export MODEL_NAME=llama2
python inference.py
```

## Key Files

- `models.py`: Pydantic data models (EmailObservation, EmailAction, EmailState)
- `server/environment.py`: Core environment logic
- `server/grader.py`: Deterministic reward grading
- `server/app.py`: FastAPI server
- `client.py`: Python client for easy interaction
- `inference.py`: Example inference script
- `openenv.yaml`: Environment specification

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/health` | GET | Server health check |
| `/info` | GET | Environment information |
| `/reset` | POST | Start new episode |
| `/step` | POST | Execute action |
| `/state` | GET | Current state |

## Quick Test

```bash
# Terminal 1
uvicorn server.app:app &

# Test endpoints
curl http://localhost:8000/health
curl -X POST http://localhost:8000/reset
```

That's it! You now have a fully functional OpenEnv environment.

For detailed documentation, see [README.md](README.md).
