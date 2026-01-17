import requests
import json

url = "http://localhost:11434/api/chat"
payload = {
    "model": "gpt-oss:20b",
    "messages": [{"role": "user", "content": "hi"}],
    "stream": False
}

try:
    print(f"Connecting to {url}...")
    response = requests.post(url, json=payload, timeout=10)
    print(f"Status: {response.status_code}")
    print(response.json())
except Exception as e:
    print(f"Error: {e}")
