from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
import uvicorn
import json
import re
import os
from pypdf import PdfReader
from typing import Dict, List

app = FastAPI(title="Smart Resume Screener")

# Storage
resumes = {}
jobs = {}
matches = {}
next_resume_id = 1
next_job_id = 1
next_match_id = 1

def extract_skills(text: str) -> List[str]:
    text_lower = text.lower()
    skills_keywords = [
        'python', 'java', 'javascript', 'react', 'node.js', 'sql', 'html', 'css', 'git', 'docker', 'aws', 
        'machine learning', 'data analysis', 'project management', 'angular', 'vue', 'mongodb', 'postgresql', 
        'redis', 'kubernetes', 'tensorflow', 'pytorch', 'c++', 'c#', 'php', 'ruby', 'go', 'rust', 'swift',
        'flutter', 'django', 'flask', 'spring', 'laravel', 'express', 'fastapi', 'pandas', 'numpy', 'scikit-learn'
    ]
    found_skills = []
    for skill in skills_keywords:
        if skill in text_lower:
            found_skills.append(skill.title())
    return found_skills

def extract_experience(text: str) -> List[str]:
    text_lower = text.lower()
    experience_info = []
    
    # Pattern for years of experience
    exp_patterns = [
        r'(\d+)\s*(?:years?|yrs?)\s*(?:of\s*)?(?:experience|exp)',
        r'(\d+)\+?\s*(?:years?|yrs?)',
        r'experience\s*:?\s*(\d+)\s*(?:years?|yrs?)',
        r'(\d+)\s*(?:years?|yrs?)\s*in'
    ]
    
    for pattern in exp_patterns:
        matches = re.findall(pattern, text_lower)
        experience_info.extend(matches)
    
    # Look for job titles and companies
    job_patterns = [
        r'(?:software\s+)?(?:engineer|developer|programmer|analyst|manager|lead|senior|junior)',
        r'(?:worked\s+at|employed\s+at|position\s+at)\s+([\w\s]+)',
        r'(\d{4})\s*[-–]\s*(\d{4}|present|current)'
    ]
    
    for pattern in job_patterns:
        matches = re.findall(pattern, text_lower)
        if matches:
            experience_info.extend([str(m) for m in matches if str(m).strip()])
    
    return list(set(experience_info)) if experience_info else ['Not specified']

def extract_education(text: str) -> List[str]:
    text_lower = text.lower()
    education_info = []
    
    # Degree patterns
    degree_patterns = [
        r'(bachelor[\w\s]*(?:degree|of|in)?[\w\s]*)',
        r'(master[\w\s]*(?:degree|of|in)?[\w\s]*)',
        r'(phd|ph\.d\.?|doctorate)[\w\s]*',
        r'(mba|m\.b\.a\.?)[\w\s]*',
        r'(b\.?tech|btech|b\.?e\.?|be)[\w\s]*',
        r'(m\.?tech|mtech|m\.?e\.?|me)[\w\s]*',
        r'(b\.?sc\.?|bsc|bachelor of science)[\w\s]*',
        r'(m\.?sc\.?|msc|master of science)[\w\s]*',
        r'(b\.?a\.?|ba|bachelor of arts)[\w\s]*',
        r'(m\.?a\.?|ma|master of arts)[\w\s]*',
        r'(diploma)[\w\s]*'
    ]
    
    for pattern in degree_patterns:
        matches = re.findall(pattern, text_lower)
        education_info.extend([match.strip().title() for match in matches if match.strip()])
    
    # University/College patterns
    institution_patterns = [
        r'(university|college|institute|school)\s+of\s+([\w\s]+)',
        r'([\w\s]+)\s+(university|college|institute)',
        r'graduated\s+from\s+([\w\s]+)',
        r'studied\s+at\s+([\w\s]+)'
    ]
    
    for pattern in institution_patterns:
        matches = re.findall(pattern, text_lower)
        for match in matches:
            if isinstance(match, tuple):
                education_info.extend([m.strip().title() for m in match if m.strip() and len(m.strip()) > 2])
            else:
                if match.strip() and len(match.strip()) > 2:
                    education_info.append(match.strip().title())
    
    # Remove common words that aren't educational info
    filtered_education = []
    exclude_words = ['of', 'in', 'from', 'at', 'the', 'and', 'or', 'with']
    
    for edu in education_info:
        if edu.lower() not in exclude_words and len(edu) > 2:
            filtered_education.append(edu)
    
    return list(set(filtered_education)) if filtered_education else ['Not specified']

def match_resume_job(resume_skills: List[str], job_skills: List[str]) -> Dict:
    if not job_skills:
        return {"score": 5.0, "justification": "No specific skills required"}
    
    matched = [skill for skill in resume_skills if skill in job_skills]
    score = min(10, (len(matched) / len(job_skills)) * 10)
    justification = f"Matched {len(matched)}/{len(job_skills)} skills: {', '.join(matched) if matched else 'None'}"
    return {"score": round(score, 1), "justification": justification}

@app.get("/", response_class=HTMLResponse)
async def dashboard():
    return """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Smart Resume Screener</title>
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.0.0/css/all.min.css" rel="stylesheet">
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); min-height: 100vh; }
        .container { max-width: 1200px; margin: 0 auto; padding: 20px; }
        .header { text-align: center; color: white; margin-bottom: 40px; }
        .header h1 { font-size: 3rem; margin-bottom: 10px; text-shadow: 2px 2px 4px rgba(0,0,0,0.3); }
        .header p { font-size: 1.2rem; opacity: 0.9; }
        .dashboard { display: grid; grid-template-columns: 1fr 1fr; gap: 30px; margin-bottom: 40px; }
        .card { background: white; border-radius: 20px; padding: 30px; box-shadow: 0 20px 40px rgba(0,0,0,0.1); transition: transform 0.3s ease; }
        .card:hover { transform: translateY(-5px); }
        .card-header { display: flex; align-items: center; margin-bottom: 25px; }
        .card-icon { font-size: 2rem; margin-right: 15px; color: #667eea; }
        .card-title { font-size: 1.5rem; font-weight: 600; color: #333; }
        .form-group { margin-bottom: 20px; }
        .form-label { display: block; margin-bottom: 8px; font-weight: 500; color: #555; }
        .form-input { width: 100%; padding: 12px 16px; border: 2px solid #e1e5e9; border-radius: 10px; font-size: 1rem; transition: border-color 0.3s ease; }
        .form-input:focus { outline: none; border-color: #667eea; }
        .form-textarea { min-height: 120px; resize: vertical; }
        .btn { background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border: none; padding: 12px 30px; border-radius: 10px; font-size: 1rem; font-weight: 600; cursor: pointer; transition: all 0.3s ease; }
        .btn:hover { transform: translateY(-2px); box-shadow: 0 10px 20px rgba(102, 126, 234, 0.3); }
        .btn:disabled { opacity: 0.6; cursor: not-allowed; transform: none; }
        .status-badge { display: inline-block; padding: 4px 12px; border-radius: 20px; font-size: 0.8em; font-weight: 600; }
        .status-analyzed { background: #d4edda; color: #155724; }
        .status-pending { background: #fff3cd; color: #856404; }
        .results { background: white; border-radius: 20px; padding: 30px; box-shadow: 0 20px 40px rgba(0,0,0,0.1); }
        .results-header { display: flex; align-items: center; margin-bottom: 25px; }
        .results-title { font-size: 1.5rem; font-weight: 600; color: #333; }
        .result-item { background: #f8f9fa; border-radius: 10px; padding: 20px; margin-bottom: 15px; border-left: 4px solid #667eea; }
        .tabs { display: flex; margin-bottom: 20px; }
        .tab { padding: 10px 20px; background: #f1f3f4; border: none; border-radius: 10px 10px 0 0; margin-right: 5px; cursor: pointer; }
        .tab.active { background: #667eea; color: white; }
        .tab-content { display: none; }
        .tab-content.active { display: block; }
        .match-section { margin-top: 30px; }
        .match-controls { display: flex; gap: 10px; margin-bottom: 20px; }
        .select { padding: 8px 12px; border: 2px solid #e1e5e9; border-radius: 8px; }
        .loading { display: none; text-align: center; padding: 20px; }
        .spinner { border: 4px solid #f3f3f3; border-top: 4px solid #667eea; border-radius: 50%; width: 40px; height: 40px; animation: spin 1s linear infinite; margin: 0 auto; }
        @keyframes spin { 0% { transform: rotate(0deg); } 100% { transform: rotate(360deg); } }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1><i class="fas fa-brain"></i> Smart Resume Screener</h1>
            <p>AI-Powered Resume Analysis & Job Matching</p>
        </div>
        
        <div class="dashboard">
            <div class="card">
                <div class="card-header">
                    <i class="fas fa-file-upload card-icon"></i>
                    <h2 class="card-title">Upload Resume</h2>
                </div>
                <div class="form-group">
                    <label class="form-label">Select PDF Resume</label>
                    <input type="file" id="resumeFile" class="form-input" accept=".pdf">
                </div>
                <button class="btn" onclick="uploadResume()" id="uploadBtn">
                    <i class="fas fa-upload"></i> Upload Resume
                </button>
            </div>
            
            <div class="card">
                <div class="card-header">
                    <i class="fas fa-briefcase card-icon"></i>
                    <h2 class="card-title">Add Job Description</h2>
                </div>
                <div class="form-group">
                    <label class="form-label">Job Title</label>
                    <input type="text" id="jobTitle" class="form-input" placeholder="e.g. Senior Python Developer">
                </div>
                <div class="form-group">
                    <label class="form-label">Job Description</label>
                    <textarea id="jobDesc" class="form-input form-textarea" placeholder="Enter detailed job requirements, skills, and responsibilities..."></textarea>
                </div>
                <button class="btn" onclick="addJob()" id="addJobBtn">
                    <i class="fas fa-plus"></i> Add Job
                </button>
            </div>
        </div>
        
        <div class="results">
            <div class="results-header">
                <i class="fas fa-chart-line card-icon"></i>
                <h2 class="results-title">Results & Analytics</h2>
            </div>
            
            <div class="tabs">
                <button class="tab active" onclick="showTab('resumes')">Resumes</button>
                <button class="tab" onclick="showTab('jobs')">Jobs</button>
                <button class="tab" onclick="showTab('matches')">Matches</button>
            </div>
            
            <div id="resumes-tab" class="tab-content active">
                <div id="resumesList"></div>
            </div>
            
            <div id="jobs-tab" class="tab-content">
                <div id="jobsList"></div>
            </div>
            
            <div id="matches-tab" class="tab-content">
                <div class="match-section">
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
                    <div id="matchResults"></div>
                    <div id="debugResults"></div>
                </div>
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
        
        function showTab(tabName) {
            document.querySelectorAll('.tab').forEach(t => t.classList.remove('active'));
            document.querySelectorAll('.tab-content').forEach(t => t.classList.remove('active'));
            event.target.classList.add('active');
            document.getElementById(tabName + '-tab').classList.add('active');
        }
        
        function showLoading() {
            const loading = document.getElementById('loading');
            if (loading) loading.style.display = 'block';
            
            // Disable buttons during loading
            const uploadBtn = document.getElementById('uploadBtn');
            const addJobBtn = document.getElementById('addJobBtn');
            if (uploadBtn) uploadBtn.disabled = true;
            if (addJobBtn) addJobBtn.disabled = true;
        }
        
        function hideLoading() {
            const loading = document.getElementById('loading');
            if (loading) loading.style.display = 'none';
            
            // Re-enable buttons
            const uploadBtn = document.getElementById('uploadBtn');
            const addJobBtn = document.getElementById('addJobBtn');
            if (uploadBtn) uploadBtn.disabled = false;
            if (addJobBtn) addJobBtn.disabled = false;
        }
        
        async function uploadResume() {
            const fileInput = document.getElementById('resumeFile');
            const file = fileInput.files[0];
            
            if (!file) {
                alert('Please select a PDF file');
                return;
            }
            
            if (!file.name.toLowerCase().endsWith('.pdf')) {
                alert('Please select a PDF file only');
                return;
            }
            
            console.log('Uploading file:', file.name);
            showLoading();
            
            const formData = new FormData();
            formData.append('file', file);
            
            try {
                const response = await fetch('/upload_resume', {
                    method: 'POST',
                    body: formData
                });
                
                if (!response.ok) {
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                const result = await response.json();
                console.log('Upload result:', result);
                
                resumes[result.id] = {
                    id: result.id, 
                    filename: result.filename || file.name, 
                    analyzed: result.analyzed || false,
                    skills: [],
                    experience: [],
                    education: []
                };
                
                updateResumesList();
                updateSelects();
                fileInput.value = '';
                
                alert(`Resume "${file.name}" uploaded successfully! Click "Analyze Resume" to process it.`);
                
            } catch (error) {
                console.error('Upload error:', error);
                alert('Error uploading resume: ' + error.message);
            }
            
            hideLoading();
        }
        
        async function addJob() {
            const titleInput = document.getElementById('jobTitle');
            const descInput = document.getElementById('jobDesc');
            const title = titleInput.value.trim();
            const description = descInput.value.trim();
            
            if (!title || !description) {
                alert('Please fill in both job title and description');
                return;
            }
            
            console.log('Adding job:', title);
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
                    throw new Error(`HTTP error! status: ${response.status}`);
                }
                
                const result = await response.json();
                console.log('Job result:', result);
                
                jobs[result.id] = {
                    id: result.id, 
                    title: result.title || title, 
                    description: description,
                    analyzed: result.analyzed || false,
                    required_skills: []
                };
                
                updateJobsList();
                updateSelects();
                titleInput.value = '';
                descInput.value = '';
                
                alert(`Job "${title}" added successfully! Click "Analyze Job" to process it.`);
                
            } catch (error) {
                console.error('Job error:', error);
                alert('Error adding job: ' + error.message);
            }
            
            hideLoading();
        }
        
        async function matchResumeJob() {
            const resumeId = document.getElementById('resumeSelect').value;
            const jobId = document.getElementById('jobSelect').value;
            
            if (!resumeId || !jobId) {
                alert('Please select both analyzed resume and job');
                return;
            }
            
            const resume = resumes[resumeId];
            const job = jobs[jobId];
            
            if (!resume.analyzed || !job.analyzed) {
                alert('Both resume and job must be analyzed before matching');
                return;
            }
            
            showLoading();
            try {
                const response = await fetch(`/match/${resumeId}/${jobId}`, {
                    method: 'POST'
                });
                const result = await response.json();
                displayMatchResult(result, resumeId, jobId);
            } catch (error) {
                alert('Error matching resume to job');
            }
            hideLoading();
        }
        
        async function analyzeResume(resumeId) {
            showLoading();
            try {
                const response = await fetch(`/analyze_resume/${resumeId}`, {
                    method: 'POST'
                });
                const result = await response.json();
                resumes[resumeId] = {...resumes[resumeId], ...result, analyzed: true};
                updateResumesList();
                updateSelects();
            } catch (error) {
                alert('Error analyzing resume');
            }
            hideLoading();
        }
        
        async function analyzeJob(jobId) {
            showLoading();
            try {
                const response = await fetch(`/analyze_job/${jobId}`, {
                    method: 'POST'
                });
                const result = await response.json();
                jobs[jobId] = {...jobs[jobId], ...result, analyzed: true};
                updateJobsList();
                updateSelects();
            } catch (error) {
                alert('Error analyzing job');
            }
            hideLoading();
        }
        
        function updateResumesList() {
            const list = document.getElementById('resumesList');
            list.innerHTML = Object.values(resumes).map(r => {
                const statusBadge = r.analyzed ? 
                    '<span style="background: #28a745; color: white; padding: 4px 8px; border-radius: 12px; font-size: 0.8em;">✓ Analyzed</span>' :
                    '<span style="background: #ffc107; color: black; padding: 4px 8px; border-radius: 12px; font-size: 0.8em;">⏳ Pending</span>';
                
                const analyzeBtn = !r.analyzed ? 
                    `<button class="btn" style="margin-top: 10px; padding: 8px 16px; font-size: 0.9em;" onclick="analyzeResume(${r.id})"><i class="fas fa-search"></i> Analyze Resume</button>` : '';
                
                return `
                    <div class="result-item">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h4><i class="fas fa-file-pdf"></i> ${r.filename}</h4>
                            ${statusBadge}
                        </div>
                        <p><strong>Skills:</strong> ${r.analyzed && r.skills ? r.skills.join(', ') || 'None found' : 'Not analyzed yet'}</p>
                        <p><strong>Experience:</strong> ${r.analyzed && r.experience ? r.experience.join(', ') || 'Not specified' : 'Not analyzed yet'}</p>
                        <p><strong>Education:</strong> ${r.analyzed && r.education ? r.education.join(', ') || 'Not specified' : 'Not analyzed yet'}</p>
                        <p><strong>ID:</strong> ${r.id}</p>
                        ${analyzeBtn}
                    </div>
                `;
            }).join('');
        }
        
        function updateJobsList() {
            const list = document.getElementById('jobsList');
            list.innerHTML = Object.values(jobs).map(j => {
                const statusBadge = j.analyzed ? 
                    '<span style="background: #28a745; color: white; padding: 4px 8px; border-radius: 12px; font-size: 0.8em;">✓ Analyzed</span>' :
                    '<span style="background: #ffc107; color: black; padding: 4px 8px; border-radius: 12px; font-size: 0.8em;">⏳ Pending</span>';
                
                const analyzeBtn = !j.analyzed ? 
                    `<button class="btn" style="margin-top: 10px; padding: 8px 16px; font-size: 0.9em;" onclick="analyzeJob(${j.id})"><i class="fas fa-search"></i> Analyze Job</button>` : '';
                
                return `
                    <div class="result-item">
                        <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 10px;">
                            <h4><i class="fas fa-briefcase"></i> ${j.title}</h4>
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
        
        async function debugResume() {
            const resumeId = document.getElementById('resumeSelect').value;
            if (!resumeId) return alert('Please select a resume to debug');
            
            try {
                const response = await fetch(`/debug_resume/${resumeId}`);
                const result = await response.json();
                
                document.getElementById('debugResults').innerHTML = `
                    <div class="result-item" style="border-left-color: #17a2b8;">
                        <h4><i class="fas fa-bug"></i> Debug Information</h4>
                        <p><strong>File:</strong> ${result.filename}</p>
                        <p><strong>Text Length:</strong> ${result.text_length} characters</p>
                        <p><strong>Raw Text Preview:</strong></p>
                        <div style="background: #f8f9fa; padding: 10px; border-radius: 5px; font-family: monospace; font-size: 0.9em; max-height: 200px; overflow-y: auto;">
                            ${result.raw_text.replace(/\n/g, '<br>')}
                        </div>
                        <p><strong>Extracted Skills:</strong> ${result.skills_found.join(', ') || 'None'}</p>
                        <p><strong>Extracted Experience:</strong> ${result.experience_found.join(', ') || 'None'}</p>
                        <p><strong>Extracted Education:</strong> ${result.education_found.join(', ') || 'None'}</p>
                    </div>
                `;
            } catch (error) {
                alert('Error debugging resume');
            }
        }
        
        function displayMatchResult(result, resumeId, jobId) {
            const resume = resumes[resumeId];
            const job = jobs[jobId];
            const matchResults = document.getElementById('matchResults');
            
            const scoreColor = result.score >= 7 ? '#28a745' : result.score >= 4 ? '#ffc107' : '#dc3545';
            
            matchResults.innerHTML = `
                <div class="result-item" style="border-left-color: ${scoreColor}">
                    <h4><i class="fas fa-chart-bar"></i> Match Result</h4>
                    <p><strong>Resume:</strong> ${resume.filename}</p>
                    <p><strong>Job:</strong> ${job.title}</p>
                    <p><strong>Score:</strong> <span style="color: ${scoreColor}; font-weight: bold; font-size: 1.2em">${result.score}/10</span></p>
                    <p><strong>Analysis:</strong> ${result.justification}</p>
                </div>
            ` + matchResults.innerHTML;
        }
    </script>
</body>
</html>
    """

@app.post("/upload_resume")
async def upload_resume(file: UploadFile = File(...)):
    global next_resume_id
    
    print(f"Received file: {file.filename}, content_type: {file.content_type}")
    
    if not file.filename or not file.filename.lower().endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    try:
        content = await file.read()
        print(f"File size: {len(content)} bytes")
        
        if len(content) == 0:
            raise HTTPException(status_code=400, detail="Empty file uploaded")
        
        temp_path = f"temp_{next_resume_id}_{file.filename}"
        
        with open(temp_path, "wb") as f:
            f.write(content)
        
        print(f"Saved to: {temp_path}")
        
        try:
            reader = PdfReader(temp_path)
            text = ""
            for i, page in enumerate(reader.pages):
                page_text = page.extract_text()
                text += page_text
                print(f"Page {i+1} extracted {len(page_text)} characters")
            
            print(f"Total extracted text: {len(text)} characters")
            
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
            
            print(f"Resume stored with ID: {result_id}")
            
            return {
                "id": result_id, 
                "filename": file.filename, 
                "analyzed": False,
                "message": "Resume uploaded successfully"
            }
            
        except Exception as pdf_error:
            print(f"PDF processing error: {pdf_error}")
            raise HTTPException(status_code=400, detail=f"Error processing PDF: {str(pdf_error)}")
            
    except HTTPException:
        raise
    except Exception as e:
        print(f"Upload error: {e}")
        raise HTTPException(status_code=500, detail=f"Upload failed: {str(e)}")
    
    finally:
        # Clean up temp file
        try:
            if 'temp_path' in locals() and os.path.exists(temp_path):
                os.remove(temp_path)
                print(f"Cleaned up: {temp_path}")
        except Exception as cleanup_error:
            print(f"Cleanup error: {cleanup_error}")

@app.post("/analyze_resume/{resume_id}")
async def analyze_resume(resume_id: int):
    resume = resumes.get(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    if resume["analyzed"]:
        return {"message": "Already analyzed", "data": resume}
    
    # Perform analysis
    text = resume["content"]
    skills = extract_skills(text)
    experience = extract_experience(text)
    education = extract_education(text)
    
    # Update resume with analysis
    resume["skills"] = skills
    resume["experience"] = experience
    resume["education"] = education
    resume["analyzed"] = True
    
    return {
        "message": "Analysis completed",
        "skills": skills,
        "experience": experience,
        "education": education
    }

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
    
    if job["analyzed"]:
        return {"message": "Already analyzed", "data": job}
    
    # Perform analysis
    required_skills = extract_skills(job["description"])
    job["required_skills"] = required_skills
    job["analyzed"] = True
    
    return {
        "message": "Analysis completed",
        "required_skills": required_skills
    }

@app.post("/match/{resume_id}/{job_id}")
async def match_resume_to_job(resume_id: int, job_id: int):
    resume = resumes.get(resume_id)
    job = jobs.get(job_id)
    
    if not resume or not job:
        raise HTTPException(status_code=404, detail="Resume or Job not found")
    
    result = match_resume_job(resume["skills"], job["required_skills"])
    
    match_data = {
        "id": next_match_id,
        "resume_id": resume_id,
        "job_id": job_id,
        "score": result["score"],
        "justification": result["justification"]
    }
    
    matches[next_match_id] = match_data
    
    return result

@app.get("/shortlist/{job_id}")
async def get_shortlist(job_id: int):
    job_matches = [m for m in matches.values() if m["job_id"] == job_id]
    job_matches.sort(key=lambda x: x["score"], reverse=True)
    
    result = []
    for match in job_matches:
        resume = resumes.get(match["resume_id"])
        if resume:
            result.append({
                "resume_id": match["resume_id"],
                "filename": resume["filename"],
                "score": match["score"],
                "justification": match["justification"]
            })
    
    return result

@app.get("/debug_resume/{resume_id}")
async def debug_resume(resume_id: int):
    resume = resumes.get(resume_id)
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return {
        "filename": resume["filename"],
        "raw_text": resume["content"][:1000] + "..." if len(resume["content"]) > 1000 else resume["content"],
        "text_length": len(resume["content"]),
        "skills_found": resume.get("skills", []),
        "experience_found": resume.get("experience", []),
        "education_found": resume.get("education", [])
    }

if __name__ == "__main__":
    print("=" * 50)
    print("Smart Resume Screener Server")
    print("=" * 50)
    print("Server starting at http://127.0.0.1:8000")
    print("Open your browser and navigate to the URL above")
    print("=" * 50)
    uvicorn.run(app, host="127.0.0.1", port=8000, log_level="info")