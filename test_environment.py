"""
Comprehensive test suite for Customer Support Environment.
Validates all components and ensures deterministic behavior.
"""

import pytest
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models import EmailObservation, EmailAction, EmailState
from server.environment import CustomerSupportEnv
from server.grader import grade_action, grade_category, grade_priority, grade_response_quality


class TestModels:
    """Test Pydantic models"""
    
    def test_email_observation_creation(self):
        obs = EmailObservation(
            email_id="test_1",
            subject="Test Subject",
            body="Test Body",
            customer_history="Test History",
            step_count=0
        )
        assert obs.email_id == "test_1"
        assert obs.step_count == 0
    
    def test_email_action_creation(self):
        action = EmailAction(
            category="billing",
            priority="high",
            response="Test response"
        )
        assert action.category == "billing"
        assert action.priority == "high"
    
    def test_email_state_creation(self):
        state = EmailState(
            episode_id="ep_1",
            step_count=0,
            done=False,
            current_email="email_1"
        )
        assert state.episode_id == "ep_1"
        assert state.done is False


class TestGrader:
    """Test grading functions"""
    
    def test_category_grading_correct(self):
        score = grade_category("billing", "billing")
        assert score == 1.0
    
    def test_category_grading_incorrect(self):
        score = grade_category("tech", "billing")
        assert score == 0.0
    
    def test_category_grading_case_insensitive(self):
        score = grade_category("BILLING", "billing")
        assert score == 1.0
    
    def test_priority_grading_correct(self):
        score = grade_priority("high", "high")
        assert score == 1.0
    
    def test_priority_grading_incorrect(self):
        score = grade_priority("low", "high")
        assert score == 0.0
    
    def test_response_quality_empty(self):
        score = grade_response_quality("", "billing", "history")
        assert score == 0.0
    
    def test_response_quality_short(self):
        score = grade_response_quality("Short", "billing", "history")
        assert 0.0 <= score <= 0.5
    
    def test_response_quality_with_politeness(self):
        response = "I sincerely apologize for the inconvenience. We will help you resolve this immediately."
        score = grade_response_quality(response, "billing", "history")
        assert score >= 0.5
    
    def test_response_quality_without_politeness(self):
        response = "Your refund is being processed now."
        score = grade_response_quality(response, "billing", "history")
        assert score >= 0.4
    
    def test_deterministic_grading(self):
        """Ensure same input always produces same output"""
        email_task = {
            "label": {"category": "billing", "priority": "high"}
        }
        action = EmailAction(
            category="billing",
            priority="high",
            response="I apologize for the inconvenience. Your refund will be processed immediately."
        )
        
        # Call grader 3 times
        rewards = []
        for _ in range(3):
            reward, _ = grade_action(email_task, action)
            rewards.append(reward)
        
        # All should be identical
        assert rewards[0] == rewards[1]
        assert rewards[1] == rewards[2]
    
    def test_full_grade_action_easy_task(self):
        """Test grading on easy task"""
        email_task = {
            "id": "email_001",
            "label": {"category": "billing", "priority": "high"},
            "history": "Good customer"
        }
        action = EmailAction(
            category="billing",
            priority="high",
            response="I sincerely apologize for the double charge. Your refund will be processed within 24 hours."
        )
        
        reward, breakdown = grade_action(email_task, action)
        
        assert reward >= 0.7  # Should score well on easy task
        assert breakdown["category_score"] == 1.0
        assert breakdown["priority_score"] == 1.0
        assert breakdown["response_score"] > 0.5
    
    def test_full_grade_action_wrong_category(self):
        """Test grading with wrong category"""
        email_task = {
            "label": {"category": "billing", "priority": "high"}
        }
        action = EmailAction(
            category="tech",
            priority="high",
            response="I apologize sincerely for the issue. Our team will investigate immediately."
        )
        
        reward, breakdown = grade_action(email_task, action)
        
        assert reward < 0.7  # Should be penalized
        assert breakdown["category_score"] == 0.0
        assert reward == 0.40 * 0 + 0.30 * 1.0 + 0.30 * breakdown["response_score"]


class TestEnvironment:
    """Test environment functionality"""
    
    def test_environment_initialization(self):
        env = CustomerSupportEnv()
        assert env.episode_count == 0
        assert env.current_task is None
    
    def test_reset(self):
        env = CustomerSupportEnv()
        result = env.reset()
        
        assert "observation" in result
        assert "info" in result
        assert result["observation"]["email_id"] in ["email_001", "email_002", "email_003"]
    
    def test_step_single_step(self):
        env = CustomerSupportEnv()
        env.reset()
        
        action = EmailAction(
            category="billing",
            priority="high",
            response="Thank you. We will help you immediately."
        )
        
        result = env.step(action)
        
        assert "observation" in result
        assert "reward" in result
        assert "done" in result
        assert "info" in result
        assert result["done"] is True
        assert 0.0 <= result["reward"] <= 1.0
    
    def test_multiple_episodes(self):
        """Test multiple episodes across tasks"""
        env = CustomerSupportEnv()
        
        task_ids = set()
        for episode in range(3):
            env.reset()
            assert env.current_task["id"] not in task_ids
            task_ids.add(env.current_task["id"])
            
            action = EmailAction(
                category="billing",
                priority="high",
                response="Thank you for contacting us."
            )
            result = env.step(action)
            assert result["done"] is True
        
        assert len(task_ids) == 3
    
    def test_get_state(self):
        env = CustomerSupportEnv()
        env.reset()
        
        state = env.get_state()
        assert "episode_id" in state
        assert state["step_count"] == 0
        assert state["done"] is False
    
    def test_get_stats(self):
        env = CustomerSupportEnv()
        env.reset()
        
        stats = env.get_stats()
        assert "episode_count" in stats
        assert "remaining_tasks" in stats
        assert stats["episode_count"] == 1


class TestIntegration:
    """Integration tests"""
    
    def test_full_episode_easy_task(self):
        """Run full episode on easy task"""
        env = CustomerSupportEnv()
        reset_result = env.reset()
        
        # Easy task should be first
        assert reset_result["info"]["difficulty"] == "easy"
        
        obs = reset_result["observation"]
        assert "Refund" in obs["subject"] or "refund" in obs["body"].lower()
        
        # Agent should correctly identify this
        action = EmailAction(
            category="billing",
            priority="high",
            response="I sincerely apologize for the duplicate charge. Your refund will be processed immediately."
        )
        
        result = env.step(action)
        reward = result["reward"]
        
        # Should score well on easy task
        assert reward > 0.7
        assert result["info"]["category_score"] == 1.0
        assert result["info"]["priority_score"] == 1.0
    
    def test_reward_bounds(self):
        """Ensure rewards always in valid range"""
        env = CustomerSupportEnv()
        
        for _ in range(3):
            env.reset()
            
            # Try various actions
            for category in ["billing", "tech", "complaint", "spam"]:
                for priority in ["low", "medium", "high"]:
                    action = EmailAction(
                        category=category,
                        priority=priority,
                        response="Test response for this action."
                    )
                    
                    result = env.step(action)
                    reward = result["reward"]
                    
                    assert 0.0 <= reward <= 1.0
                    
                    # Reset for next iteration
                    env.reset()


@pytest.fixture
def env():
    """Fixture to provide fresh environment"""
    return CustomerSupportEnv()


def test_reproducibility(env):
    """Test that environment produces reproducible results"""
    env.reset()
    task1 = env.current_task.copy()
    
    env.reset()
    task2 = env.current_task.copy()
    
    env.reset()
    task3 = env.current_task.copy()
    
    assert task1["id"] == "email_001"
    assert task2["id"] == "email_002"
    assert task3["id"] == "email_003"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
