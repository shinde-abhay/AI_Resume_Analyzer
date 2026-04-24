# 📄 Resume Analyzer — ATS + AI

A beginner-friendly AI app that compares a resume against a job description,
computes an ATS score, and surfaces skill gaps, resume improvements, and
interview questions — all with no LangChain or complex pipelines.

---

## 🗂 Project Structure

```
resume_analyzer/
├── app.py            # Streamlit UI
├── backend.py        # AI logic (embeddings + LLM)
├── utils.py          # PDF text extraction
├── requirements.txt  # Python dependencies
└── README.md
```

---

## ⚙️ How It Works

```
PDF Upload  ──►  utils.py extracts text
                        │
                        ▼
              backend.py computes ATS score
              (Sentence-Transformer embeddings
               + cosine similarity)
                        │
                        ▼
              backend.py calls HuggingFace API
              (Mistral-7B-Instruct)
                        │
                        ▼
              app.py renders results in Streamlit
              (score ring · skill gaps · improvements
               · interview questions)
```

### Key Technologies
| Layer | Tool | Why |
|---|---|---|
| PDF reading | PyMuPDF (`fitz`) | Fast, pure-Python, no poppler needed |
| Embeddings | `all-MiniLM-L6-v2` (local) | Lightweight, accurate, no API key |
| ATS score | Cosine similarity (sklearn) | Simple, interpretable |
| LLM | Mistral-7B via HF Inference API | Free tier, strong instruction following |
| UI | Streamlit | Rapid prototyping, zero frontend code |

---

## 🚀 Steps to Run

### 1. Clone / copy the project
```bash
mkdir resume_analyzer && cd resume_analyzer
# copy app.py, backend.py, utils.py, requirements.txt here
```

### 2. Create a virtual environment (recommended)
```bash
python -m venv venv
source venv/bin/activate        # macOS/Linux
# venv\Scripts\activate         # Windows
```

### 3. Install dependencies
```bash
pip install -r requirements.txt
```
> First run also downloads the `all-MiniLM-L6-v2` model (~80 MB) automatically.

### 4. Get a free Hugging Face token
1. Go to https://huggingface.co/settings/tokens
2. Create a **Read** token (free account is enough)
3. Paste it into the sidebar when the app opens

### 5. Launch the app
```bash
streamlit run app.py
```

The app opens at **http://localhost:8501** in your browser.

---

## 🎯 Usage
1. Upload your PDF resume via the file uploader.
2. Paste the job description into the text area.
3. Enter your HF token in the sidebar.
4. Click **🔍 Analyze**.
5. Read your ATS score, skill gaps, improvements, and interview questions.

---

## 🔧 Customisation Tips
- **Different LLM**: Change `HF_API_URL` in `backend.py` to any HF model.
- **Score threshold colours**: Edit the `if ats_score >= 70` block in `app.py`.
- **Longer context**: Increase the slice limits `resume_text[:3000]` in `backend.py`.
- **Local LLM**: Replace the `requests.post` call with `llama-cpp-python` or `ollama`.
