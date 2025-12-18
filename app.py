import streamlit as st
import google.generativeai as genai
import os
from dotenv import load_dotenv
import PyPDF2
import docx
import pandas as pd
from io import StringIO

# --- 1. SETUP & CONFIGURATION ---
st.set_page_config(page_title="Remedial Master AI", layout="wide", page_icon="🎓")
load_dotenv()

# --- 2. ROBUST GENERATION FUNCTION (With 120s Timeout) ---
def generate_content_with_rotation(prompt):
    """
    Tries keys sequentially with a visual status update.
    TIMEOUT SET TO 120 SECONDS to prevent 'Deadline Exceeded' on large files.
    """
    # 1. Load keys from .env
    keys = [os.getenv(f"GEMINI_API_KEY_{i}") for i in range(1, 11) if os.getenv(f"GEMINI_API_KEY_{i}")]
    
    if not keys:
        raise ValueError("❌ No API Keys found in .env file!")

    last_error = None
    
    # Create a placeholder on the screen for status updates
    status_box = st.empty() 

    # 2. Iterate through keys
    for i, key in enumerate(keys):
        # Safety: Mask the key for display
        key_name = f"Key #{i+1} (Ends in ...{key[-4:]})"
        status_box.info(f"🔄 Attempting generation with {key_name} (Allowing 120s)...")
        
        try:
            genai.configure(api_key=key)
            # Use the newer model found in your check
            model = genai.GenerativeModel('gemini-2.5-flash')
            
            # ATTEMPT GENERATION with a 120-second TIMEOUT
            # This prevents the 504 Deadline Exceeded error
            response = model.generate_content(prompt, request_options={'timeout': 120})
            
            # If successful:
            status_box.success(f"✅ Success with {key_name}!")
            status_box.empty() # Clear the status message
            return response.text
            
        except Exception as e:
            error_msg = str(e)
            last_error = e
            
            # Analyze the error
            if "429" in error_msg or "Quota" in error_msg:
                status_box.warning(f"⚠️ {key_name} hit Quota Limit. Switching to next key...")
            elif "403" in error_msg:
                 status_box.warning(f"⛔ {key_name} is Invalid or Expired. Switching...")
            elif "504" in error_msg or "Deadline" in error_msg or "Timeout" in error_msg:
                 status_box.error(f"⏱️ {key_name} Timed out (Server busy). Switching...")
            else:
                # Show generic error but keep trying
                status_box.error(f"❌ {key_name} Error: {error_msg}")
            
            # Loop continues to the next key...
            continue

    # 3. If loop finishes, all keys failed
    status_box.error("❌ All API keys have been exhausted.")
    raise Exception(f"All keys failed. Last Error: {last_error}")

# --- 3. FILE PROCESSING ---
def process_uploaded_files(uploaded_files):
    combined_text = ""
    for file in uploaded_files:
        combined_text += f"\n--- START OF FILE: {file.name} ---\n"
        try:
            if file.name.endswith('.pdf'):
                reader = PyPDF2.PdfReader(file)
                for i, page in enumerate(reader.pages):
                    combined_text += f"Page {i+1} Text:\n{page.extract_text()}\n"
            
            elif file.name.endswith('.xlsx') or file.name.endswith('.xls') or file.name.endswith('.csv'):
                try:
                    df = pd.read_excel(file)
                except:
                    # Fallback if it's a CSV or text file
                    file.seek(0)
                    df = pd.read_csv(file)
                combined_text += df.to_csv(index=False)
            
            elif file.name.endswith('.docx'):
                doc = docx.Document(file)
                for table in doc.tables:
                    for row in table.rows:
                        row_text = [cell.text.strip() for cell in row.cells]
                        combined_text += " | ".join(row_text) + "\n"
        except Exception as e:
            combined_text += f"\n[Error reading {file.name}: {e}]\n"
        combined_text += f"\n--- END OF FILE: {file.name} ---\n"
    return combined_text

# --- 4. THE APP INTERFACE ---
st.title("🎓 Smart Remedial Scheduler (Live Monitor)")
st.markdown("Automated scheduling with **Real-time Key Rotation Status**.")

# Sidebar
with st.sidebar:
    st.header("1. Upload Data")
    uploaded_files = st.file_uploader(
        "Upload Marks & Schedule", 
        type=['pdf', 'docx', 'xlsx', 'csv'], 
        accept_multiple_files=True
    )
    st.header("2. Settings")
    passing_marks = st.slider("Passing Threshold:", 0, 50, 12)
    if st.button("Clear History"):
        st.session_state.messages = []

# Initialize Chat History
if "messages" not in st.session_state:
    st.session_state.messages = []

# Display Chat History
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        if message.get("is_dataframe"):
            st.dataframe(message["content"], use_container_width=True)
        else:
            st.markdown(message["content"])

# --- 5. MAIN LOGIC ---
if prompt := st.chat_input("Type 'Generate List' or ask a question..."):
    # Save User Message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # Prepare Data
    context_text = ""
    if uploaded_files:
        with st.spinner("Reading files..."):
            context_text = process_uploaded_files(uploaded_files)
    
    # Check Intent
    is_generation_request = any(k in prompt.lower() for k in ["list", "schedule", "table", "generate"])

    if is_generation_request:
        final_prompt = f"""
        You are a Data Processor. 
        TASK: Create a Remedial Schedule for students with Marks < {passing_marks}.
        INPUT DATA: \n{context_text}
        
        STRICT OUTPUT FORMAT: 
        Provide ONLY raw CSV data. 
        Do not use markdown code blocks (like ```csv). 
        Do not add introductory text like "Here is the list".
        
        The columns must be exactly:
        Student Name, USN, Semester, Subject, Marks, Remedial Day, Remedial Time, Room No
        """
    else:
        final_prompt = f"You are a helpful assistant. Use this data: {context_text}\n\nQuestion: {prompt}"

    # Generate Response
    with st.chat_message("assistant"):
        # We don't need st.spinner here because our function has its own status box
        try:
            # CALL THE DEBUGGED FUNCTION
            text_output = generate_content_with_rotation(final_prompt)
            
            # Clean up artifacts
            text_output = text_output.replace("```csv", "").replace("```", "").strip()

            if is_generation_request:
                try:
                    # Render as Table
                    df_result = pd.read_csv(StringIO(text_output))
                    st.dataframe(df_result, use_container_width=True)
                    st.session_state.messages.append({"role": "assistant", "content": df_result, "is_dataframe": True})
                except:
                    # Fallback to text
                    st.markdown(text_output)
                    st.session_state.messages.append({"role": "assistant", "content": text_output})
            else:
                # Render as Text
                st.markdown(text_output)
                st.session_state.messages.append({"role": "assistant", "content": text_output})

        except Exception as e:
            st.error(f"Failed: {e}")