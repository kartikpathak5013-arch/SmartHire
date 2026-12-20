# SmartHire – AI-Based Resume Screening Expert System

**Smarter Screening. Better Opportunities.**

A rule-based **expert system** built with Python and Streamlit for the Artificial Intelligence Lab mini project at Manav Rachna University.
It extracts technical skills from a resume, compares them with a job profile using transparent IF-THEN rules, gives a 0–100 skill-alignment score,
shows the skill gaps and explains every rule that was applied.

> Educational project. The score is a predefined skill-alignment score – **not** a prediction of hiring success – and the tool must not be used for automated hiring or rejection.

## Features
- PDF upload (PyMuPDF) or pasted text, plus three fictional sample resumes
- Handles invalid, empty, password-protected, oversized and scanned PDFs with friendly messages
- 10 job profiles + custom job requirements
- 75 skills with aliases, found using regular expressions with word boundaries
- Expert system: Knowledge Base, Working Memory, Inference Engine (12 rules), Explanation Module
- Dashboard: score gauge, category, skill charts, colour-coded badges, strengths, improvements, learning recommendations
- Skill Gap Analysis page with roadmap and alternative roles
- Downloadable PDF and text report
- No API keys, no database, no ML training, no GPU, free to deploy

## Project structure
```text
SmartHire/
├── app.py                # Streamlit entry point: navigation + page routing
├── views.py              # Content of every page
├── ui_components.py      # HTML cards, badges, Plotly charts
├── expert_system.py      # KnowledgeBase, WorkingMemory, InferenceEngine
├── skill_extractor.py    # Regex-based skill extraction
├── resume_parser.py      # PDF -> text with PyMuPDF
├── report_generator.py   # PDF / text report
├── sample_data.py        # Fictional sample resumes
├── data/
│   ├── job_profiles.json # 10 job profiles
│   ├── skills.json       # skills, aliases, learning topics
│   └── rules.json        # rule descriptions, weights, score bands
├── assets/style.css      # Dark premium theme
├── .streamlit/config.toml
├── requirements.txt
├── README.md
├── VIVA_GUIDE.md
└── .gitignore
```

## Run locally on Windows (step by step)
1. Install **Python 3.10 – 3.12** from https://www.python.org/downloads/ . Tick **"Add python.exe to PATH"** during installation.
2. Copy the `SmartHire` folder to e.g. `C:\Projects\SmartHire`.
3. Open **Command Prompt** (or PowerShell) and go to the folder:
   ```bat
   cd C:\Projects\SmartHire
   ```
4. Create and activate a virtual environment:
   ```bat
   python -m venv venv
   venv\Scripts\activate
   ```
   (PowerShell blocked? Run `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` once, or use Command Prompt.)
5. Install the libraries:
   ```bat
   pip install -r requirements.txt
   ```
6. Start the app:
   ```bat
   streamlit run app.py
   ```
   The browser opens at `http://localhost:8501`. Press `Ctrl + C` in the terminal to stop it.

## Run in VS Code
1. Install VS Code and the **Python** extension.
2. `File > Open Folder…` and choose `SmartHire`.
3. Press `Ctrl + Shift + P` → **Python: Select Interpreter** → choose the one inside `venv`.
4. Open the terminal with `` Ctrl + ` `` (it activates `venv` automatically), then run `pip install -r requirements.txt` and `streamlit run app.py`.

## Upload to GitHub
1. Create a free account at https://github.com and click **New repository** → name it `SmartHire` → **Create repository** (keep it Public for free Streamlit deployment).
2. Install Git from https://git-scm.com/download/win .
3. In the project folder:
   ```bat
   git init
   git add .
   git commit -m "SmartHire - AI resume screening expert system"
   git branch -M main
   git remote add origin https://github.com/<your-username>/SmartHire.git
   git push -u origin main
   ```
   (Sign in when asked. Or use **GitHub Desktop** / the VS Code *Source Control* tab if you prefer buttons.)
4. Make sure `app.py` and `requirements.txt` are in the **root** of the repository.

## Deploy on Streamlit Community Cloud (free)
1. Go to https://share.streamlit.io and sign in with GitHub.
2. Click **Create app** → **Deploy a public app from GitHub**.
3. Repository: `<your-username>/SmartHire`, Branch: `main`, Main file path: `app.py`.
4. Click **Deploy**. The first build takes a few minutes; you get a public `*.streamlit.app` link to submit with your project.

## Sample inputs and expected outputs
Open **Resume Analyzer → Use a sample resume**. These results were produced by the code in this project:

| Sample resume | Job role | Score | Category | Missing required skills |
|---|---|---|---|---|
| Sample A – Python & Data | Data Analyst | 80.7 | Strong Match | Data Visualization |
| Sample A – Python & Data | Python Developer | 67.3 | Good Match | OOP |
| Sample B – Java & Web | Full Stack Developer | 92.0 | Strong Match | none |
| Sample B – Java & Web | Data Analyst | 16.0 | Needs Improvement | Excel, Statistics, Data Visualization, Python |
| Sample C – Beginner | Python Developer | 0.0 | Needs Improvement | all 5 (a limitation message also appears) |

Worked example (Sample A → Data Analyst): required 4 of 5 = 80 %; preferred 5 of 6 = 83.3 %; score = 0.8 × 80 + 0.2 × 83.3 = **80.7**.

## Score formula
`score = 80 % × required-skill match + 20 % × preferred-skill match` (if a role has no preferred skills, required skills get 100 %).
Bands: 80–100 Strong · 60–79 Good · 40–59 Partial · below 40 Needs Improvement. Weights live in `data/rules.json`.

## Customising
- Add a skill: add an entry to `data/skills.json` (name, category, aliases, learn topics).
- Add a job role: add a profile to `data/job_profiles.json` using skill names that exist in `skills.json`.
- Change weights or bands: edit `data/rules.json`.

## Privacy and responsible AI
Resumes are processed in memory only and never saved. Only technical skills are analysed – not gender, age, religion, caste, race, disability or photographs.

## Known limitations
No OCR (scanned PDFs need pasted text) · only recognises skills in the knowledge base · cannot judge the depth of a skill · job profiles are illustrative.
