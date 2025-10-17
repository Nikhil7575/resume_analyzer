import json
import re
from pypdf import PdfReader
from typing import Dict, List

def parse_pdf(file_path: str) -> str:
    reader = PdfReader(file_path)
    text = ""
    for page in reader.pages:
        text += page.extract_text()
    return text

def extract_data(text: str) -> Dict[str, List[str]]:
    text_lower = text.lower()
    
    # Common skills keywords
    skills_keywords = ['python', 'java', 'javascript', 'react', 'node.js', 'sql', 'html', 'css', 'git', 'docker', 'aws', 'machine learning', 'data analysis', 'project management']
    skills = [skill for skill in skills_keywords if skill in text_lower]
    
    # Extract experience (years mentioned)
    exp_pattern = r'(\d+)\s*(?:years?|yrs?)'
    experience = re.findall(exp_pattern, text_lower)
    
    # Extract education (degree keywords)
    edu_keywords = ['bachelor', 'master', 'phd', 'degree', 'university', 'college', 'mba', 'btech', 'mtech']
    education = [edu for edu in edu_keywords if edu in text_lower]
    
    return {"skills": skills, "experience": experience, "education": education}

def extract_job_skills(job_desc: str) -> List[str]:
    job_lower = job_desc.lower()
    skills_keywords = ['python', 'java', 'javascript', 'react', 'node.js', 'sql', 'html', 'css', 'git', 'docker', 'aws', 'machine learning', 'data analysis', 'project management']
    return [skill for skill in skills_keywords if skill in job_lower]

def match_resume_to_job(resume_data: Dict, job_desc: str) -> Dict:
    job_skills = extract_job_skills(job_desc)
    resume_skills = resume_data.get('skills', [])
    
    if not job_skills:
        return {"score": 5, "justification": "No specific skills required"}
    
    matched_skills = [skill for skill in resume_skills if skill in job_skills]
    score = min(10, (len(matched_skills) / len(job_skills)) * 10)
    
    justification = f"Matched {len(matched_skills)}/{len(job_skills)} required skills: {', '.join(matched_skills) if matched_skills else 'None'}"
    
    return {"score": round(score, 1), "justification": justification}
