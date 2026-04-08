# Hugging Face Space Deployment Guide

## Overview
This guide walks you through deploying the Customer Support Environment to Hugging Face Spaces for live evaluation by judges.

**Time to complete:** ~15 minutes setup + 5-10 minutes build time

---

## Step 1: Prepare Your Repository

### Option A: Push to GitHub (Recommended)
```bash
# Initialize git (if not already done)
git init
git add .
git commit -m "Customer Support Environment - Submission"
git remote add origin https://github.com/YOUR_USERNAME/customer-support-env.git
git push -u origin main
```

### Option B: Manual Upload
You'll upload files directly in Hugging Face (Step 3)

---

## Step 2: Create Hugging Face Space

**Go to:** https://huggingface.co/spaces/create

**Fill in form:**
- **Space name:** `customer-support-env` (or `customer-support-evaluation`)
- **License:** MIT
- **Visibility:** PUBLIC (judges must access it)
- **Space SDK:** Docker
- **Dockerfile:** Custom

**Click:** "Create Space"

---

## Step 3: Upload Your Code

### If you chose GitHub (Option A):
```bash
# In your repo root
ls -la
# Should show: models.py, inference.py, openenv.yaml, Dockerfile, requirements.txt, server/, etc.

# Create .gitignore to exclude cache
cat > .gitignore <<EOF
__pycache__/
*.pyc
*.pyo
.env
.pytest_cache/
*.egg-info/
dist/
build/
EOF

git add .gitignore
git commit -m "Add .gitignore"
git push
```

**In HF Space:**
- Go to Files tab
- Click "Clone from URL"
- Paste: `https://github.com/YOUR_USERNAME/customer-support-env.git`
- Wait for upload

### If you chose Manual Upload (Option B):

**Create this file structure in HF Space:**

```
customer-support-env/
├── Dockerfile
├── requirements.txt
├── openenv.yaml
├── models.py
├── inference.py
├── README.md
└── server/
    ├── __init__.py
    ├── app.py
    ├── environment.py
    ├── grader.py
    └── Dockerfile (you can delete this one, use root)
```

**Upload via Web Browser:**
- Go to HF Space > Files
- Upload each file
- Create folders as needed (click "+ Add folder")

---

## Step 4: Verify Dockerfile

**The Space should auto-detect** `Dockerfile` in root.

**Expected Dockerfile content:**
```dockerfile
FROM python:3.10-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
EXPOSE 8000
CMD ["uvicorn", "server.app:app", "--host", "0.0.0.0", "--port", "8000"]
```

**Status:** Check in Space > Settings > Docker tab

---

## Step 5: Wait for Build

**Estimated time:** 5-10 minutes

**Monitor build:**
- Go to Space > "Build logs"
- Watch for:
  - `✓ Successfully built image`
  - `Container starting...`
  - `Application startup complete`

**Common issues:**
- Missing `requirements.txt` → Upload it
- Syntax error in Python → Fix and recommit
- Timeout > 15min → File an issue with HF support

---

## Step 6: Test Live Endpoint

Once build completes, your Space URL will be:
```
https://YOUR_USERNAME-customer-support-env.hf.space
```

**Test the reset endpoint:**
```bash
curl -X POST https://YOUR_USERNAME-customer-support-env.hf.space/reset \
  -H "Content-Type: application/json" \
  -v
```

**Expected response:**
```
HTTP/1.1 200 OK
Content-Type: application/json

{
  "observation": {
    "email_id": "email_001",
    "subject": "Refund request - duplicate charge",
    "body": "...",
    "customer_history": "...",
    "step_count": 0,
    "workflow_step": "classification",
    "available_actions": ["classify", "use_tool"],
    "available_tools": ["lookup_customer", "search_history", "check_policy"],
    "previous_decisions": {...},
    "customer_sentiment": "neutral",
    "urgency_indicators": ["refund", "immediately"]
  },
  "info": {...}
}
```

**If you get 502 Bad Gateway:**
- Check build logs
- Wait additional 2-3 minutes for container startup
- Refresh the page

---

## Step 7: Test Step Endpoint

```bash
curl -X POST https://YOUR_USERNAME-customer-support-env.hf.space/step \
  -H "Content-Type: application/json" \
  -d '{
    "action_type": "classify",
    "content": "billing"
  }' \
  -v
```

**Expected:** HTTP 200 with reward and observation

---

## Step 8: Create README for Judges

Create `README.md` in your Space:

```markdown
# Customer Support Email Triage Environment

## Overview
Multi-step reinforcement learning environment for customer support email classification and response generation.

## Features
- **5-step workflow:** Classification → Prioritization → Strategy → Response → Escalation
- **12+ diverse tasks** with varying difficulty
- **Deterministic evaluation** with hard decision mappings
- **Tool integration:** Customer lookup, history search, policy checks
- **Reward normalized** to [0, 1] range

## Quick Start

### Test the API
```bash
# Reset environment
curl -X POST https://your-space/reset

# Execute step
curl -X POST https://your-space/step \
  -H "Content-Type: application/json" \
  -d '{"action_type": "classify", "content": "billing"}'
```

### Specification
- **Environment Type:** Episodic, Multi-step
- **Max Steps:** 5
- **Reward Range:** [0.0, 1.0]
- **Deterministic:** Yes
- **Action Space:** EmailAction (action_type + content)
- **Observation Space:** EmailObservation (11 fields)

## Evaluation Tasks
1. Easy: Clear billing double-charge
2. Medium: Ambiguous technical issue
3. Hard: Angry enterprise customer
4+ Advanced scenarios: Mixed intents, VIP handling, repeated issues

## Scoring
- Classification accuracy: 30%
- Priority selection: 20%
- Strategy alignment: 20%
- Response quality: 20%
- Escalation correctness: 10%

## Repository
[Link to GitHub if applicable]

## Contact
[Your email/contact]
```

---

## Step 9: Verify Submission Requirements

**Checklist before sending to judges:**

- [ ] Space is PUBLIC (not private)
- [ ] /reset endpoint returns 200
- [ ] /reset returns valid observation JSON
- [ ] /step endpoint returns 200
- [ ] Determinism: same input → same output
- [ ] openenv.yaml present and valid
- [ ] README includes quick-start instructions
- [ ] No API errors in build logs
- [ ] Space URL is accessible from external network

---

## Step 10: Submit

**Send to evaluators:**
```
Environment: Customer Support Email Triage
Live URL: https://YOUR_USERNAME-customer-support-env.hf.space
GitHub (if public): https://github.com/YOUR_USERNAME/customer-support-env
Status: Ready for evaluation
```

---

## Troubleshooting

### Build Fails
**Error:** `ModuleNotFoundError: No module named 'xyz'`
**Fix:** Add to requirements.txt, push, rebuild

**Error:** `Dockerfile not found`
**Fix:** Ensure Dockerfile is in root of Space (not in subfolder)

### Endpoint Returns 500
**Error:** `Internal Server Error`
**Fix:** Check build logs for Python syntax errors
- May need to restart: Settings > Restart Space

### Endpoint Timeout
**Error:** `Connection timeout`
**Fix:** Space container may still be starting
- Wait 2-3 more minutes
- Check Settings > Container > Status

### Cannot View Logs
**Fix:** Go to Space > Settings > Logs
- Ensure you're the Space owner

---

## After Deployment Success

1. **Test inference script against live endpoint:**
```python
import os
os.environ['ENV_URL'] = 'https://YOUR_USERNAME-customer-support-env.hf.space'
import inference
inference.run_inference()
```

2. **Screenshot successful output for records**

3. **Note the Space URL for final submission**

---

## Support
If build/deployment issues persist:
1. Check HF Spaces documentation: https://huggingface.co/docs/hub/spaces
2. Review Docker best practices
3. Test locally first: `docker build -t test . && docker run -p 8000:8000 test`

---

**Estimated Timeline:**
- GitHub push: 2 minutes
- Space creation: 1 minute
- File upload: 3-5 minutes
- Build: 7-10 minutes
- Testing: 3-5 minutes
- **Total: ~20-25 minutes**

**Good luck! 🚀**
