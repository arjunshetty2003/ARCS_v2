
import json
import requests

# 1. Load the data we prepared
with open('/Users/arjun/Documents/ARCS/data/merged_student_data.json', 'r') as f:
    data = json.load(f)

# Let's take just one class for the test (Semester 3, Section A)
sem3_secA = next((item for item in data if item["semester"] == 3 and item["section"] == "A"), None)

if not sem3_secA:
    print("Could not find Sem 3 Sec A data.")
    exit()

# 2. Construct the prompt
prompt = f"""
You are a helpful scheduler assistant.
Here is the timetable data for Semester 3, Section A in JSON format:
{json.dumps(sem3_secA, indent=2)}

Question: When is the OOP LAB scheduled? Please provide the day, time, and location.
"""

# 3. Call the local Ollama API
url = "http://localhost:11434/api/generate"
payload = {
    "model": "qwen2.5-coder:7b",
    "prompt": prompt,
    "stream": False
}

print("Sending request to local LLM (this may take a few seconds)...")
try:
    response = requests.post(url, json=payload)
    response.raise_for_status()
    result = response.json()
    
    print("\n--- LLM Response ---")
    print(result['response'])
    print("--------------------")

except Exception as e:
    print(f"Error calling Ollama: {e}")
