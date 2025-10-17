from fastapi import APIRouter, UploadFile, File, Form, HTTPException
from app.models import resumes, jobs, matches, Resume, JobDescription, Match
from app.utils import parse_pdf, extract_data, match_resume_to_job, extract_job_skills
import json
import os

router = APIRouter()

@router.post("/upload_resume")
async def upload_resume(file: UploadFile = File(...)):
    if not file.filename.endswith('.pdf'):
        raise HTTPException(status_code=400, detail="Only PDF files are supported")
    
    content = await file.read()
    file_path = f"temp_{file.filename}"
    with open(file_path, "wb") as f:
        f.write(content)
    
    text = parse_pdf(file_path)
    data = extract_data(text)
    
    resume = Resume(
        filename=file.filename,
        content=text,
        skills=json.dumps(data['skills']),
        experience=json.dumps(data['experience']),
        education=json.dumps(data['education'])
    )
    resumes[resume.id] = resume
    
    os.remove(file_path)
    return {"id": resume.id, "message": "Resume uploaded and parsed"}

@router.post("/add_job")
async def add_job(title: str = Form(...), description: str = Form(...)):
    required_skills = extract_job_skills(description)
    
    job = JobDescription(
        title=title,
        description=description,
        required_skills=json.dumps(required_skills)
    )
    jobs[job.id] = job
    return {"id": job.id, "message": "Job added", "required_skills": required_skills}

@router.post("/match/{resume_id}/{job_id}")
async def match(resume_id: int, job_id: int):
    resume = resumes.get(resume_id)
    job = jobs.get(job_id)
    if not resume or not job:
        raise HTTPException(status_code=404, detail="Resume or Job not found")
    
    resume_data = {
        "skills": json.loads(resume.skills),
        "experience": json.loads(resume.experience),
        "education": json.loads(resume.education)
    }
    match_result = match_resume_to_job(resume_data, job.description)
    
    match_entry = Match(
        resume_id=resume_id,
        job_id=job_id,
        score=match_result['score'],
        justification=match_result['justification']
    )
    matches[match_entry.id] = match_entry
    return match_result

@router.get("/shortlist/{job_id}")
async def shortlist(job_id: int):
    job_matches = [m for m in matches.values() if m.job_id == job_id]
    job_matches.sort(key=lambda x: x.score, reverse=True)
    result = []
    for m in job_matches:
        resume = resumes.get(m.resume_id)
        if resume:
            result.append({
                "resume_id": m.resume_id,
                "filename": resume.filename,
                "score": m.score,
                "justification": m.justification
            })
    return result
