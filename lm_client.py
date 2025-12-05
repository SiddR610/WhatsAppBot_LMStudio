import requests
import os
from typing import List, Dict

BASE_URL = os.getenv("LM_STUDIO_URL", "http://localhost:1234/v1")
MODEL = os.getenv("LM_MODEL", "local-model")  # Default fallback

def lm_chat(messages: List[Dict[str, str]]) -> str:
    """
    Send chat messages to LM Studio OpenAI-compatible endpoint.
    """
    url = f"{BASE_URL}/chat/completions"
    payload = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.7,
        "max_tokens": 1500,
    }
    headers = {
        "Content-Type": "application/json",
        "Authorization": "Bearer lm-studio",  # Dummy key, LM Studio ignores it
    }
    
    try:
        resp = requests.post(url, json=payload, headers=headers, timeout=120)
        resp.raise_for_status()
        data = resp.json()
        return data["choices"][0]["message"]["content"].strip()
    except requests.exceptions.RequestException as e:
        return f"❌ LM Studio error: {str(e)}"
    except (KeyError, IndexError, TypeError):
        return "❌ Invalid response from LM Studio. Check if server is running and model is loaded."

def get_models() -> List[str]:
    """List available models from LM Studio."""
    try:
        resp = requests.get(f"{BASE_URL}/models", timeout=10)
        resp.raise_for_status()
        models = [m["id"] for m in resp.json()["data"]]
        return models
    except:
        return []
