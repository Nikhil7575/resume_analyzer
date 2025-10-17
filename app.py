from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
import uvicorn
import json
import re
import os
from pypdf import PdfReader
from typing import Dict, List
import traceback

app = FastAPI(title="Smart Resume Screener")

# Storage
resumes = {}
jobs = {}
matches = {}
next_resume_id = 1
next_job_id = 1

def extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    skills = ['python', 'java', 'javascript', 'react', 'node.js', 'sql', 'html', 'css', 'git', 'docker', 'aws', 'angular', 'vue', 'mongodb', 'postgresql', 'django', 'flask', 'spring', 'laravel', 'express', 'fastapi', 'pandas', 'numpy', 'tensorflow', 'pytorch', 'machine learning', 'data analysis', 'project management']
    return [skill.title() for skill in skills if skill in text_lower]

def extract_experience(text: str) -> List[str]:
    text_lower = text.lower()
    experience = []
    
    # Years of experience patterns
    year_patterns = [
        r'(\d+)\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
        r'(\d+)\+?\s*(?:years?|yrs?)\s*(?:experience|exp)?',
        r'experience\s*:?\s*(\d+)\s*(?:years?|yrs?)',
        r'(\d+)\s*(?:years?|yrs?)\s*(?:in|of|working|work)',
        r'over\s*(\d+)\s*(?:years?|yrs?)'
    ]
    
    for pattern in year_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            experience.extend([f"{match} years" for match in matches])
    
    # Job titles and positions
    job_patterns = [
        r'(?:software\s+)?(?:engineer|developer|programmer|analyst|manager|lead|senior|junior|intern)',
        r'(?:full\s+stack|front\s+end|back\s+end|web|mobile)\s+developer',
        r'(?:data\s+scientist|data\s+analyst|business\s+analyst)',
        r'(?:project\s+manager|product\s+manager|team\s+lead)',
        r'(?:worked\s+as|position\s+as|role\s+as)\s+([\w\s]+)',
        r'(?:currently\s+working|presently\s+working|working\s+as)\s+([\w\s]+)'
    ]
    
    for pattern in job_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            if isinstance(matches[0], str):
                experience.extend([match.strip().title() for match in matches if len(match.strip()) > 2])
            else:
                experience.append(pattern.replace('(?:', '').replace(')', '').replace('\\s+', ' ').title())
    
    # Employment dates
    date_patterns = [
        r'(\d{4})\s*[-–]\s*(\d{4}|present|current)',
        r'(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{4}\s*[-–]\s*(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)\s+\d{4}',
        r'(\d{1,2}/\d{4})\s*[-–]\s*(\d{1,2}/\d{4}|present|current)'
    ]
    
    for pattern in date_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            experience.extend([f"{match[0]} to {match[1]}" for match in matches])
    
    return list(set(experience)) if experience else ['Not specified']

def extract_education(text: str) -> List[str]:
    text_lower = text.lower()
    education = []
    
    # Clean degree patterns
    degree_patterns = {
        r'\bb\.?tech\b|\bbtech\b': 'B.Tech',
        r'\bm\.?tech\b|\bmtech\b': 'M.Tech', 
        r'\bb\.?e\.?\b|\bbe\b': 'B.E',
        r'\bm\.?e\.?\b|\bme\b': 'M.E',
        r'\bb\.?sc\.?\b|\bbsc\b': 'B.Sc',
        r'\bm\.?sc\.?\b|\bmsc\b': 'M.Sc',
        r'\bb\.?com\b|\bbcom\b': 'B.Com',
        r'\bm\.?com\b|\bmcom\b': 'M.Com',
        r'\bb\.?a\.?\b|\bba\b': 'B.A',
        r'\bm\.?a\.?\b|\bma\b': 'M.A',
        r'\bmba\b': 'MBA',
        r'\bphd\b|\bph\.d\.?\b': 'PhD',
        r'\bdiploma\b': 'Diploma',
        r'\bcertificate\b': 'Certificate'
    }
    
    for pattern, degree_name in degree_patterns.items():
        if re.search(pattern, text_lower):
            education.append(degree_name)
    
    # Institution patterns - find proper university names
    institution_matches = re.findall(r'([A-Z][a-zA-Z\s]{10,50}(?:University|College|Institute))', text)
    for match in institution_matches:
        clean_match = match.strip()
        if len(clean_match) > 10:
            education.append(clean_match)
    
    # Graduation years
    grad_matches = re.findall(r'(?:graduated|class of|batch)\s*(?:in\s*)?(\d{4})', text_lower)
    for year in grad_matches:
        education.append(f"Graduated {year}")
    
    # Remove duplicates
    return list(dict.fromkeys(education)) if education else ['Not specified']

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return """
<!DOCTYPE html>
<html>
<head>
    <title>Smart Resume Screener</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: Arial, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; padding: 20px; }
        .container { max-width: 1200px; margin: 0 auto; }
        .header { text-align: center; color: white; margin-bottom: 30px; }
        .header h1 { font-size: 2.5rem; margin-bottom: 10px; }
        .dashboard { display: grid; grid-template-columns: 1fr 1fr; gap: 20px; margin-bottom: 30px; }
        .card { background: white; border-radius: 15px; padding: 25px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }
        .card h2 { color: #333; margin-bottom: 20px; }
        .form-group { margin-bottom: 15px; }
        .form-label { display: block; margin-bottom: 5px; font-weight: bold; color: #555; }
        .form-input { width: 100%; padding: 10px; border: 2px solid #ddd; border-radius: 8px; font-size: 1rem; }
        .form-input:focus { outline: none; border-color: #667eea; }
        .form-textarea { min-height: 100px; resize: vertical; }
        .btn { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 12px 25px; border-radius: 8px; font-size: 1rem; cursor: pointer; transition: all 0.3s; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 5px 15px rgba(102, 126, 234, 0.4); }
        .btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
        .results { background: white; border-radius: 15px; padding: 25px; box-shadow: 0 10px 30px rgba(0,0,0,0.1); }
        .tabs { display: flex; margin-bottom: 20px; }
        .tab { padding: 10px 20px; background: #f1f3f4; border: none; border-radius: 8px 8px 0 0; margin-right: 5px; cursor: pointer; }
        .tab.active { background: #667eea; color: white; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .result-item { background: #f8f9fa; border-radius: 10px; padding: 15px; margin-bottom: 10px; border-left: 4px solid #667eea; }
        .status-badge { padding: 4px 8px; border-radius: 12px; font-size: 0.8em; font-weight: bold; }
        .status-analyzed { background: #d4edda; color: #155724; }
        .status-pending { background: #fff3cd; color: #856404; }
        .loading { display: none; text-align: center; padding: 20px; }
        .spinner { border: 4px solid #f3f3f3; border-top: 4px solid #667eea; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 0 auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
        .match-controls { display: flex; gap: 10px; margin-bottom: 20px; align-items: center; }
        .select { padding: 8px 12px; border: 2px solid #ddd; border-radius: 8px; }
        .alert { padding: 10px; margin: 10px 0; border-radius: 5px; }
        .alert-success { background: #d4edda; color: #155724; border: 1px solid #c3e6cb; }
        .alert-error { background: #f8d7da; color: #721c24; border: 1px solid #f5c6cb; }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🧠 Smart Resume Screener</h1>
            <p>AI-Powered Resume Analysis & Job Matching</p>
        </div>
        
        <div id="alerts"></div>
        
        <div class="dashboard">
            <div class="card">
                <h2>📄 Upload Resume</h2>
                <div class="form-group">
                    <label class="form-label">Select PDF Resume</label>
                    <input type="file" id="resumeFile" class="form-input" accept=".pdf">
                </div>
                <button class="btn" onclick="uploadResume()" id="uploadBtn">
                    Upload Resume
                </button>
            </div>
            
            <div class="card">
                <h2>💼 Add Job Description</h2>
                <div class="form-group">
                    <label class="form-label">Job Title</label>
                    <input type="text" id="jobTitle" class="form-input" placeholder="e.g. Senior Python Developer">
                </div>
                <div class="form-group">
                    <label class="form-label">Job Description</label>
                    <textarea id="jobDesc" class="form-input form-textarea" placeholder="Enter job requirements and skills..."></textarea>
                </div>
                <button class="btn" onclick="addJob()" id="addJobBtn">
                    Add Job
                </button>
            </div>
        </div>
        
        <div class="results">
            <h2>📊 Results & Analytics</h2>
            
            <div class="tabs">
                <button class="tab active" onclick="showTab('resumes')">Resumes</button>
                <button class="tab" onclick="showTab('jobs')">Jobs</button>
                <button class="tab" onclick="showTab('matches')">Matches</button>
            </div>
            
            <div id="resumes-tab" class="tab-content active">
                <div id="resumesList">No resumes uploaded yet.</div>
            </div>
            
            <div id="jobs-tab" class="tab-content">
                <div id="jobsList">No jobs added yet.</div>
            </div>
            
            <div id="matches-tab" class="tab-content">
                <div class="match-controls">
                    <select id="resumeSelect" class="select">
                        <option value="">Select Resume</option>
                    </select>
                    <select id="jobSelect" class="select">
                        <option value="">Select Job</option>
                    </select>
                    <button class="btn" onclick="matchResumeJob()">Match</button>
                    <button class="btn" onclick="debugResume()" style="background: #6c757d;">Debug Resume</button>
                </div>
                <div id="debugResults"></div>
                <div id="matchResults">No matches yet.</div>
            </div>
            
            <div class="loading" id="loading">
                <div class="spinner"></div>
                <p>Processing...</p>
            </div>
        </div>
    </div>
    
    <script>
        let resumes = {};
        let jobs = {};
        
        function showAlert(message, type = 'success') {
            const alerts = document.getElementById('alerts');
            const alertClass = type === 'success' ? 'alert-success' : 'alert-error';
            alerts.innerHTML = `<div class="alert ${alertClass}">${message}</div>`;
            setTimeout(() => alerts.innerHTML = '', 5000);
        }
        
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tabName + '-tab').classList.add('active');
        }
        
        function showLoading() {
            document.getElementById('loading').style.display = 'block';
            document.getElementById('uploadBtn').disabled = true;
            document.getElementById('addJobBtn').disabled = true;
        }
        
        function hideLoading() {
            document.getElementById('loading').style.display = 'none';
            document.getElementById('uploadBtn').disabled = false;
            document.getElementById('addJobBtn').disabled = false;
        }
        
        async function uploadResume() {
            const fileInput = document.getElementById('resumeFile');
            const file = fileInput.files[0];
            
            if (!file) {
                showAlert('Please select a PDF file', 'error');
                return;
            }
            
            if (!file.name.toLowerCase().endsWith('.pdf')) {
                showAlert('Please select a PDF file only', 'error');
                return;
            }
            
            showLoading();
            const formData = new FormData();
            formData.append('file', file);
            
            try {
                const response = await fetch('/upload_resume', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Upload failed');
                }
                
                const result = await response.json();
                resumes[result.id] = {
                    id: result.id,
                    filename: result.filename,
                    analyzed: false,
                    skills: [],
                    experience: [],
                    education: []
                };
                
                updateResumesList();
                updateSelects();
                fileInput.value = '';
                showAlert(`Resume "${file.name}" uploaded successfully!`);
                
            } catch (error) {
                showAlert('Error uploading resume: ' + error.message, 'error');
            }
            
            hideLoading();
        }
        
        async function addJob() {
            const title = document.getElementById('jobTitle').value.trim();
            const description = document.getElementById('jobDesc').value.trim();
            
            if (!title || !description) {
                showAlert('Please fill in both job title and description', 'error');
                return;
            }
            
            showLoading();
            const formData = new FormData();
            formData.append('title', title);
            formData.append('description', description);
            
            try {
                const response = await fetch('/add_job', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    const errorData = await response.json();
                    throw new Error(errorData.detail || 'Failed to add job');
                }
                
                const result = await response.json();
                jobs[result.id] = {
                    id: result.id,
                    title: result.title,
                    description: description,
                    analyzed: false,
                    required_skills: []
                };
                
                updateJobsList();
                updateSelects();
                document.getElementById('jobTitle').value = '';
                document.getElementById('jobDesc').value = '';
                showAlert(`Job "${title}" added successfully!`);
                
            } catch (error) {
                showAlert('Error adding job: ' + error.message, 'error');
            }
            
            hideLoading();
        }
        
        async function analyzeResume(resumeId) {
            showLoading();
            try {
                const response = await fetch(`/analyze_resume/${resumeId}`, {
                    method: 'POST'
                });
                
                if (!response.ok) {
                    throw new Error('Analysis failed');
                }
                
                const result = await response.json();
                resumes[resumeId] = {...resumes[resumeId], ...result, analyzed: true};
                updateResumesList();
                updateSelects();
                showAlert('Resume analyzed successfully!');
                
            } catch (error) {
                showAlert('Error analyzing resume: ' + error.message, 'error');
            }
            hideLoading();
        }
        
        async function analyzeJob(jobId) {
            showLoading();
            try {
                const response = await fetch(`/analyze_job/${jobId}`, {
                    method: 'POST'
                });
                
                if (!response.ok) {
                    throw new Error('Analysis failed');
                }
                
                const result = await response.json();
                jobs[jobId] = {...jobs[jobId], ...result, analyzed: true};
                updateJobsList();
                updateSelects();
                showAlert('Job analyzed successfully!');
                
            } catch (error) {
                showAlert('Error analyzing job: ' + error.message, 'error');
            }
            hideLoading();
        }
        
        async function matchResumeJob() {
            const resumeId = document.getElementById('resumeSelect').value;
            const jobId = document.getElementById('jobSelect').value;
            
            if (!resumeId || !jobId) {
                showAlert('Please select both resume and job', 'error');
                return;
            }
            
            showLoading();
            try {
                const response = await fetch(`/match/${resumeId}/${jobId}`, {
                    method: 'POST'
                });
                
                if (!response.ok) {
                    throw new Error('Matching failed');
                }
                
                const result = await response.json();
                displayMatchResult(result, resumeId, jobId);
                showAlert('Match completed successfully!');
                
            } catch (error) {
                showAlert('Error matching: ' + error.message, 'error');
            }
            hideLoading();
        }
        
        function updateResumesList() {
            const list = document.getElementById('resumesList');
            if (Object.keys(resumes).length === 0) {
                list.innerHTML = 'No resumes uploaded yet.';
                return;
            }
            
            list.innerHTML = Object.values(resumes).map(r => {
                const statusBadge = r.analyzed ? 
                    '<span class="status-badge status-analyzed">✓ Analyzed</span>' :
                    '<span class="status-badge status-pending">⏳ Pending</span>';
                
                const analyzeBtn = !r.analyzed ? 
                    `<button class="btn" style="margin-top: 10px; padding: 8px 16px; font-size: 0.9em;" onclick="analyzeResume(${r.id})">Analyze Resume</button>` : '';
                
                return `
                    <div class="result-item">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h4>📄 ${r.filename}</h4>
                            ${statusBadge}
                        </div>
                        <p><strong>Skills:</strong> ${r.analyzed && r.skills ? r.skills.join(', ') || 'None found' : 'Not analyzed yet'}</p>
                        <p><strong>Experience:</strong> ${r.analyzed && r.experience ? r.experience.join(', ') + ' years' || 'Not specified' : 'Not analyzed yet'}</p>
                        <p><strong>Education:</strong> ${r.analyzed && r.education ? r.education.join(', ') || 'Not specified' : 'Not analyzed yet'}</p>
                        <p><strong>ID:</strong> ${r.id}</p>
                        ${analyzeBtn}
                    </div>
                `;
            }).join('');
        }
        
        function updateJobsList() {
            const list = document.getElementById('jobsList');
            if (Object.keys(jobs).length === 0) {
                list.innerHTML = 'No jobs added yet.';
                return;
            }
            
            list.innerHTML = Object.values(jobs).map(j => {
                const statusBadge = j.analyzed ? 
                    '<span class="status-badge status-analyzed">✓ Analyzed</span>' :
                    '<span class="status-badge status-pending">⏳ Pending</span>';
                
                const analyzeBtn = !j.analyzed ? 
                    `<button class="btn" style="margin-top: 10px; padding: 8px 16px; font-size: 0.9em;" onclick="analyzeJob(${j.id})">Analyze Job</button>` : '';
                
                return `
                    <div class="result-item">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h4>💼 ${j.title}</h4>
                            ${statusBadge}
                        </div>
                        <p style="margin-bottom: 10px;">${j.description.substring(0, 200)}${j.description.length > 200 ? '...' : ''}</p>
                        <p><strong>Required Skills:</strong> ${j.analyzed && j.required_skills ? j.required_skills.join(', ') || 'None found' : 'Not analyzed yet'}</p>
                        <p><strong>ID:</strong> ${j.id}</p>
                        ${analyzeBtn}
                    </div>
                `;
            }).join('');
        }
        
        function updateSelects() {
            const resumeSelect = document.getElementById('resumeSelect');
            const jobSelect = document.getElementById('jobSelect');
            
            const analyzedResumes = Object.values(resumes).filter(r => r.analyzed);
            const analyzedJobs = Object.values(jobs).filter(j => j.analyzed);
            
            resumeSelect.innerHTML = '<option value="">Select Analyzed Resume</option>' + 
                analyzedResumes.map(r => `<option value="${r.id}">${r.filename} ✓</option>`).join('');
            
            jobSelect.innerHTML = '<option value="">Select Analyzed Job</option>' + 
                analyzedJobs.map(j => `<option value="${j.id}">${j.title} ✓</option>`).join('');
        }
        
        function displayMatchResult(result, resumeId, jobId) {
            const resume = resumes[resumeId];
            const job = jobs[jobId];
            const matchResults = document.getElementById('matchResults');
            
            const scoreColor = result.score >= 7 ? '#28a745' : result.score >= 4 ? '#ffc107' : '#dc3545';
            
            matchResults.innerHTML = `
                <div class="result-item" style="border-left-color: ${scoreColor}">
                    <h4>📊 Match Result</h4>
                    <p><strong>Resume:</strong> ${resume.filename}</p>
                    <p><strong>Job:</strong> ${job.title}</p>
                    <p><strong>Score:</strong> <span style="color: ${scoreColor}; font-weight: bold; font-size: 1.2em">${result.score}/10</span></p>
                    <p><strong>Analysis:</strong> ${result.justification}</p>
                </div>
            ` + matchResults.innerHTML;
        }
        
        async function debugResume() {
            const resumeId = document.getElementById('resumeSelect').value;
            if (!resumeId) {
                showAlert('Please select a resume to debug', 'error');
                return;
            }
            
            try {
                const response = await fetch(`/debug_resume/${resumeId}`);
                const result = await response.json();
                
                document.getElementById('debugResults').innerHTML = `
                    <div class="result-item" style="border-left-color: #17a2b8;">
                        <h4>🐛 Debug Information</h4>
                        <p><strong>File:</strong> ${result.filename}</p>
                        <p><strong>Text Length:</strong> ${result.text_length} characters</p>
                        <p><strong>Raw Text Preview (first 500 chars):</strong></p>
                        <div style="background: #f8f9fa; padding: 10px; border-radius: 5px; font-family: monospace; font-size: 0.8em; max-height: 200px; overflow-y: auto; white-space: pre-wrap;">
                            ${result.raw_text.substring(0, 500)}${result.raw_text.length > 500 ? '...' : ''}
                        </div>
                        <p><strong>Extracted Skills:</strong> ${result.skills_found.join(', ') || 'None'}</p>
                        <p><strong>Extracted Experience:</strong> ${result.experience_found.join(', ') || 'None'}</p>
                        <p><strong>Extracted Education:</strong> ${result.education_found.join(', ') || 'None'}</p>
                    </div>
                `;
            } catch (error) {
                showAlert('Error debugging resume: ' + error.message, 'error');
            }
        }
    </script>
</body>
</html>
    """

@app.post("/upload_resume")
async def upload_resume(file: UploadFile = File(...)):
    global next_resume_id
    
    try:
        print(f"Uploading: {file.filename}")
        
        if not file.filename or not file.filename.lower().endswith('.pdf'):
            raise HTTPException(status_code=400, detail="Only PDF files are supported")
        
        content = await file.read()
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Empty file")
        
        temp_path = f"temp_{next_resume_id}.pdf"
        
        with open(temp_path, "wb") as f:
            f.write(content)
        
        reader = PdfReader(temp_path)
        text = ""
        for page in reader.pages:
            text += page.extract_text()
        
        if len(text.strip()) == 0:
            raise HTTPException(status_code=400, detail="Could not extract text from PDF")
        
        resume_data = {
            "id": next_resume_id,
            "filename": file.filename,
            "content": text,
            "analyzed": False,
            "skills": [],
            "experience": [],
            "education": []
        }
        
        resumes[next_resume_id] = resume_data
        result_id = next_resume_id
        next_resume_id += 1
        
        os.remove(temp_path)
        print(f"Resume {result_id} uploaded successfully")
        
        return {"id": result_id, "filename": file.filename, "analyzed": False}
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/analyze_resume/{resume_id}")
async def analyze_resume(resume_id: int):
    resume = resumes.get(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    text = resume["content"]
    skills = extract_skills(text)
    experience = extract_experience(text)
    education = extract_education(text)
    
    resume["skills"] = skills
    resume["experience"] = experience
    resume["education"] = education
    resume["analyzed"] = True
    
    return {"skills": skills, "experience": experience, "education": education}

@app.post("/add_job")
async def add_job(title: str = Form(...), description: str = Form(...)):
    global next_job_id
    
    job_data = {
        "id": next_job_id,
        "title": title,
        "description": description,
        "analyzed": False,
        "required_skills": []
    }
    
    jobs[next_job_id] = job_data
    result_id = next_job_id
    next_job_id += 1
    
    return {"id": result_id, "title": title, "analyzed": False}

@app.post("/analyze_job/{job_id}")
async def analyze_job(job_id: int):
    job = jobs.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    
    required_skills = extract_skills(job["description"])
    job["required_skills"] = required_skills
    job["analyzed"] = True
    
    return {"required_skills": required_skills}

@app.post("/match/{resume_id}/{job_id}")
async def match_resume_to_job(resume_id: int, job_id: int):
    resume = resumes.get(resume_id)
    job = jobs.get(job_id)
    
    if not resume or not job:
        raise HTTPException(status_code=404, detail="Resume or Job not found")
    
    if not resume["analyzed"] or not job["analyzed"]:
        raise HTTPException(status_code=400, detail="Both resume and job must be analyzed first")
    
    resume_skills = resume["skills"]
    job_skills = job["required_skills"]
    
    if not job_skills:
        score = 5.0
        justification = "No specific skills required"
    else:
        matched = [skill for skill in resume_skills if skill in job_skills]
        score = min(10, (len(matched) / len(job_skills)) * 10)
        justification = f"Matched {len(matched)}/{len(job_skills)} skills: {', '.join(matched) if matched else 'None'}"
    
    return {"score": round(score, 1), "justification": justification}

@app.get("/debug_resume/{resume_id}")
async def debug_resume(resume_id: int):
    resume = resumes.get(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return {
        "filename": resume["filename"],
        "raw_text": resume["content"],
        "text_length": len(resume["content"]),
        "skills_found": resume.get("skills", []),
        "experience_found": resume.get("experience", []),
        "education_found": resume.get("education", [])
    }

if __name__ == "__main__":
    print("🚀 Starting Smart Resume Screener")
    print("📍 Open: http://127.0.0.1:8000")
    uvicorn.run(app, host="127.0.0.1", port=8000)