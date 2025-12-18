import pandas as pd
import random

# --- CONFIGURATION ---
# Define the subjects for each semester based on your PDF
subjects_map = {
    3: ["DD&CO", "DS", "OOP", "DMS", "MATHS", "AEC", "UHV"],
    5: ["OS", "DBS", "CNS", "SE", "AIML", "RM&IPR", "EVS"],
    7: ["CD", "MAP", "SAN", "OE"]
}

# Define student base data (USN Prefixes and Counts)
# 3rd Sem = Batch 2024, 5th Sem = Batch 2023, 7th Sem = Batch 2022
batches = [
    {"sem": 3, "prefix": "1MS24CS", "count": 10}, 
    {"sem": 5, "prefix": "1MS23CS", "count": 10},
    {"sem": 7, "prefix": "1MS22CS", "count": 10}
]

# Dummy names to make it readable
names_list = [
    "Arjun", "Vihaan", "Aditya", "Sai", "Reyansh", "Ayan", "Krishna", "Ishaan", "Shaurya", "Atharv",
    "Neel", "Siddharth", "Shiv", "Rudra", "Dhruv", "Ansh", "Kabir", "Rohan", "Rahul", "Varun",
    "Nikhil", "Karan", "Rishabh", "Vikram", "Sanjay", "Amit", "Raj", "Kunal", "Manish", "Priya"
]

full_data = []

# --- GENERATION LOGIC ---
name_iter = 0
for batch in batches:
    sem = batch["sem"]
    prefix = batch["prefix"]
    count = batch["count"]
    
    # Generate 'count' number of students for this semester
    for i in range(1, count + 1):
        usn = f"{prefix}{i:03d}" # e.g., 1MS24CS001
        name = names_list[name_iter % len(names_list)]
        section = random.choice(["A", "B", "C", "D"]) # Random section assignment
        name_iter += 1
        
        # For this SINGLE student, add rows for ALL subjects in their semester
        for subject in subjects_map[sem]:
            # Simulate Marks:
            # 80% chance of passing (15-30), 20% chance of failing (0-11)
            if random.random() > 0.2:
                mark = random.randint(15, 30)
            else:
                mark = random.randint(0, 11) # FAIL
                
            full_data.append({
                "Semester": sem,
                "Section": section,
                "USN": usn,
                "Name": name,
                "Subject": subject,
                "Marks": mark
            })

# --- EXPORT ---
df = pd.DataFrame(full_data)
df.to_excel("Marks.xlsx", index=False)

print(f"✅ Generated 'Marks.xlsx' with {len(df)} rows.")
print(f"   (Includes full subject list for {len(batches) * 10} students across Sem 3, 5, & 7)")
print(df.head(15))