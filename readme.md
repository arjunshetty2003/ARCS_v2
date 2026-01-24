# ARCS: Automatic Registration and Class Scheduling

ARCS is a comprehensive system designed to automate student registration for remedial classes and optimize class scheduling. It analyzes student marks, teacher availability, and section timetables to generate conflict-free remedial schedules.

## 🚀 Features

- **Automated Scheduling**: Matches failing students with available faculty and free time slots.
- **AI-Powered Analysis**: Utilizes Google Gemini (Generative AI) for processing complex data and answering queries.
- **Real-time Monitoring**: Provides visual feedback on API key rotation and generation status.
- **Multi-format Support**: Process data from PDF, DOCX, XLSX, and CSV files.
- **Dynamic Logic**: Customizable passing thresholds and constraint handling.

## 🛠️ Setup & Installation

### 1. Prerequisites
- Python 3.8 or higher.
- [Google Gemini API Key(s)](https://aistudio.google.com/app/apikey).

### 2. Clone the Repository
```bash
git clone https://github.com/arjunshetty2003/ARCS_v2.git
cd ARCS
```

### 3. Install Dependencies
It is recommended to use a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
pip install -r requirements.txt
```

### 4. Configuration
Create a `.env` file in the root directory and add your Gemini API keys for rotation:
```env
GEMINI_API_KEY_1=your_key_1
GEMINI_API_KEY_2=your_key_2
# Support for up to 10 keys (GEMINI_API_KEY_1 to GEMINI_API_KEY_10)
```

## 📂 Project Structure

- `scheduler_app.py`: The core scheduling application using rule-based logic.
- `app.py`: The "Remedial Master AI" interface for interactive data processing.
- `scheduler_app_gemini.py`: An AI-enhanced version of the scheduler.
- `data/`: Contains JSON datasets for students, marks, and timetables.
- `combine_student_data.py`: Preprocessing script to consolidate student data.
- `evaluate_scheduler.py`: Tools for testing and validating the schedule logic.
- `requirements.txt`: List of necessary Python libraries.

## 🏃 How to Run

### Run the Core Scheduler
To generate schedules based on strict timetable logic:
```bash
streamlit run scheduler_app.py
```

### Run the AI Remedial Master
To use the Generative AI interface for manual queries and CSV generation:
```bash
streamlit run app.py
```

## 📊 Data Preparation
The scheduling engine relies on specific JSON structures. You can regenerate or merge data using:
```bash
python combine_student_data.py
python merge_schedules_and_maps.py
```

## 📦 Required Libraries
- `streamlit`: Web interface.
- `pandas`: Data manipulation.
- `google-generativeai`: Gemini API integration.
- `python-docx`: Word file processing.
- `PyPDF2`: PDF file processing.
- `openpyxl`: Excel file support.
- `python-dotenv`: Environment variable management.

---
*Created by [Arjun Shetty](https://github.com/arjunshetty2003)*
