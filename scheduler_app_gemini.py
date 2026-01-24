
import streamlit as st
import google.generativeai as genai
import pandas as pd
import json
import os
from dotenv import load_dotenv

# Load Environment Variables
# Try loading from local file manually if python-dotenv fails (fallback)
# But standard way:
load_dotenv()
api_key = os.getenv("GEMINI_API_KEY") 
# Ensure key exists
if not api_key:
    st.error("GEMINI_API_KEY not found. Please check your .env file.")
    st.stop()

genai.configure(api_key=api_key)

# Configuration
st.set_page_config(page_title="ARCS Gemini Scheduler", page_icon="✨", layout="wide")

def generate_schedule_with_gemini(teacher_data, student_data, marks_data):
    """
    Sends all data to Gemini 1.5 Flash and asks for a remedial schedule.
    """
    
    # Model Configuration
    # Using gemini-2.5-flash as confirmed available
    model = genai.GenerativeModel('gemini-2.5-flash')
    
    prompt = f"""
    Role: You are an expert University Scheduler.
    
    Task: Generate a Remedial Class Schedule based on the provided JSON data.
    
    Constraints & Timings:
    1. Standard Class Periods are exactly 55 minutes long.
    2. YOU MUST CHOOSE FROM THESE EXACT START TIMES ONLY:
       - 9:00 AM (ends 9:55 AM)
       - 9:55 AM (ends 10:50 AM)
       - 11:05 AM (ends 12:00 PM)
       - 12:00 PM (ends 12:55 PM)
       - 1:45 PM (ends 2:40 PM)
       - 2:40 PM (ends 3:35 PM)
       - 3:35 PM (ends 4:30 PM)
       - 4:30 PM (ends 5:30 PM) <-- THIS IS THE PREFERRED SLOT FOR REMEDIAL
       - 11:05 AM on Saturdays (ends 1:00 PM approx)
    3. EXCLUDE LABS from remedial subjects.
    4. **CRITICAL**: You MUST check the 'student_data' for the specific Semester & Section. 
       - If the students have a regular class at 2:40 PM on Monday, you CANNOT schedule a remedial class then.
       - You must find a GAP (an empty slot in their schedule) OR use the 4:30 PM - 5:30 PM slot (which is usually free).
       - NOTE: "Industry Talk / Training", "Proctor Meeting", and "Partial Delivery" are considered FREE slots. You can overwrite them.
       - If a day's classes end at 3:35 PM, you can use the 3:35 PM - 4:30 PM slot.
    
    Rules:
    1. Identify students in 'marks_data' who scored < 10 marks in 'CIE 1'.
    2. Filter out LAB courses.
    3. For each failed theory course, find the Faculty Name.
    4. Find a Common Free Slot where BOTH the Faculty AND the Student's Section are free.
       - PRIORITIZE the 4:30 PM - 5:30 PM slot if available.
    
    Data Context:
    1. Teacher Schedule: {json.dumps(teacher_data)}
    2. Student Schedule & Maps: {json.dumps(student_data)}
    3. Student Marks: {json.dumps(marks_data)}
    
    Output Format:
    Provide ONLY a valid JSON array. Do not include markdown formatting like ```json ... ```.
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
    
    try:
        response = model.generate_content(prompt)
        return response.text
    except Exception as e:
        return f"Error from Gemini: {e}"

def main():
    st.title("✨ ARCS Scheduler (Powered by Gemini 2.5 Flash)")
    st.info("This app uses Google's latest Gemini 2.5 Flash model to analyze your files and generate a schedule.")
    
    col1, col2, col3 = st.columns(3)
    
    with col1:
        teacher_file = st.file_uploader("Teacher Timetable (JSON)", type=['json'])
    with col2:
        student_file = st.file_uploader("Student Timetables (JSON)", type=['json'])
    with col3:
        marks_file = st.file_uploader("Student Marks (JSON)", type=['json'])

    if st.button("✨ Generate with Gemini"):
        if teacher_file and student_file and marks_file:
            with st.spinner("Uploading data to Gemini (this may take a moment)..."):
                t_data = json.load(teacher_file)
                s_data = json.load(student_file)
                m_data = json.load(marks_file)
                
                result_text = generate_schedule_with_gemini(t_data, s_data, m_data)
                
                # Parse JSON
                try:
                    import re
                    
                    # Step 1: Remove markdown code blocks if present
                    cleaned_text = result_text
                    # Remove ```json and ``` markers
                    cleaned_text = re.sub(r'```json\s*', '', cleaned_text)
                    cleaned_text = re.sub(r'```\s*', '', cleaned_text)
                    
                    # Step 2: Find JSON array - look for [ ... ]
                    # Find the first '[' and last ']' positions
                    start_idx = cleaned_text.find('[')
                    end_idx = cleaned_text.rfind(']')
                    
                    if start_idx != -1 and end_idx != -1 and end_idx > start_idx:
                        json_str = cleaned_text[start_idx:end_idx + 1]
                        schedule_list = json.loads(json_str)
                    else:
                        raise ValueError("No JSON array found in response")
                    
                    if schedule_list and isinstance(schedule_list, list):
                        st.subheader("Gemini's Proposal")
                        
                        st.success(f"Generated {len(schedule_list)} sessions using Gemini 2.5 Flash.")
                        
                        # Convert to DataFrame
                        df = pd.DataFrame(schedule_list)
                        
                        # Display Raw List first (Collapsible)
                        with st.expander("View List Format"):
                            st.dataframe(df, use_container_width=True)
                            
                        # Create Grid View (Mimicking the User's Image)
                        st.subheader("📅 Class Timetable View")
                        
                        # Get unique Sem/Sec combinations
                        if 'Semester' in df.columns and 'Section' in df.columns:
                            sections = df[['Semester', 'Section']].drop_duplicates()
                            
                            for _, row in sections.iterrows():
                                sem = row['Semester']
                                sec = row['Section']
                                
                                st.write(f"**Semester {sem} - Section {sec}**")
                                
                                # Filter for this section
                                sec_df = df[(df['Semester'] == sem) & (df['Section'] == sec)]
                                
                                # Parse "Proposed Slot" to extract Day and Time
                                # Expected format: "Monday 9:00 AM - 9:55 AM"
                                # We want Matrix: Columns = Times, Rows = Days
                                
                                days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
                                times = [
                                    "9:00 AM - 9:55 AM", "9:55 AM - 10:50 AM", "11:05 AM - 12:00 PM", 
                                    "12:00 PM - 12:55 PM", "1:45 PM - 2:40 PM", "2:40 PM - 3:35 PM", 
                                    "3:35 PM - 4:30 PM", "4:30 PM - 5:30 PM"
                                ]
                                
                                # Initialize Empty Grid
                                grid_data = {t: [""] * len(days) for t in times}
                                grid_df = pd.DataFrame(grid_data, index=days)
                                
                                for _, class_row in sec_df.iterrows():
                                    slot_str = class_row.get('Proposed Slot', '')
                                    # Simple heuristic match
                                    for day in days:
                                        if day in slot_str:
                                            for time_col in times:
                                                # Check if the time string roughly matches the column
                                                t_start = time_col.split(' - ')[0]
                                                if t_start in slot_str:
                                                    # Found match!
                                                    course_code = class_row.get('Course', 'Unknown')
                                                    cell_content = f"{course_code}"
                                                    grid_df.at[day, time_col] = cell_content
                                
                                st.dataframe(grid_df, use_container_width=True)
                                st.markdown("---")

                    else:
                        st.warning("Gemini returned no valid schedule entries.")
                        st.markdown(result_text)
                        
                except Exception as e:
                    st.error(f"Failed to parse Gemini's response as a Table. Error: {e}")
                    st.text("Raw Output below:")
                    st.markdown(result_text)
        else:
            st.warning("Please upload all 3 files.")

if __name__ == "__main__":
    main()
