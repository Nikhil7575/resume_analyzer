# Simple in-memory storage
resumes = {}
jobs = {}
matches = {}
next_resume_id = 1
next_job_id = 1
next_match_id = 1

class Resume:
    def __init__(self, filename, content, skills, experience, education):
        global next_resume_id
        self.id = next_resume_id
        next_resume_id += 1
        self.filename = filename
        self.content = content
        self.skills = skills
        self.experience = experience
        self.education = education

class JobDescription:
    def __init__(self, title, description, required_skills):
        global next_job_id
        self.id = next_job_id
        next_job_id += 1
        self.title = title
        self.description = description
        self.required_skills = required_skills

class Match:
    def __init__(self, resume_id, job_id, score, justification):
        global next_match_id
        self.id = next_match_id
        next_match_id += 1
        self.resume_id = resume_id
        self.job_id = job_id
        self.score = score
        self.justification = justification
