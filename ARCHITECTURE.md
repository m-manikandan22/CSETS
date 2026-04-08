# Architecture Documentation

## System Overview

The Customer Support Email Triage Environment is built as a production-ready OpenEnv-compliant reinforcement learning environment. It follows a modular, multi-layered architecture:

```
┌─────────────────────────────────────────────────────────────┐
│                    Inference Layer                           │
│  (inference.py - LLM integration & log output)              │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                    Client Layer                              │
│  (client.py - HTTP client for environment interaction)      │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                    API Layer                                 │
│  (server/app.py - FastAPI REST endpoints)                  │
├─────────────────────────────────────────────────────────────┤
│ /reset  /step  /state  /info  /health  /stats              │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                  Environment Layer                           │
│  (server/environment.py - Core RL environment logic)        │
├─────────────────────────────────────────────────────────────┤
│ • Reset mechanism (task loading)                            │
│ • Step function (action processing)                         │
│ • State management (episode tracking)                       │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   Grader Layer                               │
│  (server/grader.py - Deterministic reward computation)      │
├─────────────────────────────────────────────────────────────┤
│ • Category grading (0.4 weight)                             │
│ • Priority grading (0.3 weight)                             │
│ • Response quality (0.3 weight)                             │
└────────────────────┬────────────────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────────────────┐
│                   Model Layer                                │
│  (models.py - Pydantic type definitions)                    │
├─────────────────────────────────────────────────────────────┤
│ • EmailObservation (input)                                  │
│ • EmailAction (output)                                      │
│ • EmailState (internal state)                               │
│ • StepReturn (step result)                                  │
└─────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. Models Layer (`models.py`)

**Purpose:** Type safety and data validation using Pydantic

**Components:**

#### EmailObservation
- **Role:** Agent input at episode start
- **Fields:**
  - `email_id`: Unique identifier
  - `subject`: Email subject line
  - `body`: Email body (1-500 words)
  - `customer_history`: Customer context
  - `step_count`: Episode step counter
- **Validation:** All fields required, types enforced

#### EmailAction
- **Role:** Agent output / environment input
- **Fields:**
  - `category`: One of {billing, tech, complaint, spam}
  - `priority`: One of {low, medium, high}
  - `response`: String (20-1000 characters)
- **Enforcement:** Pydantic validates before grading

#### EmailState
- **Role:** Internal environment state tracking
- **Fields:**
  - `episode_id`: Unique per episode
  - `step_count`: Incremented on each step
  - `done`: Boolean completion flag
  - `current_email`: ID of active email
  - `total_reward`: Cumulative episode reward

#### StepReturn / ResetReturn
- **Role:** Standardized API response types
- **Benefits:** Type hints for all API consumers

### 2. Grader Layer (`server/grader.py`)

**Philosophy:** Deterministic, reproducible, multi-component scoring

**Key Functions:**

#### `grade_category()`
```
Input: predicted_category, ground_truth_category
Output: 1.0 (correct) or 0.0 (incorrect)
Properties: Binary, case-insensitive, deterministic
```

#### `grade_priority()`
```
Input: predicted_priority, ground_truth_priority
Output: 1.0 (correct) or 0.0 (incorrect)
Properties: Binary, case-insensitive, deterministic
```

#### `grade_response_quality()`
```
Input: response_text, category, customer_history
Output: Score between 0.0 and 1.0
Components:
  50% - Length appropriateness
    • < 20 words: scaled penalty
    • 30-150 words: full score
    • > 200 words: verbosity penalty
  30% - Politeness markers
    • Contains ("sorry", "apologize", ...): 1.0
    • Otherwise: 0.5
  20% - Category relevance
    • Category-specific keywords: 1.0
    • Missing context: 0.6-0.7
Properties: Continuous, deterministic, interpretable
```

#### `grade_action()` [MAIN]
```
Input: email_task, action
Output: (final_reward, score_breakdown_dict)

Computation:
  final_reward = 0.40 * category_score 
               + 0.30 * priority_score 
               + 0.30 * response_score

Guarantees:
  • Always deterministic
  • Always 3 decimal places precision
  • Always in [0.0, 1.0]
  • Breakdown includes all components
```

**Determinism Properties:**

1. **No randomness:** All operations are deterministic functions
2. **No floating-point issues:** Rounded to 3 decimal places
3. **Reproducibility:** Same action + email = same score always
4. **Auditability:** Score breakdown shows all components

### 3. Environment Layer (`server/environment.py`)

**Role:** Core RL environment implementing reset/step pattern

**Class: `CustomerSupportEnv`**

```python
class CustomerSupportEnv:
    def __init__(self):
        # Initialize task queue with 3 emails
        # Track episode count and current state
    
    def reset(self):
        # Returns: {observation, info}
        # Guarantees: Always returns next task
        # Side effect: Increments episode_count
    
    def step(self, action: EmailAction):
        # Returns: {observation, reward, done, info}
        # Guarantees: Always sets done=True (single-step)
        # Computation: Calls grader for reward
    
    def get_state(self):
        # Returns: Current environment state as dict
    
    def get_stats(self):
        # Returns: Episode counts and task queue status
```

**Task Queue:**

Initialized with 3 tasks (difficulty progression):

1. **Easy (email_001):** Clear billing issue
   - Unambiguous intent
   - Established customer
   - Expected reward: 0.80+

2. **Medium (email_002):** Technical issue
   - Requires interpretation
   - Priority judgment needed
   - Expected reward: 0.65-0.75

3. **Hard (email_003):** Complaint escalation
   - Emotional tone
   - High-value customer
   - Expected reward: 0.45-0.65

**Episode Structure:**

```
reset() → (observation, info, state)
   ↓
agent processes observation
   ↓
agent selects action
   ↓
step(action) → (observation, reward, done=True, info)
   ↓
episode ends
```

### 4. API Layer (`server/app.py`)

**Framework:** FastAPI (async Python web framework)

**Endpoints:**

| Route | Method | Role |
|-------|--------|------|
| `/health` | GET | Health check |
| `/info` | GET | Environment metadata |
| `/reset` | POST | Start new episode |
| `/step` | POST | Execute action |
| `/state` | GET | Current state |
| `/stats` | GET | Stats |

**Key Properties:**

- Async request handling
- CORS enabled (all origins)
- Automatic OpenAPI documentation
- Input validation via Pydantic
- Error handling with HTTP status codes

**Request/Response Example:**

```bash
POST /step
Content-Type: application/json

{
  "category": "billing",
  "priority": "high",
  "response": "Thank you for reporting this..."
}

Response (200):
{
  "observation": {...},
  "reward": 0.82,
  "done": true,
  "info": {...}
}
```

### 5. Client Layer (`client.py`)

**Purpose:** Convenient Python client for interacting with server

**Class: `EnvironmentClient`**

```python
class EnvironmentClient:
    def health_check() -> bool
    def get_info() -> Dict
    def reset() -> Dict  # Returns EmailObservation
    def step(action: EmailAction) -> Dict
    def get_state() -> Dict
    def get_stats() -> Dict
```

**Benefits:**

- Type hints for all operations
- Automatic JSON serialization/deserialization
- Connection pooling (requests.Session)
- Context manager support (`with` statement)

### 6. Inference Layer (`inference.py`)

**Purpose:** User-facing script demonstrating agent-environment interaction

**Features:**

1. **LLM Integration:**
   - Uses OpenAI Python client
   - Supports any OpenAI-compatible API
   - Graceful fallback if LLM unavailable

2. **Heuristic Fallback:**
   - Email content analysis
   - Keyword-based classification
   - Context-appropriate response generation

3. **Logging:**
   - Strict format compliance: `[START] ... [STEP] ... [END]`
   - 2-decimal reward precision
   - 3-decimal final score precision
   - Deterministic success threshold (score > 0.5)

**Output Format:**

```
[START] task=email_001 env=customer_support_env model=llama2
[STEP] step=1 action={...} reward=0.82 done=true error=null
[END] success=true steps=1 score=0.820 rewards=0.82
```

## Data Flow

### Complete Episode Walkthrough

```
1. RESET PHASE
   ├─ Client: POST /reset
   ├─ Server: env.reset()
   │  └─ Load task from queue (email_001.json)
   │  └─ Create EmailState (episode_1)
   │  └─ Return EmailObservation + metadata
   └─ Client receives observation

2. DECISION PHASE
   ├─ Agent analyzes observation
   │  ├─ Subject: "Refund request - duplicate charge"
   │  ├─ Body: "I was charged twice..."
   │  └─ History: "Premium subscriber..."
   └─ Agent generates action
      ├─ category: "billing" (classification)
      ├─ priority: "high" (prioritization)
      └─ response: "Thank you, I process..." (generation)

3. STEP PHASE
   ├─ Client: POST /step with action
   ├─ Server: env.step(action)
   │  ├─ Call grader.grade_action(task, action)
   │  │  ├─ grade_category("billing", "billing") = 1.0
   │  │  ├─ grade_priority("high", "high") = 1.0
   │  │  ├─ grade_response_quality(...) = 0.7
   │  │  └─ final = 0.40*1.0 + 0.30*1.0 + 0.30*0.7 = 0.82
   │  └─ Return reward=0.82, done=True
   └─ Client receives step result

4. LOGGING PHASE
   ├─ Inference script formats output
   ├─ Prints: [START] ... [STEP] ... [END]
   └─ Episode complete
```

## Deployment Architecture

### Single Server (Development)

```
┌────────────────────────────────────┐
│     Python Interpreter             │
├────────────────────────────────────┤
│  Fast API Server (1 process)       │
│  • Port 8000                       │
│  • Uvicorn ASGI                    │
│  • Single-threaded                 │
└────────────────────────────────────┘
```

### Docker Container (Production)

```
┌────────────────────────────────────┐
│     Docker Container               │
├────────────────────────────────────┤
│  Base: python:3.10-slim            │
│  • Fast API Server                 │
│  • Uvicorn (4 workers)             │
│  • Port 8000 exposed               │
│  • Health check enabled            │
└────────────────────────────────────┘
```

### Docker Compose (Multi-container)

```
┌────────────────────────────────────┐
│   docker-compose.yml               │
├────────────────────────────────────┤
│  Service: customer-support-env     │
│  • Build from Dockerfile           │
│  • Port mapping: 8000:8000         │
│  • Auto-restart                    │
│  • Health checks                   │
│  • Volume mounts                   │
└────────────────────────────────────┘
```

## Key Design Decisions

### 1. Single-Step Episodes

**Decision:** Each email = one complete episode

**Rationale:**
- Email triage is fundamentally task-complete after action
- No multi-step dependencies
- Simplifies episode termination logic
- Clear success/failure signals

### 2. Multi-Component Reward

**Decision:** 3 components (category, priority, response) with weighted combination

**Rationale:**
- Enables learning all aspects of the task
- Different weights reflect business importance
- Continuous reward facilitates gradient descent
- Partial credit for partial success

### 3. Deterministic Grading

**Decision:** No randomness in reward computation

**Rationale:**
- Reproducible training/evaluation
- Fair comparison between agents
- Easier debugging
- Verifiable correctness

### 4. FastAPI + Uvicorn

**Decision:** REST API architecture instead of in-process

**Rationale:**
- Language agnostic (any client can use)
- Horizontal scalability
- Easier deployment to cloud services
- Industry standard for ML services

### 5. Pydantic Models

**Decision:** Strict type validation on all I/O

**Rationale:**
- Catches agent programming errors early
- Self-documenting API
- Automatic serialization/deserialization
- IDE autocomplete support

## Performance Characteristics

### Time Complexity

| Operation | Complexity | Typical Time |
|-----------|-----------|--------------|
| reset() | O(1) | <1ms |
| step() | O(k) where k=response length | 1-3ms |
| grade_action() | O(k) | 1-2ms |
| Full episode | O(1) | 5-50ms |

### Space Complexity

| Component | Memory |
|-----------|--------|
| Environment state | ~1KB |
| Single episode | ~10KB |
| Server (idle) | ~50MB |
| Total footprint | <100MB |

### Scalability

- **Horizontal:** Can run multiple instances behind load balancer
- **Vertical:** CPU-bound (response quality computation)
- **Bottleneck:** LLM inference (external, not environment)

## Testing Strategy

### Unit Tests
- Model validation
- Component grading functions
- State management

### Integration Tests
- Full episodes
- Determinism of rewards
- Multiple episodes in sequence

### End-to-End Tests
- Client-server communication
- FastAPI routing
- Error handling

## Monitoring & Debugging

### Available Metrics

- Episode count
- Task queue status
- Current state
- Score breakdown per component

### Debug Logging

```python
# In grader
breakdown = {
    "category_score": 1.0,
    "priority_score": 1.0,
    "response_score": 0.7,
    "final_reward": 0.82,
    "weights": {...},
    "ground_truth_category": "billing",
    "predicted_category": "billing"
}
```

## Future Extensions

### Potential Enhancements

1. **Multi-turn Episodes:** Allow agent to ask clarifying questions
2. **Dynamic Rewards:** Adjust difficulty based on performance
3. **Custom Tasks:** API to inject new email tasks
4. **Knowledge Base:** Integration with company FAQ
5. **User Feedback:** Learning from actual support agent feedback
6. **Analytics:** Dashboard for tracking agent performance

### Backward Compatibility

Current design maintains API compatibility for these extensions without modifications.

---

**Document Version:** 1.0.0
**Last Updated:** December 2024
**Status:** Complete
