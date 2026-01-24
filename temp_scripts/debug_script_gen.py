import requests
import json

url = "http://localhost:11434/api/chat"
topic = "A mystical garden where the flowers glow like lanterns at night"
prompt = f"""
Create a short story about: {topic}.
Output a JSON object with a key "scenes" which is a list.
Each item in "scenes" must have:
- "text": The narration text for this scene (1-2 sentences).
- "image_prompt": A detailed description to generate an image for this scene.
Make it exactly 4-6 scenes.
Ensure the output is valid JSON.
"""

payload = {
    "model": "gemma3:4b",
    "messages": [
        {"role": "system", "content": "You are a professional Pixar-level storyteller and visual architect. You output valid JSON with a 'scenes' list."},
        {"role": "user", "content": prompt}
    ],
    "format": "json",
    "stream": False
}

try:
    print("Calling Ollama...")
    response = requests.post(url, json=payload, timeout=30)
    print(f"Status: {response.status_code}")
    result = response.json()
    content = result.get('message', {}).get('content', '')
    print(f"Raw content: {content}")
    data = json.loads(content)
    print(f"Parsed scenes: {len(data.get('scenes', []))}")
except Exception as e:
    print(f"Error: {e}")
