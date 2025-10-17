# 🧠 Smart Resume Screener

An AI-powered FastAPI application for intelligent resume analysis and job matching. Upload PDF resumes, extract structured data, and match candidates with job descriptions using advanced pattern matching algorithms.

## ✨ Features

- **📄 PDF Resume Upload**: Support for PDF resume parsing and text extraction
- **🔍 Smart Analysis**: Extract skills, experience, and education using advanced regex patterns
- **💼 Job Management**: Add and analyze job descriptions for required skills
- **🎯 Intelligent Matching**: Score-based matching between resumes and jobs (1-10 scale)
- **📊 Analytics Dashboard**: Modern web interface with real-time updates
- **🐛 Debug Tools**: Built-in debugging to inspect extraction results
- **⚡ Fast Processing**: Local processing without external API dependencies

## 🚀 Quick Start

### Prerequisites
- Python 3.8+
- pip package manager

### Installation

1. **Clone or download** the project files
2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```
3. **Run the application**:
   ```bash
   python app.py
   ```
4. **Open your browser** and navigate to:
   ```
   http://127.0.0.1:8000
   ```

## 📋 How to Use

### Step 1: Upload Resume
1. Click "Upload Resume" section
2. Select a PDF resume file
3. Click "Upload Resume" button
4. Wait for upload confirmation

### Step 2: Analyze Resume
1. Go to "Resumes" tab
2. Find your uploaded resume (shows "⏳ Pending" status)
3. Click "Analyze Resume" button
4. Wait for analysis completion (status changes to "✓ Analyzed")

### Step 3: Add Job Description
1. Fill in "Job Title" and "Job Description" fields
2. Click "Add Job" button
3. Go to "Jobs" tab and click "Analyze Job"

### Step 4: Match Resume to Job
1. Go to "Matches" tab
2. Select analyzed resume and job from dropdowns
3. Click "Match" button
4. View compatibility score and analysis

### Step 5: Debug (Optional)
1. In "Matches" tab, select a resume
2. Click "Debug Resume" to see:
   - Raw extracted text from PDF
   - Detected skills, experience, education
   - Text processing results

## 🛠 Technical Details

### Architecture
- **Backend**: FastAPI (Python)
- **Frontend**: Vanilla HTML/CSS/JavaScript
- **PDF Processing**: pypdf library
- **Data Storage**: In-memory (no database required)
- **Pattern Matching**: Advanced regex for skill/education/experience extraction

### Supported Skills Detection
- **Programming Languages**: Python, Java, JavaScript, C++, PHP, etc.
- **Frameworks**: React, Angular, Vue, Django, Flask, Spring, etc.
- **Databases**: SQL, MongoDB, PostgreSQL, Redis, etc.
- **Tools**: Git, Docker, AWS, Kubernetes, etc.
- **Concepts**: Machine Learning, Data Analysis, Project Management, etc.

### Education Detection
- **Degrees**: B.Tech, M.Tech, MBA, PhD, B.Sc, M.Sc, etc.
- **Institutions**: Universities, Colleges, Institutes
- **Graduation Years**: Class of 20XX, Graduated 20XX

### Experience Detection
- **Years**: "5 years experience", "3+ years", etc.
- **Job Titles**: Software Engineer, Developer, Manager, etc.
- **Employment Periods**: "2020-2023", "Jan 2020 - Present", etc.

## 📁 Project Structure

```
resume_analyzer/
├── app.py                 # Main application file
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## 🔧 API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/` | Web dashboard interface |
| POST | `/upload_resume` | Upload PDF resume |
| POST | `/analyze_resume/{id}` | Analyze uploaded resume |
| POST | `/add_job` | Add job description |
| POST | `/analyze_job/{id}` | Analyze job requirements |
| POST | `/match/{resume_id}/{job_id}` | Match resume to job |
| GET | `/debug_resume/{id}` | Debug resume extraction |

## 📊 Matching Algorithm

The matching system uses skill overlap percentage:
- **Score Calculation**: `(Matched Skills / Required Skills) × 10`
- **Color Coding**: 
  - 🟢 Green (7-10): Excellent match
  - 🟡 Yellow (4-6): Good match
  - 🔴 Red (0-3): Poor match

## 🐛 Troubleshooting

### Common Issues

**Upload not working?**
- Ensure file is a valid PDF
- Check file size (should be reasonable)
- Look at terminal for error messages

**Poor extraction results?**
- Use "Debug Resume" to see raw extracted text
- Check if PDF has selectable text (not scanned image)
- Ensure resume follows standard format

**No skills detected?**
- Check if skills are spelled correctly in resume
- Skills detection is case-insensitive
- Add more common skill keywords to the skills list

### Debug Mode
Use the "Debug Resume" button to inspect:
- Raw text extracted from PDF
- Character count and text quality
- Specific patterns found by extraction algorithms

## 🔄 Dependencies

```txt
fastapi==0.104.1
uvicorn==0.24.0
pypdf==4.3.1
python-multipart==0.0.6
jinja2==3.1.2
```

## 🎯 Use Cases

- **HR Departments**: Quickly screen multiple resumes against job requirements
- **Recruitment Agencies**: Automate initial candidate filtering
- **Job Seekers**: Analyze how well their resume matches specific jobs
- **Career Counselors**: Help clients optimize their resumes for target roles

## 🚀 Future Enhancements

- Database persistence (SQLite/PostgreSQL)
- Bulk resume processing
- Advanced ML-based matching
- Resume scoring and suggestions
- Export functionality (PDF reports)
- User authentication and multi-tenancy

## 📝 License

This project is open source and available under the MIT License.

---

**Made with ❤️ using FastAPI and modern web technologies**