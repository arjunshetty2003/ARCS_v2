import google.generativeai as genai
import os
from dotenv import load_dotenv

load_dotenv()

# Use your first key to test
key = os.getenv("GEMINI_API_KEY_1") 
genai.configure(api_key=key)

print("Searching for available models...")
try:
    for m in genai.list_models():
        if 'generateContent' in m.supported_generation_methods:
            print(f"- {m.name}")
except Exception as e:
    print(f"Error: {e}")