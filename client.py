"""
Client for Customer Support Email Triage Environment.
Provides convenient interface for interacting with the FastAPI server.
"""

import requests
from typing import Dict, Any, Optional
from models import EmailAction, EmailObservation


class EnvironmentClient:
    """
    HTTP client for interacting with the environment server.
    """
    
    def __init__(self, base_url: str = "http://localhost:8000"):
        """
        Initialize client.
        
        Args:
            base_url: Server base URL
        """
        self.base_url = base_url.rstrip("/")
        self.session = requests.Session()
    
    def health_check(self) -> bool:
        """
        Check if server is running.
        
        Returns:
            True if healthy, False otherwise
        """
        try:
            response = self.session.get(f"{self.base_url}/health", timeout=5)
            return response.status_code == 200
        except Exception:
            return False
    
    def get_info(self) -> Dict[str, Any]:
        """
        Get environment information.
        
        Returns:
            Environment metadata
        """
        response = self.session.get(f"{self.base_url}/info")
        response.raise_for_status()
        return response.json()
    
    def reset(self) -> Dict[str, Any]:
        """
        Reset environment.
        
        Returns:
            Dict with observation and info
        """
        response = self.session.post(f"{self.base_url}/reset")
        response.raise_for_status()
        data = response.json()
        
        # Convert observation dict back to EmailObservation object
        obs_dict = data.get("observation", {})
        data["observation"] = EmailObservation(**obs_dict)
        
        return data
    
    def step(self, action: EmailAction) -> Dict[str, Any]:
        """
        Execute one environment step.
        
        Args:
            action: EmailAction instance
        
        Returns:
            Dict with observation, reward, done, info
        """
        action_dict = action.dict()
        response = self.session.post(
            f"{self.base_url}/step",
            json=action_dict
        )
        response.raise_for_status()
        data = response.json()
        
        # Convert observation dict back to EmailObservation object
        obs_dict = data.get("observation", {})
        data["observation"] = EmailObservation(**obs_dict)
        
        return data
    
    def get_state(self) -> Dict[str, Any]:
        """
        Get current environment state.
        
        Returns:
            State dictionary
        """
        response = self.session.get(f"{self.base_url}/state")
        response.raise_for_status()
        return response.json()
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get environment statistics.
        
        Returns:
            Statistics dictionary
        """
        response = self.session.get(f"{self.base_url}/stats")
        response.raise_for_status()
        return response.json()
    
    def close(self) -> None:
        """Close session"""
        self.session.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()
