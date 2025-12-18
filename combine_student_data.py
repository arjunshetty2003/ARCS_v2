
import json
import os
import glob

students_dir = "/Users/arjun/Documents/ARCS/data/students"
output_schedule_file = "/Users/arjun/Documents/ARCS/data/full_student_schedule.json"
output_maps_file = "/Users/arjun/Documents/ARCS/data/full_course_maps.json"

all_schedules = []
all_maps = []

# Process Schedules
# Matches sem*_sec*.json but NOT *course_map.json
schedule_pattern = os.path.join(students_dir, "sem*_sec*.json")
for filename in glob.glob(schedule_pattern):
    if "course_map" in filename:
        continue
    
    try:
        with open(filename, 'r') as f:
            data = json.load(f)
            # Add metadata about which file it came from or ensure IDs if needed. 
            # The current structure has semester/section in the object, so it's self-identifying.
            all_schedules.append(data)
            print(f"Loaded schedule: {os.path.basename(filename)}")
    except Exception as e:
        print(f"Error loading {filename}: {e}")

# Process Course Maps
map_pattern = os.path.join(students_dir, "*_course_map.json")
for filename in glob.glob(map_pattern):
    try:
        with open(filename, 'r') as f:
            data = json.load(f)
            # The map file structure is { "course_faculty_map": [ ... ] }
            # We might want to associate this with the section.
            # Extract semester and section from filename semX_secY_course_map.json
            basename = os.path.basename(filename)
            parts = basename.split('_')
            if len(parts) >= 2:
                sem_part = parts[0] # semX
                sec_part = parts[1] # secY
                
                # Check if 'course_faculty_map' exists
                if "course_faculty_map" in data:
                    map_entry = {
                        "semester_id": sem_part,
                        "section_id": sec_part,
                        "map": data["course_faculty_map"]
                    }
                    all_maps.append(map_entry)
                    print(f"Loaded map: {basename}")
                else:
                    print(f"Warning: 'course_faculty_map' key not found in {basename}")
    except Exception as e:
        print(f"Error loading {filename}: {e}")

# Save combined schedules
# Sort by semester then section for tidiness
all_schedules.sort(key=lambda x: (x.get('semester', 0), x.get('section', '')))

with open(output_schedule_file, 'w') as f:
    json.dump(all_schedules, f, indent=2)
print(f"Saved combined schedules to {output_schedule_file} ({len(all_schedules)} entries)")

# Save combined maps
all_maps.sort(key=lambda x: (x['semester_id'], x['section_id']))

with open(output_maps_file, 'w') as f:
    json.dump(all_maps, f, indent=2)
print(f"Saved combined course maps to {output_maps_file} ({len(all_maps)} entries)")
