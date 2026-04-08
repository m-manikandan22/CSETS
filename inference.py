"""
Multi-step inference script for Customer Support Email Workflow Environment.
Demonstrates agent interaction with the 5-step workflow environment using OpenAI client.

Workflow steps:
1. CLASSIFY: Categorize the email (billing/tech/complaint/spam)
2. PRIORITIZE: Set priority level (low/medium/high)
3. DECIDE_STRATEGY: Choose resolution strategy (auto_resolve/request_more_info/offer_refund/escalate_to_human)
4. RESPOND: Generate customer response
5. ESCALATE: Optional escalation decision

Output format STRICTLY follows the specification:
[START] task=<task_name> env=<env_name> model=<model>
[STEP] step=1 action=<action_str> reward=<0.00> done=<true|false> error=null
[END] success=<true|false> steps=5 score=<score> rewards=<r1,r2,r3,r4,r5>
"""

import os
import sys
import json
import requests
from typing import Dict, Any, Optional, List

# Try to import openai, but handle gracefully if not available
try:
    from openai import OpenAI
    HAS_OPENAI = True
except ImportError:
    HAS_OPENAI = False


def get_environment_config() -> Dict[str, str]:
    """
    Get configuration from environment variables.

    Returns:
        Configuration dictionary
    """
    config = {
        "api_base_url": os.getenv("API_BASE_URL", "http://localhost:11434/v1"),
        "model_name": os.getenv("MODEL_NAME", "llama2"),
        "hf_token": os.getenv("HF_TOKEN", ""),
        "env_url": os.getenv("ENV_URL", "http://localhost:5001"),  # ✅ FIXED: Changed from 5000 to 5001
        "api_key": os.getenv("HF_TOKEN", "not-needed-for-local"),
    }
    return config


def log_start(task_name: str, env_name: str, model_name: str) -> None:
    """
    Log episode start.

    Args:
        task_name: Name of the task
        env_name: Name of the environment
        model_name: Model being used
    """
    print(f"[START] task={task_name} env={env_name} model={model_name}")


def log_step(step_num: int, action_str: str, reward: float, done: bool, error: Optional[str] = None) -> None:
    """
    Log step execution.

    Args:
        step_num: Step number
        action_str: Action as string
        reward: Reward value
        done: Whether episode is done
        error: Error message if any
    """
    error_str = error if error else "null"
    print(f"[STEP] step={step_num} action={action_str} reward={reward:.2f} done={str(done).lower()} error={error_str}")


def log_end(success: bool, steps: int, score: float, rewards: list) -> None:
    """
    Log episode end.

    Args:
        success: Whether episode was successful
        steps: Number of steps taken
        score: Final score
        rewards: List of rewards
    """
    rewards_str = ",".join(f"{r:.2f}" for r in rewards)
    print(f"[END] success={str(success).lower()} steps={steps} score={score:.3f} rewards={rewards_str}")


def generate_classification_action(
    email_subject: str,
    email_body: str,
    customer_history: str,
    client: Optional[Any] = None,
    model_name: str = "llama2"
) -> Dict[str, Any]:
    """
    Generate classification action (Step 1).

    Args:
        email_subject: Email subject
        email_body: Email body
        customer_history: Customer history
        client: OpenAI client (optional)
        model_name: Model name

    Returns:
        Action dict with action_type and content
    """
    action = {
        "action_type": "classify",
        "content": "tech"  # fallback
    }

    if client is not None:
        try:
            prompt = f"""
Analyze this customer support email and classify it into ONE category:

Subject: {email_subject}
Body: {email_body}
Customer History: {customer_history}

Categories:
- billing: Payment, charges, refunds, invoices, subscriptions
- tech: Technical issues, bugs, errors, login problems, features
- complaint: Service dissatisfaction, poor experience, demands
- spam: Unsubscribe requests, irrelevant inquiries, marketing

Respond with ONLY the category name (billing/tech/complaint/spam), no other text.
"""

            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a customer support classifier. Categorize emails accurately."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=10,
                timeout=15
            )

            response_text = completion.choices[0].message.content.strip().lower()

            if response_text in ["billing", "tech", "complaint", "spam"]:
                action["content"] = response_text

        except Exception as e:
            pass

    # Heuristic fallback
    email_lower = (email_subject + " " + email_body).lower()

    if any(word in email_lower for word in ["refund", "charge", "billing", "payment", "invoice", "subscription"]):
        action["content"] = "billing"
    elif any(word in email_lower for word in ["crash", "bug", "error", "technical", "fix", "issue", "login", "password"]):
        action["content"] = "tech"
    elif any(word in email_lower for word in ["angry", "disappointed", "terrible", "worst", "horrible", "unacceptable", "frustrated"]):
        action["content"] = "complaint"
    elif any(word in email_lower for word in ["unsubscribe", "remove", "stop", "no longer"]):
        action["content"] = "spam"

    return action


def generate_prioritization_action(
    email_subject: str,
    email_body: str,
    customer_history: str,
    classification: str,
    client: Optional[Any] = None,
    model_name: str = "llama2"
) -> Dict[str, Any]:
    """
    Generate prioritization action (Step 2).

    Args:
        email_subject: Email subject
        email_body: Email body
        customer_history: Customer history
        classification: Email classification
        client: OpenAI client (optional)
        model_name: Model name

    Returns:
        Action dict with action_type and content
    """
    action = {
        "action_type": "prioritize",
        "content": "medium"  # fallback
    }

    if client is not None:
        try:
            prompt = f"""
Analyze this {classification} email and assign priority level:

Subject: {email_subject}
Body: {email_body}
Customer History: {customer_history}
Category: {classification}

Priority levels:
- high: Urgent issues, angry customers, business impact, time-sensitive
- medium: Standard issues, technical problems, billing questions
- low: General inquiries, feature requests, positive feedback

Consider: Urgency indicators, customer sentiment, business impact, customer value.

Respond with ONLY the priority level (low/medium/high), no other text.
"""

            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a customer support prioritizer. Assess urgency and impact accurately."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=10,
                timeout=15
            )

            response_text = completion.choices[0].message.content.strip().lower()

            if response_text in ["low", "medium", "high"]:
                action["content"] = response_text

        except Exception as e:
            pass

    # Heuristic fallback based on urgency keywords
    email_lower = (email_subject + " " + email_body).lower()
    urgency_words = ["urgent", "immediately", "asap", "emergency", "critical", "blocking", "stuck", "now", "today", "rush"]

    if any(word in email_lower for word in urgency_words):
        action["content"] = "high"
    elif classification == "complaint" or "enterprise" in customer_history.lower():
        action["content"] = "high"
    elif classification == "spam":
        action["content"] = "low"

    return action


def generate_strategy_action(
    email_subject: str,
    email_body: str,
    customer_history: str,
    classification: str,
    priority: str,
    sentiment: str,
    client: Optional[Any] = None,
    model_name: str = "llama2"
) -> Dict[str, Any]:
    """
    Generate strategy decision action (Step 3).

    Args:
        email_subject: Email subject
        email_body: Email body
        customer_history: Customer history
        classification: Email classification
        priority: Priority level
        sentiment: Customer sentiment
        client: OpenAI client (optional)
        model_name: Model name

    Returns:
        Action dict with action_type and content
    """
    action = {
        "action_type": "decide_strategy",
        "content": "auto_resolve"  # fallback
    }

    if client is not None:
        try:
            prompt = f"""
Choose the best resolution strategy for this customer support case:

Subject: {email_subject}
Body: {email_body}
Customer History: {customer_history}
Category: {classification}
Priority: {priority}
Sentiment: {sentiment}

Strategies:
- auto_resolve: Quick resolution without human intervention (simple issues)
- request_more_info: Need additional details from customer
- offer_refund: Financial compensation needed
- escalate_to_human: Complex case requiring human expertise

Consider: Issue complexity, customer value, sentiment, history, business impact.

Respond with ONLY the strategy name, no other text.
"""

            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a customer support strategist. Choose optimal resolution approaches."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.2,
                max_tokens=20,
                timeout=15
            )

            response_text = completion.choices[0].message.content.strip().lower()

            valid_strategies = ["auto_resolve", "request_more_info", "offer_refund", "escalate_to_human"]
            if response_text in valid_strategies:
                action["content"] = response_text

        except Exception as e:
            pass

    # Heuristic fallback based on classification and priority
    if classification == "billing" and priority == "high":
        action["content"] = "offer_refund"
    elif classification == "complaint" and (sentiment == "angry" or priority == "high"):
        action["content"] = "escalate_to_human"
    elif classification == "tech" and priority == "high":
        action["content"] = "escalate_to_human"
    elif classification == "spam":
        action["content"] = "auto_resolve"
    elif "vip" in customer_history.lower() or "enterprise" in customer_history.lower():
        action["content"] = "escalate_to_human"

    return action


def generate_response_action(
    email_subject: str,
    email_body: str,
    customer_history: str,
    classification: str,
    priority: str,
    strategy: str,
    workflow_context: Dict[str, Any],
    client: Optional[Any] = None,
    model_name: str = "llama2"
) -> Dict[str, Any]:
    """
    Generate response action (Step 4).

    Args:
        email_subject: Email subject
        email_body: Email body
        customer_history: Customer history
        classification: Email classification
        priority: Priority level
        strategy: Chosen strategy
        workflow_context: Previous workflow decisions
        client: OpenAI client (optional)
        model_name: Model name

    Returns:
        Action dict with action_type and content
    """
    action = {
        "action_type": "respond",
        "content": "Thank you for contacting us. We appreciate your message and will respond shortly."  # fallback
    }

    if client is not None:
        try:
            strategy_guidance = {
                "auto_resolve": "Provide a complete resolution in this response.",
                "request_more_info": "Ask for specific additional information needed.",
                "offer_refund": "Explain the refund process and timeline clearly.",
                "escalate_to_human": "Explain that the case is being escalated and provide timeline."
            }

            prompt = f"""
Generate a professional customer support response:

Subject: {email_subject}
Body: {email_body}
Customer History: {customer_history}
Category: {classification}
Priority: {priority}
Strategy: {strategy}

GUIDANCE: {strategy_guidance.get(strategy, "Provide appropriate resolution.")}

Requirements:
- Professional and empathetic tone
- Address the specific issue
- Reference customer history where relevant
- Clear next steps or resolution
- 50-150 words
- End positively

Write the complete response email:
"""

            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a professional customer support representative. Write clear, empathetic responses."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.3,
                max_tokens=300,
                timeout=20
            )

            response_text = completion.choices[0].message.content.strip()

            if len(response_text) > 20:  # Minimum length check
                action["content"] = response_text

        except Exception as e:
            pass

    # Heuristic fallback responses based on strategy
    if strategy == "auto_resolve":
        if classification == "billing":
            action["content"] = (
                "Thank you for bringing this billing issue to our attention. "
                "I have reviewed your account and processed the correction. "
                "The changes will reflect in your account within 24-48 hours. "
                "Please let us know if you have any questions."
            )
        elif classification == "tech":
            action["content"] = (
                "Thank you for reporting this technical issue. "
                "I've identified and resolved the problem on our end. "
                "Please try the feature again, and it should now work correctly. "
                "If you continue to experience issues, please let us know."
            )
        else:
            action["content"] = (
                "Thank you for contacting us. "
                "I've addressed your concern and implemented the necessary changes. "
                "Please check back and let us know if everything is working as expected."
            )

    elif strategy == "request_more_info":
        action["content"] = (
            "Thank you for reaching out to us. "
            "To better assist you with this issue, I need some additional information. "
            "Could you please provide more details about [specific information needed]? "
            "Once I have this information, I'll be able to resolve this quickly for you."
        )

    elif strategy == "offer_refund":
        action["content"] = (
            "I sincerely apologize for the inconvenience you've experienced. "
            "As a gesture of goodwill, I'm processing a full refund for the affected charges. "
            "The refund will be processed within 3-5 business days and should appear in your account shortly after. "
            "Please let me know if there's anything else I can assist you with."
        )

    elif strategy == "escalate_to_human":
        action["content"] = (
            "I understand how important this is to you, and I want to ensure you get the best possible resolution. "
            "I've escalated this case to our senior support team for immediate attention. "
            "A specialist will contact you directly within the next 2 hours. "
            "We're committed to resolving this quickly and completely."
        )

    return action


def generate_escalation_action(
    workflow_context: Dict[str, Any],
    email_subject: str,
    email_body: str,
    customer_history: str,
    client: Optional[Any] = None,
    model_name: str = "llama2"
) -> Optional[Dict[str, Any]]:
    """
    Generate optional escalation action (Step 5).

    Args:
        workflow_context: Complete workflow context
        email_subject: Email subject
        email_body: Email body
        customer_history: Customer history
        client: OpenAI client (optional)
        model_name: Model name

    Returns:
        Action dict or None if no escalation needed
    """
    # Only escalate in critical cases
    classification = workflow_context.get("classification", "")
    priority = workflow_context.get("priority", "")
    strategy = workflow_context.get("strategy", "")

    should_escalate = (
        priority == "high" and
        (classification == "complaint" or strategy == "escalate_to_human") and
        ("vip" in customer_history.lower() or "enterprise" in customer_history.lower())
    )

    if not should_escalate:
        return None

    action = {
        "action_type": "escalate",
        "content": {
            "reason": "High-priority VIP customer requiring executive attention",
            "escalation_level": "management"
        }
    }

    if client is not None:
        try:
            prompt = f"""
Decide if this case needs further escalation and provide reasoning:

Context:
- Classification: {classification}
- Priority: {priority}
- Strategy: {strategy}
- Customer History: {customer_history}
- Subject: {email_subject}
- Issue: {email_body[:200]}...

Should this be escalated further? If yes, provide:
{{
    "reason": "Brief explanation",
    "escalation_level": "manager|executive|legal"
}}

If no escalation needed, respond with "no_escalation".
"""

            completion = client.chat.completions.create(
                model=model_name,
                messages=[
                    {
                        "role": "system",
                        "content": "You are a customer support escalation specialist. Decide when cases need higher-level attention."
                    },
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                temperature=0.1,
                max_tokens=50,
                timeout=15
            )

            response_text = completion.choices[0].message.content.strip()

            if response_text != "no_escalation":
                try:
                    parsed = json.loads(response_text)
                    if "reason" in parsed:
                        action["content"] = parsed
                except:
                    pass

        except Exception as e:
            pass

    return action


def run_inference(config: Optional[Dict[str, str]] = None) -> None:
    """
    Run multi-step inference on one episode.

    Args:
        config: Configuration dictionary (optional)
    """
    if config is None:
        config = get_environment_config()

    env_url = config["env_url"]
    model_name = config["model_name"]
    api_base_url = config["api_base_url"]
    hf_token = config["hf_token"]

    env_name = "customer_support_env"

    # Initialize LLM client
    client = None
    if HAS_OPENAI:
        try:
            client = OpenAI(
                base_url=api_base_url,
                api_key=hf_token if hf_token else "not-needed"
            )
        except Exception as e:
            print(f"Warning: Could not initialize LLM client: {e}", file=sys.stderr)

    # Initialize variables for error handling
    rewards = []
    step_num = 0
    action_str = "initialization"

    try:
        # Reset environment
        reset_response = requests.post(
            f"{env_url}/reset",
            timeout=10
        )
        reset_response.raise_for_status()
        reset_data = reset_response.json()

        observation = reset_data.get("observation", {})
        task_name = observation.get("email_id", "email_workflow")
        email_subject = observation.get("subject", "")
        email_body = observation.get("body", "")
        customer_history = observation.get("customer_history", "")
        workflow_context = observation.get("previous_decisions", {})  # ✅ FIXED: Changed from "workflow_context" to "previous_decisions"

        # Log start
        log_start(task_name, env_name, model_name)

        rewards = []
        step_num = 0
        done = False

        # Multi-step workflow loop
        while not done and step_num < 5:
            step_num += 1

            # Generate action based on current step
            if step_num == 1:
                action = generate_classification_action(
                    email_subject, email_body, customer_history, client, model_name
                )
            elif step_num == 2:
                classification = workflow_context.get("classification", "tech")
                action = generate_prioritization_action(
                    email_subject, email_body, customer_history, classification, client, model_name
                )
            elif step_num == 3:
                classification = workflow_context.get("classification", "tech")
                priority = workflow_context.get("priority", "medium")
                sentiment = observation.get("customer_sentiment", "neutral")  # ✅ FIXED: Use actual sentiment from observation
                action = generate_strategy_action(
                    email_subject, email_body, customer_history, classification, priority, sentiment, client, model_name
                )
            elif step_num == 4:
                classification = workflow_context.get("classification", "tech")
                priority = workflow_context.get("priority", "medium")
                strategy = workflow_context.get("strategy", "auto_resolve")
                action = generate_response_action(
                    email_subject, email_body, customer_history, classification, priority, strategy, workflow_context, client, model_name
                )
            elif step_num == 5:
                action = generate_escalation_action(
                    workflow_context, email_subject, email_body, customer_history, client, model_name
                )
                if action is None:
                    # No escalation needed, end episode
                    break

            # Convert action to string for logging
            if action["action_type"] == "escalate":
                action_str = f"escalate_{action['content'].get('escalation_level', 'unknown')}"
            else:
                content_preview = str(action["content"])[:50].replace("\n", " ")
                action_str = f"{action['action_type']}:{content_preview}"

            # Step environment
            step_response = requests.post(
                f"{env_url}/step",
                json=action,
                timeout=15
            )
            step_response.raise_for_status()
            step_data = step_response.json()

            reward = step_data.get("reward", 0.0)
            done = step_data.get("done", True)
            info = step_data.get("info", {})

            # Update workflow context for next step
            workflow_context = info.get("workflow_state", workflow_context)

            rewards.append(reward)

            # Log step
            log_step(step_num, action_str, reward, done, None)

        # Prepare final metrics
        total_score = sum(rewards)
        success = total_score > 2.0  # Threshold for successful multi-step completion

        # CRITICAL FIX: Normalize score to [0,1] range as per OpenEnv spec
        MAX_POSSIBLE_REWARD = 2.5  # Maximum theoretical score across all steps
        normalized_score = total_score / MAX_POSSIBLE_REWARD
        normalized_score = min(max(normalized_score, 0.0), 1.0)

        # Log end
        log_end(success, step_num, normalized_score, rewards)

    except requests.exceptions.RequestException as e:
        error_msg = f"Step {step_num} failed: {str(e)}"
        log_step(step_num, action_str, 0.0, False, error_msg)
        rewards.append(0.0)
        # Prepare final metrics after error
        total_score = sum(rewards)
        success = False
        normalized_score = 0.0
        log_end(success, step_num, normalized_score, rewards)
        print(f"Error: {error_msg}", file=sys.stderr)
        return  # Exit function instead of break

    except Exception as e:
        error_msg = f"Step {step_num} error: {str(e)}"
        log_step(step_num, action_str, 0.0, False, error_msg)
        rewards.append(0.0)
        # Prepare final metrics after error
        total_score = sum(rewards)
        success = False
        normalized_score = 0.0
        log_end(success, step_num, normalized_score, rewards)
        print(f"Error: {error_msg}", file=sys.stderr)
        return  # Exit function instead of break

    except requests.exceptions.RequestException as e:
        error_msg = f"Environment request failed: {str(e)}"
        log_start("error", env_name, model_name)
        log_step(1, "error", 0.0, False, error_msg)
        log_end(False, 1, 0.0, [0.0])
        print(f"Error: {error_msg}", file=sys.stderr)
        sys.exit(1)

    except Exception as e:
        error_msg = f"Inference failed: {str(e)}"
        log_start("error", env_name, model_name)
        log_step(1, "error", 0.0, False, error_msg)
        log_end(False, 1, 0.0, [0.0])
        print(f"Error: {error_msg}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    run_inference()
