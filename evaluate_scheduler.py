
# Usage: ./venv/bin/python3 evaluate_scheduler.py
# (Ensure you are using the virtual environment where 'google-generativeai' is installed)

import google.generativeai as genai
import json
import os
import re
from datetime import datetime

# Define API Key (Same as app)
from dotenv import load_dotenv

load_dotenv()
api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in .env file")

genai.configure(api_key=api_key)

def parse_time_slot(time_str):
    """Parses a time string like '9:00 AM - 9:55 AM' into start and end datetime objects."""
    try:
        # Handle cases like "Monday 9:00 AM - 9:55 AM"
        if " " in time_str and ("AM" in time_str or "PM" in time_str):
             clean_str = time_str
             for day_name in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]:
                 clean_str = clean_str.replace(day_name, "").strip()
             time_str = clean_str

        start_str, end_str = time_str.split(' - ')
        fmt = '%I:%M %p'
        return datetime.strptime(start_str, fmt), datetime.strptime(end_str, fmt)
    except Exception:
        return None, None

def calculate_metrics(schedule_list, teacher_data, student_data, marks_data):
    """
    Calculates Recall (Student Coverage) and Hallucination Rate (Constraint Violations).
    """
    metrics = {
        "total_failed_students": 0,
        "scheduled_unique_students": 0,
        "recall_score": 0.0,
        "total_sessions_proposed": 0,
        "valid_sessions": 0,
        "hallucinations": 0,
        "hallucination_rate": 0.0,
        "hallucination_details": []
    }
    
    # 1. Calculate Recall
    failed_usns = set()
    for student in marks_data:
        for course in student.get('courses', []):
            if course.get('exam_type') == "CIE 1" and course.get('cie_marks', 100) < 10:
                failed_usns.add(student.get('usn'))
    
    metrics['total_failed_students'] = len(failed_usns)
    
    scheduled_usns = set()
    for item in schedule_list:
        st_field = item.get('Students', [])
        if isinstance(st_field, str):
            s_list = [s.strip() for s in st_field.split(',')]
        else:
            s_list = st_field
            
        for s in s_list:
            scheduled_usns.add(s)
            
    metrics['scheduled_unique_students'] = len(scheduled_usns)
    if metrics['total_failed_students'] > 0:
        metrics['recall_score'] = min(100.0, (len(scheduled_usns) / metrics['total_failed_students']) * 100)

    # 2. Check Hallucinations (Conflicts)
    metrics['total_sessions_proposed'] = len(schedule_list)
    
    for item in schedule_list:
        is_valid = True
        reason = ""
        
        sem = item.get('Semester')
        sec = item.get('Section')
        faculty = item.get('Faculty')
        slot_str = item.get('Proposed Slot')
        
        day = ""
        for d in ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]:
            if d in slot_str:
                day = d
                break
        
        p_start, p_end = parse_time_slot(slot_str)
        
        if not day or not p_start:
            is_valid = False
            reason = f"Invalid Date/Time format: {slot_str}"
        else:
            # Check Student Availability
            target_student_entry = None
            for s_entry in student_data:
                if str(s_entry.get('semester')) == str(sem) and s_entry.get('section') == sec:
                    target_student_entry = s_entry
                    break
            
            if target_student_entry:
                tt = target_student_entry.get('timetable', [])
                day_schedule = next((d['schedule'] for d in tt if d['day'] == day), [])
                
                for class_s in day_schedule:
                    subj = class_s.get('subject', '')
                    # Ignore Soft Constraints as per User Request
                    if "Industry Talk" in subj or "Proctor Meeting" in subj:
                        continue
                        
                    t_str = class_s.get('time', '')
                    c_start, c_end = parse_time_slot(t_str)
                    if c_start and c_end:
                         if p_start < c_end and p_end > c_start:
                             is_valid = False
                             reason = f"Conflict: Students (Sem {sem}-{sec}) have '{subj}' at {t_str}."
                             break
            
            # Check Teacher Availability
            if is_valid:
                 for t_entry in teacher_data:
                     if t_entry.get('day') == day:
                         for cls in t_entry.get('schedule', []):
                             t_name_record = cls.get('teacher', '')
                             if not t_name_record: continue
                             
                             if t_name_record in faculty or faculty in t_name_record:
                                 t_str = cls.get('time', '')
                                 c_start, c_end = parse_time_slot(t_str)
                                 if c_start and c_end:
                                      if p_start < c_end and p_end > c_start:
                                          is_valid = False
                                          reason = f"Conflict: Faculty '{faculty}' is teaching '{cls.get('subject')}' to another class at {t_str}."
                                          break
                     if not is_valid: break

        if is_valid:
            metrics['valid_sessions'] += 1
            # Check for Soft Constraint (4:30 PM Preference)
            # 4:30 PM = 16:30
            if p_start.hour == 16 and p_start.minute == 30:
                metrics.setdefault('preferred_slot_count', 0)
                metrics['preferred_slot_count'] += 1
        else:
            metrics['hallucinations'] += 1
            metrics['hallucination_details'].append(f"{item.get('Course')} ({sem}-{sec}): {reason}")
            
    if metrics['total_sessions_proposed'] > 0:
        metrics['hallucination_rate'] = (metrics['hallucinations'] / metrics['total_sessions_proposed']) * 100
        
    return metrics

import matplotlib.pyplot as plt

def generate_matplotlib_chart(data_dict, title, x_label, y_label, file_name):
    if not data_dict:
        return
        
    labels = list(data_dict.keys())
    values = list(data_dict.values())
    
    plt.figure(figsize=(10, 6))
    plt.bar(labels, values, color='skyblue')
    plt.xlabel(x_label)
    plt.ylabel(y_label)
    plt.title(title)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    
    # Save to file
    output_path = f"data/{file_name}"
    plt.savefig(output_path)
    print(f"📉 Check {output_path} for the chart.")
    plt.close()

def generate_schedule(t_data, s_data, m_data):
    # Retrying 2.5-flash (Quota should be reset)
    print("Using model: gemini-2.5-flash")
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    Role: You are an expert University Scheduler.
    Task: Generate a Remedial Class Schedule based on the provided JSON data.
    
    Constraints & Timings:
    1. Standard Class Periods are exactly 55 minutes long.
    2. Exact Start Times: 9:00 AM, 9:55 AM, 11:05 AM, 12:00 PM, 1:45 PM, 2:40 PM, 3:35 PM, 4:30 PM (ends 5:30 PM).
    3. EXCLUDE LABS.
    4. CHECK STUDENT & TEACHER AVAILABILITY. 
       - NOTE: "Industry Talk / Training" and "Proctor Meeting" are considered FREE slots. You can overwrite them.
       - Use gaps or 4:30 PM preferred.
    
    Data Context:
    1. Teacher Schedule: {json.dumps(t_data)}
    2. Student Schedule & Maps: {json.dumps(s_data)}
    3. Student Marks: {json.dumps(m_data)}
    
    Output Format:
    Provide ONLY a valid JSON array.
    [
      {{
        "Semester": "...",
        "Section": "...",
        "Course": "...",
        "Faculty": "...",
        "Students": "Name1, Name2",
        "Proposed Slot": "Day Time - Time" 
      }}
    ]
    """
    
    # Safety config to prevent blocking
    safety_settings = [
        {"category": "HARM_CATEGORY_HARASSMENT", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_HATE_SPEECH", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_SEXUALLY_EXPLICIT", "threshold": "BLOCK_NONE"},
        {"category": "HARM_CATEGORY_DANGEROUS_CONTENT", "threshold": "BLOCK_NONE"},
    ]

    print("Sending prompt to Gemini 2.5 Flash... (this may take 10-20s)")
    try:
        response = model.generate_content(prompt, safety_settings=safety_settings)
        
        # Debug: Check if response is valid
        print(f"Response Received. Length: {len(response.text) if hasattr(response, 'text') else 0}")
        
        match = re.search(r'\[.*\]', response.text, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        else:
            print("❌ No JSON array found in response.")
            print("Preview of response:", response.text[:500])
            return []
    except Exception as e:
        print(f"Error: {e}")
        # Identify if it's a block
        if hasattr(e, 'message'):
            print(e.message)
        return []

def main():
    print("--- 📊 ARCS Scheduler Evaluation Tool ---")
    data_dir = "data"
    
    try:
        with open(os.path.join(data_dir, "full_schedule.json")) as f:
            t_data = json.load(f)
        with open(os.path.join(data_dir, "merged_student_data.json")) as f:
            s_data = json.load(f)
        with open(os.path.join(data_dir, "student_marks.json")) as f:
            m_data = json.load(f)
            
        print("Data loaded successfully.")
    except FileNotFoundError:
        print("Error: Could not find data files in 'data/' directory.")
        return

    # FILTER DATA: Test Small Portion (Semester 3 Only)
    print("Optimization: Filtering for Semester 3 only to fit context window...")
    s_data = [s for s in s_data if str(s.get('semester')) == '3']
    m_data = [m for m in m_data if str(m.get('semester')) == '3']
    
    # Generate
    schedule = generate_schedule(t_data, s_data, m_data)
    
    if not schedule:
        print("Failed to generate schedule.")
        return
        
    print(f"\nGenerated {len(schedule)} sessions.")
    
    # Evaluate
    print("\n--- 🔍 Evaluation Metrics ---")
    metrics = calculate_metrics(schedule, t_data, s_data, m_data)
    
    print(f"Recall Score (Student Coverage):     {metrics['recall_score']:.2f}%")
    print(f"Hallucination Rate (Conflicts):      {metrics['hallucination_rate']:.2f}%")
    
    # Calculate Preference Score
    pref_score = 0
    if metrics['valid_sessions'] > 0:
        pref_score = (metrics.get('preferred_slot_count', 0) / metrics['valid_sessions']) * 100
        
    print(f"Slot Preference Score (4:30 PM):     {pref_score:.2f}%")
    print(f"Valid Sessions:                      {metrics['valid_sessions']} / {metrics['total_sessions_proposed']}")
    
    if metrics['hallucinations'] > 0:
        print("\n⚠️ Hallucination Details (Conflicts Found):")
        for h in metrics['hallucination_details']:
            print(f" - {h}")
    else:
        print("\n✅ Perfect! No conflicts found.")

    # --- 1. Slot Distribution Chart ---
    slot_counts = {}
    student_load = {}
    
    for item in schedule:
        # Slot Counting
        slot = item.get('Proposed Slot', 'Unknown')
        slot_counts[slot] = slot_counts.get(slot, 0) + 1
        
        # Student Load Counting
        st_field = item.get('Students', [])
        if isinstance(st_field, str):
            s_list = [s.strip() for s in st_field.split(',')]
        else:
            s_list = st_field
            
        for s in s_list:
            student_load[s] = student_load.get(s, 0) + 1

    # Generate Slot Chart
    generate_matplotlib_chart(
        slot_counts, 
        "Slot Distribution Heatmap", 
        "Time Slots", 
        "Number of Sessions",
        "slot_distribution.png"
    )

    # --- 2. Student Load Histogram ---
    # Convert {Student: Count} -> {Count: Num_Students}
    load_histogram = {}
    for student, count in student_load.items():
        label = f"{count} Classes"
        load_histogram[label] = load_histogram.get(label, 0) + 1
        
    generate_matplotlib_chart(
        load_histogram, 
        "Student Load Histogram (Fairness)", 
        "Workload (Sessions/Student)", 
        "Count of Students",
        "student_load_fairness.png"
    )

if __name__ == "__main__":
    main()
