
import json
import random
import os

maps_file = "/Users/arjun/Documents/ARCS/data/full_course_maps.json"
output_file = "/Users/arjun/Documents/ARCS/data/student_marks.json"

def generate_usn(batch_year, branch, sequence):
    return f"1AR{batch_year}{branch}{sequence:03d}"

def main():
    if not os.path.exists(maps_file):
        print(f"Error: Course map file not found at {maps_file}")
        return

    with open(maps_file, 'r') as f:
        course_maps = json.load(f)

    all_student_data = []

    # Map Semester to Batch Year (approximate for mock data)
    # Sem 3 -> 2024 batch (2nd year)
    # Sem 5 -> 2023 batch (3rd year)
    # Sem 7 -> 2022 batch (4th year)
    sem_to_year = {
        "3": "24",
        "5": "23",
        "7": "22"
    }

    # Global counters for each batch year to ensure unique USNs across sections
    usn_counters = {
        "24": 1,
        "23": 1,
        "22": 1,
        "25": 1
    }

    # Generate data for each section found in the course maps
    for entry in course_maps:
        sem_id = str(entry.get("semester_id", "0")).replace("sem", "")
        sec_id = str(entry.get("section_id", "A")).replace("sec", "")
        courses_list = entry.get("map", [])
        
        # Determine batch year
        batch_year = sem_to_year.get(sem_id, "25")
        
        # Generate 5 mock students per section
        for i in range(1, 6):
            # Get the next unique sequence number for this batch
            current_seq = usn_counters.get(batch_year, 1)
            usn_counters[batch_year] += 1
            
            student = {
                "semester": int(sem_id) if sem_id.isdigit() else sem_id,
                "section": sec_id,
                "usn": generate_usn(batch_year, "CS", current_seq),
                "name": f"Student {sec_id}{i}",
                "courses": []
            }
            
            # Generate marks for each course in this semester
            for course in courses_list:
                # Logic: 20% chance of failing (< 10 marks), 80% chance of passing (10-30 marks)
                if random.random() < 0.2:
                    cie_score = random.randint(0, 9) # Fail range
                else:
                    cie_score = random.randint(10, 30) # Pass range
                
                course_data = {
                    "course_code": course.get("course_code"),
                    "course_name": course.get("course"),
                    "exam_type": "CIE 1",
                    "cie_marks": cie_score,
                    "max_marks": 30
                }
                student["courses"].append(course_data)
            
            all_student_data.append(student)

    # Save to file
    with open(output_file, 'w') as f:
        json.dump(all_student_data, f, indent=2)
    
    print(f"Successfully generated marks for {len(all_student_data)} students.")
    print(f"Saved to: {output_file}")

if __name__ == "__main__":
    main()
