
import json
import os
import re

schedule_file = "/Users/arjun/Documents/ARCS/data/full_student_schedule.json"
maps_file = "/Users/arjun/Documents/ARCS/data/full_course_maps.json"
output_file = "/Users/arjun/Documents/ARCS/data/merged_student_data.json"

def parse_sem_sec(sem_str, sec_str):
    # sem_str like "sem3", sec_str like "secA"
    sem_match = re.search(r'\d+', sem_str)
    sem = int(sem_match.group()) if sem_match else 0
    
    sec_match = re.search(r'sec([A-Za-z]+)', sec_str)
    if sec_match:
        sec = sec_match.group(1)
    else:
        # Fallback if just "A" or "sec A"
        sec = sec_str.replace("sec", "").strip()
    return sem, sec

def main():
    if not os.path.exists(schedule_file) or not os.path.exists(maps_file):
        print("Input files not found.")
        return

    with open(schedule_file, 'r') as f:
        schedules = json.load(f)
    
    with open(maps_file, 'r') as f:
        maps = json.load(f)

    # Create a lookup for maps
    # Maps key: (semester, section) matches Schedule: (semester, section)
    maps_lookup = {}
    for entry in maps:
        # The previous script saved them as "semester_id": "sem3", "section_id": "secA"
        s_id = entry.get('semester_id', '')
        sec_id = entry.get('section_id', '')
        
        sem, sec = parse_sem_sec(s_id, sec_id)
        maps_lookup[(sem, sec)] = entry.get('map', [])

    merged_data = []
    
    for sch in schedules:
        sem = sch.get('semester')
        sec = sch.get('section')
        
        # Create a new merged object
        merged_entry = sch.copy()
        
        # Find matching map
        course_map = maps_lookup.get((sem, sec))
        
        if course_map:
            merged_entry['course_faculty_map'] = course_map
        else:
            print(f"Warning: No course map found for Semester {sem} Section {sec}")
            merged_entry['course_faculty_map'] = []
            
        merged_data.append(merged_entry)

    # Write output
    with open(output_file, 'w') as f:
        json.dump(merged_data, f, indent=2)
    
    print(f"Successfully merged {len(merged_data)} records to {output_file}")

if __name__ == "__main__":
    main()
