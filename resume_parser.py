import PyPDF2
import spacy
import re

# Load the spacy english model
try:
    nlp = spacy.load("en_core_web_sm")
except OSError:
    print("Warning: en_core_web_sm not found. NER will be disabled.")
    nlp = None

SKILLS_DB = {
    'python', 'java', 'c++', 'javascript', 'react', 'node.js', 'sql', 'mysql', 
    'mongodb', 'aws', 'docker', 'machine learning', 'data analysis', 'dbms',
    'oops', 'html', 'css', 'django', 'flask', 'git'
}

def parse_resume(file_path_or_file_obj):
    """
    Parses a PDF resume, extracts skills, and uses spaCy NER to find Organizations and Dates.
    """
    text = ""
    try:
        reader = PyPDF2.PdfReader(file_path_or_file_obj)
        for page in reader.pages:
            extracted = page.extract_text()
            if extracted:
                text += extracted + " "
    except Exception as e:
        print(f"Error reading PDF: {e}")
        return [], [], []

    # 1. Skill Extraction
    text_lower = text.lower()
    text_clean = re.sub(r'[^a-z0-9\s+.]', ' ', text_lower)
    tokens = set(text_clean.split())
    
    found_skills = []
    for skill in SKILLS_DB:
        if " " in skill:
            if skill in text_clean:
                found_skills.append(skill)
        else:
            if skill in tokens:
                found_skills.append(skill)
                
    # 2. Advanced NER Extraction (Companies & Years)
    organizations = set()
    dates = set()
    if nlp:
        # Use the original case text for better NER
        doc = nlp(text)
        for ent in doc.ents:
            if ent.label_ == "ORG":
                organizations.add(ent.text.strip())
            elif ent.label_ == "DATE":
                dates.add(ent.text.strip())
                
    return list(found_skills), list(organizations)[:5], list(dates)[:5]
