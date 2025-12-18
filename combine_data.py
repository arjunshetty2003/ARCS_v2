
import json
import os

data_dir = "/Users/arjun/Documents/ARCS/data"
output_file = "/Users/arjun/Documents/ARCS/data/full_schedule.json"
days = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday"]

combined_data = []

for day in days:
    filename = os.path.join(data_dir, f"{day}.json")
    if os.path.exists(filename):
        with open(filename, 'r') as f:
            try:
                day_data = json.load(f)
                combined_data.extend(day_data)
                print(f"Loaded {day}.json")
            except json.JSONDecodeError as e:
                print(f"Error decoding {day}.json: {e}")
    else:
        print(f"Warning: {day}.json not found")

with open(output_file, 'w') as f:
    json.dump(combined_data, f, indent=2)

print(f"Successfully combined {len(combined_data)} entries into {output_file}")
