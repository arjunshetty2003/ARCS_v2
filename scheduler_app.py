
import streamlit as st
import pandas as pd
import json
from datetime import datetime

# --- Configuration ---
st.set_page_config(page_title="ARCS Remedial Scheduler", page_icon="📅", layout="wide")

# --- Helper Functions ---
def parse_time_slot(time_str):
    """Parses a time string like '9:00 AM - 9:55 AM' into start and end datetime objects."""
    try:
        start_str, end_str = time_str.split(' - ')
        fmt = '%I:%M %p'
        return datetime.strptime(start_str, fmt), datetime.strptime(end_str, fmt)
    except Exception:
        return None, None

def get_occupied_slots(schedule_json, teacher_name=None, section=None):
    """
    Extracts occupied slots for a teacher OR a section.
    Returns: { 'Monday': [(start, end), ...], 'Tuesday': ... }
    """
    occupied = {}
    
    # Iterate through the schedule (Teacher structure or Student structure)
    # Both have similar structure: list of days, each has 'schedule' list
    
    entries = schedule_json if isinstance(schedule_json, list) else schedule_json.get('timetable', [])
    
    for entry in entries:
        day = entry.get('day')
        if not day: continue
        
        if day not in occupied: occupied[day] = []
        
        for class_session in entry.get('schedule', []):
            # Check if this session involves the target
            is_relevant = False
            
            if teacher_name:
                # Teacher schedule structure often bundles days. 
                # Wait, the teacher JSON (full_schedule.json) is actually creating 52 entries (one per teacher?) 
                # OR is it one big list of days for ALL teachers combined?
                # Let's recall the structure.
                # full_schedule.json was likely a list of objects, but the user actually provided DAILY jsons earlier.
                # Let's assume standard structure: { "teacher": "Name", "timetable": [...] } or similar.
                # Actually, looking at previous steps, full_schedule.json was 52 entries. 
                # Each entry likely corresponds to a teacher's weekly schedule OR it's a flat list of all slots?
                # EDIT: The stored full_schedule.json mimics the STUDENT structure (daily entries).
                # Wait, "full_schedule.json" was the TEACHER one.
                # Let's look at the structure in code blocks earlier.
                # It seemed to be [{day: "Monday", schedule: [...]}, ...] for a SINGLE view?
                # No, the user provided "Monday.json" which had ALL teachers for Monday.
                # So full_schedule.json is likely a list by DAY.
                
                # If checking for a SPECIFIC TEACHER in the daily dump:
                t_in_slot = class_session.get('teacher', '')
                if teacher_name in t_in_slot:
                    is_relevant = True
            
            elif section:
                 # determining student section occupied is simpler logic: everything in their timetable is occupied
                 is_relevant = True
            
            if is_relevant:
                t_str = class_session.get('time', '')
                s, e = parse_time_slot(t_str)
                if s and e:
                    occupied[day].append((s, e))
    
    return occupied

def find_common_free_slots(teacher_occupied, student_occupied):
    """
    Finds 1 hour slots that are free in both teacher and student schedules.
    Searches standard college hours (9:00 AM - 4:30 PM).
    """
    # Standard time slots based on the provided JSON data
    standard_times = [
        "9:00 AM - 9:55 AM",
        "9:55 AM - 10:50 AM",
        "11:05 AM - 12:00 PM",
        "12:00 PM - 12:55 PM",
        # Lunch 12:55 - 1:45 skipped usually
        "1:45 PM - 2:40 PM",
        "2:40 PM - 3:35 PM",
        "3:35 PM - 4:30 PM"
    ]
    
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    
    possible_slots = []
    for day in days:
        for time_str in standard_times:
            possible_slots.append((day, time_str))
            
    # Add Saturday specific if needed, but let's stick to standard grid for simplicity first
    # Data shows Sat has "9:00 AM - 10:50 AM" partial delivery blocks, etc.
    # We'll treat standard slots for Mon-Sat for now, algorithm respects busy signals.

    free_slots = []
    
    # Priority 1: Find slot where BOTH are free
    for day, time_str in possible_slots:
        p_start, p_end = parse_time_slot(time_str)
        if not p_start: continue
        
        t_busy = teacher_occupied.get(day, [])
        teacher_conflict = any(p_start < b_end and p_end > b_start for b_start, b_end in t_busy)
        
        s_busy = student_occupied.get(day, [])
        student_conflict = any(p_start < b_end and p_end > b_start for b_start, b_end in s_busy)
        
        if not teacher_conflict and not student_conflict:
            free_slots.append(f"{day} {time_str}")
            
    # Priority 2: If no common slot, find slot where STUDENT is free (Teacher might adjust)
    if not free_slots:
        for day, time_str in possible_slots:
            p_start, p_end = parse_time_slot(time_str)
            if not p_start: continue
            
            s_busy = student_occupied.get(day, [])
            student_conflict = any(p_start < b_end and p_end > b_start for b_start, b_end in s_busy)
            
            if not student_conflict:
                free_slots.append(f"{day} {time_str} (Teacher Busy)")

    return free_slots

def generate_schedule(teacher_data, student_data, marks_data):
    """
    Core algorithm to match failed students -> courses -> teachers -> free slots.
    """
    schedule_proposal = []
    
    # Track booked slots during this generation run to prevent conflicts
    # Structure: booked_slots['section'][(sem, sec)] = set(slot_strings)
    #            booked_slots['faculty'][teacher_name] = set(slot_strings)
    booked_slots = {
        'section': {},
        'faculty': {}
    }
    
    # 1. Identify Remedial Cases (Course -> Section -> [Students])
    course_failures = {} # Key: (CourseCode, Section), Value: { 'students': [], 'course_name': '', 'semester': '' }
    
    for student in marks_data:
        for course in student.get('courses', []):
            if course.get('cie_marks', 0) < 10:
                key = (course['course_code'], student['section'], student['semester'])
                if key not in course_failures:
                    course_failures[key] = {
                        'students': [], 
                        'course_name': course.get('course_name'),
                        'semester': student['semester']
                    }
                course_failures[key]['students'].append(student['name'] + f" ({student['usn']})")
    
    # 2. Match with Teachers
    # Need to map Course Code -> Teacher Name using 'merged_student_data.json' course maps
    
    # Helper: Build Map Lookup
    # (Semester, Section, CourseCode) -> TeacherName
    faculty_map = {}
    for entry in student_data:
        sem = entry.get('semester')
        sec = entry.get('section')
        for mapping in entry.get('course_faculty_map', []):
            c_code = mapping.get('course_code')
            fname = mapping.get('faculty')
            faculty_map[(sem, sec, c_code)] = fname

    # 3. Schedule
    for (c_code, sec, sem), info in course_failures.items():
        teacher_name = faculty_map.get((sem, sec, c_code), "Unknown Faculty")
        
        # Get Occupied Slots (Base Schedule)
        teacher_occupied = get_occupied_slots(teacher_data, teacher_name=teacher_name)
        
        target_student_sched = next((s for s in student_data if s['semester'] == sem and s['section'] == sec), {})
        student_occupied = get_occupied_slots(target_student_sched, section=sec)
        
        # Find Potential Slots
        potential_slots = find_common_free_slots(teacher_occupied, student_occupied)
        
        chosen_slot = "No Common Slot Found"
        
        # Greedy Selection: Pick the first slot that isn't already booked in this run
        for slot in potential_slots:
            # Check Section conflict
            sec_key = (sem, sec)
            if sec_key in booked_slots['section'] and slot in booked_slots['section'][sec_key]:
                continue # Section already busy in this remedial slot
            
            # Check Faculty conflict
            if teacher_name in booked_slots['faculty'] and slot in booked_slots['faculty'][teacher_name]:
                continue # Faculty already busy in this remedial slot
            
            # If we get here, the slot is valid!
            chosen_slot = slot
            
            # Book it
            if sec_key not in booked_slots['section']: booked_slots['section'][sec_key] = set()
            booked_slots['section'][sec_key].add(slot)
            
            if teacher_name not in booked_slots['faculty']: booked_slots['faculty'][teacher_name] = set()
            booked_slots['faculty'][teacher_name].add(slot)
            
            break
        
        schedule_proposal.append({
            "Semester": sem,
            "Section": sec,
            "Course": info['course_name'],
            "Faculty": teacher_name,
            "Student Count": len(info['students']),
            "Students": ", ".join(info['students']),
            "Proposed Slot": chosen_slot
        })
        
    return schedule_proposal

# --- Main App ---
def main():
    st.title("📅 Automated Remedial Scheduler (v2.1 - Logic Updated)")
    st.markdown("Upload the required data files to generate the remedial schedule.")

    col1, col2, col3 = st.columns(3)
    
    with col1:
        teacher_file = st.file_uploader("Teacher Timetable (JSON)", type=['json'])
    with col2:
        student_file = st.file_uploader("Student Timetables (JSON)", type=['json'])
    with col3:
        marks_file = st.file_uploader("Student Marks (JSON)", type=['json'])

    if st.button("🚀 Generate Remedial Schedule"):
        if teacher_file and student_file and marks_file:
            try:
                t_data = json.load(teacher_file)
                s_data = json.load(student_file)
                m_data = json.load(marks_file)
                
                with st.spinner("Analyzing constraints..."):
                    result = generate_schedule(t_data, s_data, m_data)
                
                if result:
                    st.success(f"Generated {len(result)} remedial sessions.")
                    df = pd.DataFrame(result)
                    st.dataframe(df[['Semester', 'Section', 'Course', 'Faculty', 'Student Count', 'Proposed Slot']], use_container_width=True)
                    
                    with st.expander("Detailed Student List"):
                        st.table(df[['Course', 'Students']])
                else:
                    st.info("No remedial classes needed (No students scored < 10).")
                    
            except Exception as e:
                st.error(f"Error parse input files: {e}")
        else:
            st.warning("Please upload all 3 files.")

if __name__ == "__main__":
    main()
