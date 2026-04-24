import os
from groq import Groq
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity
from functools import lru_cache

# ── Embedding model ─────────────────────────────────────────────
EMBEDDING_MODEL_NAME = "all-MiniLM-L6-v2"
_embedding_model = None

def get_embedding_model() -> SentenceTransformer:
    global _embedding_model
    if _embedding_model is None:
        _embedding_model = SentenceTransformer(EMBEDDING_MODEL_NAME)
    return _embedding_model


# ── Cached Embeddings (performance boost) ───────────────────────
@lru_cache(maxsize=100)
def get_embedding(text: str):
    model = get_embedding_model()
    return model.encode(text)


# ── ATS Score ──────────────────────────────────────────────────
def compute_ats_score(resume_text: str, job_description: str) -> float:
    emb1 = get_embedding(resume_text)
    emb2 = get_embedding(job_description)

    score = cosine_similarity([emb1], [emb2])[0][0]
    return round(float(score) * 100, 2)


# ── RAG (chunk + retrieve best parts) ────────────────────
def split_text(text: str, chunk_size: int = 200):
    words = text.split()
    chunks = []

    for i in range(0, len(words), chunk_size):
        chunks.append(" ".join(words[i:i + chunk_size]))

    return chunks


def get_best_chunks(resume_text: str, job_description: str, top_k: int = 2):
    chunks = split_text(resume_text)
    jd_emb = get_embedding(job_description)

    scored_chunks = []

    for chunk in chunks:
        chunk_emb = get_embedding(chunk)
        score = cosine_similarity([chunk_emb], [jd_emb])[0][0]
        scored_chunks.append((chunk, score))

    scored_chunks.sort(key=lambda x: x[1], reverse=True)

    best_chunks = [c[0] for c in scored_chunks[:top_k]]
    return " ".join(best_chunks)


# ── LLM Analysis via Groq (with RAG) ────────────────────────────
def analyze_with_llm(resume_text: str, job_description: str, groq_api_key: str) -> dict:
    client = Groq(api_key=groq_api_key)

    # 🔥 RAG step (only send relevant parts)
    context = get_best_chunks(resume_text, job_description)

    prompt = f"""You are a senior AI recruiter.

    Your task is to deeply analyze a candidate’s resume against a job description.

    STRICT RULES:
    - You MUST generate ALL 3 sections
    - Do NOT skip any section
    - Be specific and technical
    - Do NOT give generic advice
    - Even if unsure, still generate 5 interview questions

    Return EXACT format:

    SKILL GAPS:
    - point 1
    - point 2

    IMPROVEMENTS:
    - point 1
    - point 2

    INTERVIEW QUESTIONS:
    - question 1
    - question 2
    - question 3
    - question 4
    - question 5

    --- RESUME CONTEXT ---
    {context}

    --- JOB DESCRIPTION ---
    {job_description[:1500]}
    """
    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=600,
        temperature=0.2,
    )

    raw_text = response.choices[0].message.content
    return _parse_llm_response(raw_text)

# ── Resume Improve ─────────────────────────────────────────────

def improve_resume(resume_text: str, job_description: str, groq_api_key: str):
    client = Groq(api_key=groq_api_key)

    context = resume_text

    prompt = f"""You are an expert resume writer.

    Rewrite the resume to improve clarity, structure, and alignment with the job description.

    =====================
    STRICT OUTPUT RULES
    =====================
    - Output ONLY the final resume (no explanations, no notes)
    - Do NOT add or remove information
    - Do NOT add fake skills, tools, or experience
    - Improve wording only
    - Keep content concise and professional

    =====================
    FORMATTING RULES
    =====================
    - Use section headings in ALL CAPS:
      SUMMARY, SKILLS, EXPERIENCE, PROJECTS, EDUCATION, CERTIFICATIONS (if present)
    - Do NOT use markdown (** or *)
    - Do NOT use decorative lines (----, ====, etc.)
    - Use "-" for bullet points
    - Keep spacing compact (avoid unnecessary line breaks)
    - Keep everything left-aligned

    =====================
    STRUCTURE (MANDATORY)
    =====================
    1. NAME (top)
    2. CONTACT (one line only):
       Phone | Email | LinkedIn | GitHub | Location

    3. SUMMARY
    4. SKILLS
    5. EXPERIENCE
    6. PROJECTS
    7. EDUCATION
    8. CERTIFICATIONS (if present)

    =====================
    CRITICAL FORMATTING
    =====================
    EXPERIENCE MUST follow EXACT format:

        Role | Company | Date
        - bullet
        - bullet
        
        No exceptions. Do not output if this format is violated.
        If EXPERIENCE is not formatted exactly as required, regenerate it correctly.
    
    PROJECTS:
    Project Name (Tech Stack)
    - bullet points

    SKILLS:
    - Keep grouped and clean (e.g., Programming: Python, SQL)

    =====================
    CONTENT RULES
    =====================
    - Use strong action verbs
    - Avoid repetition
    - Ensure resume fits within ONE PAGE
    - Keep it ATS-friendly
    If formatting rules are not followed exactly, regenerate output before responding.
    =====================
    INPUT
    =====================
    RESUME:
    {resume_text}

    JOB DESCRIPTION:
    {job_description[:1500]}
    """

    response = client.chat.completions.create(
        model="llama-3.1-8b-instant",
        messages=[{"role": "user", "content": prompt}],
        max_tokens=1200,
        temperature=0.3,
    )

    return response.choices[0].message.content

# ── Response Parser ─────────────────────────────────────────────
def _parse_llm_response(text: str) -> dict:
    sections = {
        "skill_gaps": [],
        "improvements": [],
        "interview_questions": [],
        "raw_response": text.strip(),
    }

    current_section = None

    for line in text.splitlines():
        stripped = line.strip()
        clean = stripped.strip("*:").upper()

        if "SKILL GAP" in clean:
            current_section = "skill_gaps"

        elif "IMPROVEMENT" in clean:
            current_section = "improvements"

        elif "INTERVIEW QUESTION" in clean or "INTERVIEW QUESTIONS" in clean:
            current_section = "interview_questions"

        elif "QUESTION" in clean:
            current_section = "interview_questions"

        elif stripped.startswith(("-", "•", "*")) and current_section:
            item = stripped.lstrip("-•*").strip()
            if item:
                sections[current_section].append(item)

    return sections