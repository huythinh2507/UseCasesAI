"""Quick diagnostic: list models actually available to your API key."""
import os
from google import genai

API_KEY = os.environ.get("GEMINI_API_KEY")
if not API_KEY:
    raise SystemExit("Set GEMINI_API_KEY environment variable first.")

client = genai.Client(api_key=API_KEY)
for m in client.models.list():
    if "generateContent" in (m.supported_actions or []):
        print(m.name)
