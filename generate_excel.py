import pandas as pd

# The "Long Format" Data: Arjun fails OS, passes AI. Anuj passes OS, fails AI.
data = {
    "Semester": [5, 5, 5, 5, 5, 5, 5, 5],
    "Section":  ["A", "A", "A", "A", "B", "B", "B", "B"],
    "USN": [
        "1MS23CS001", "1MS23CS002",  # Arjun, Anuj (OS)
        "1MS23CS001", "1MS23CS002",  # Arjun, Anuj (AI)
        "1MS23CS004", "1MS23CS005",  # Bhaskar, Bhavesh (OS)
        "1MS23CS004", "1MS23CS005"   # Bhaskar, Bhavesh (AI)
    ],
    "Student Name": [
        "Arjun", "Anuj",       # OS Row
        "Arjun", "Anuj",       # AI Row
        "Bhaskar", "Bhavesh",  # OS Row
        "Bhaskar", "Bhavesh"   # AI Row
    ],
    "Subject": [
        "Operating Systems", "Operating Systems",
        "Artificial Intelligence", "Artificial Intelligence",
        "Operating Systems", "Operating Systems",
        "Artificial Intelligence", "Artificial Intelligence"
    ],
    "CIE 1 Marks": [
        8,  24,  # Arjun Fails OS, Anuj Passes
        21, 6,   # Arjun Passes AI, Anuj Fails
        5,  9,   # Both Fail OS
        18, 7    # Bhaskar Passes AI, Bhavesh Fails
    ]
}

df = pd.DataFrame(data)
df.to_excel("student_marks.xlsx", index=False)
print("✅ 'student_marks.xlsx' created successfully.")
