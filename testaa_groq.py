import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GROQ_API_KEY")
if not api_key:
    raise RuntimeError("GROQ_API_KEY puuttuu ympäristömuuttujista tai .env-tiedostosta")

url = "https://api.groq.com/openai/v1/chat/completions"
headers = {
    "Authorization": f"Bearer {api_key}",
    "Content-Type": "application/json",
}
data = {
    "model": "llama-3.1-8b-instant",
    "messages": [{"role": "user", "content": "Sano testi"}],
}

resp = requests.post(url, headers=headers, json=data)
print(f"Koodi: {resp.status_code}")
print(f"Vastaus: {resp.text}")