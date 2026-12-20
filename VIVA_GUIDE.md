# SmartHire – Project Explanation and Viva Guide

## 1. The project in one minute
SmartHire is a **rule-based expert system**. The user gives a resume and chooses a job role. The program (1) reads the text, (2) finds the technical skills with regular expressions,
(3) compares them with the skills that the role needs, (4) applies IF-THEN rules, (5) shows a score from 0 to 100 and (6) explains what is missing and what to learn.
No machine learning is used – every decision comes from a rule that a human wrote.

## 2. Files in simple words
| File | What it does |
|---|---|
| `resume_parser.py` | Opens the PDF in memory with PyMuPDF and returns text. Detects password-protected, scanned, empty and invalid PDFs. |
| `skill_extractor.py` | Builds regular expressions for every skill and alias and finds them in the text. |
| `expert_system.py` | Contains the **KnowledgeBase**, **WorkingMemory** and **InferenceEngine** classes. |
| `report_generator.py` | Builds the PDF / text report. |
| `data/*.json` | The knowledge: skills, job profiles, rules and weights. |
| `views.py`, `app.py`, `ui_components.py`, `assets/style.css` | The user interface. |

## 3. Knowledge base, inference engine and reasoning
- **Knowledge Base** – facts and rules stored as data: 75 skills (with aliases), 10 job profiles (required / preferred / tools) and 12 rules (`rules.json`). This is *knowledge representation*.
- **Working Memory** – the facts of one analysis: skills found in the resume, matched and missing skills, score, rules that fired.
- **Inference Engine** – takes the facts and runs rules R1–R12 in order (**forward chaining**: from facts to conclusions).
- **Explanation Module** – each rule writes a sentence into a log, so the user can see *which rules were applied and why*.

Example of reasoning:
```
FACT   resume skills = {Python, SQL, Excel, Statistics}
FACT   Data Analyst requires {SQL, Excel, Statistics, Data Visualization, Python}
R2     IF a required skill is found THEN MATCHED, else MISSING        -> 4 matched, Data Visualization missing
R5     IF some required skills are missing THEN they are HIGH priority -> learn Data Visualization first
R7     score = 0.8 x required% + 0.2 x preferred%
R9     IF score >= 80 THEN "Strong Match"
```

## 4. Important viva questions and easy answers
**1. What is an expert system?**  A computer program that makes decisions like a human expert by using a knowledge base of facts and IF-THEN rules.

**2. Why is SmartHire an AI project if it has no machine learning?**  AI is not only machine learning. Classical (symbolic) AI uses knowledge representation and logical reasoning. SmartHire stores expert knowledge, applies rules with an inference engine and can explain its decisions – the definition of an expert system.

**3. What are the components of your expert system?**  Knowledge Base, Working Memory, Inference Engine and Explanation Module (plus a user interface).

**4. What is the knowledge base here?**  The JSON files `skills.json`, `job_profiles.json` and `rules.json`.

**5. What does the inference engine do?**  It compares the resume skills (facts) with the job requirements and fires IF-THEN rules to reach conclusions such as the score, category and learning priorities.

**6. What is forward chaining?**  Reasoning that starts from known facts and applies rules to derive new facts. SmartHire starts from resume skills and ends at a recommendation.

**7. Give two example rules.**  "IF all required skills are present THEN the resume shows strong alignment." and "IF some required skills are missing THEN list them as high-priority learning needs."

**8. How is the score calculated?**  80 % required-skill match + 20 % preferred-skill match. If a role has no preferred skills, required skills get 100 %.

**9. What are the score categories?**  80–100 Strong, 60–79 Good, 40–59 Partial, below 40 Needs Improvement.

**10. How do you find skills in the resume?**  With regular expressions. Each skill has aliases (e.g. JavaScript = JS, ES6). Matching is case-insensitive and uses word boundaries so *Java* is not found inside *JavaScript* and *SQL* not inside *MySQL*.

**11. Why are word boundaries needed?**  Without them short skill names match inside longer words and give wrong results.

**12. How do you read a PDF?**  PyMuPDF opens the PDF bytes in memory and extracts text page by page. Scanned PDFs have no text layer, so the app tells the user to paste text (no OCR).

**13. What if a resume has very little text?**  Rule R1 shows a limitation message because the score may not be reliable.

**14. Why is the score not a hiring decision?**  It only measures how many predefined skills appear in the text. It cannot measure skill depth, experience quality, attitude or potential.

**15. How do you ensure fairness and privacy?**  Only technical skills are used; gender, age, religion, caste, race, disability and photos are never evaluated; resumes are processed in memory and never saved.

**16. What is the advantage of rule-based AI over ML here?**  It needs no training data, runs free on any machine and every result is explainable.

**17. What are the limitations?**  Only skills in the knowledge base are recognised, no OCR, no judgement of skill level, illustrative job profiles.

**18. How can you extend it?**  Add skills and roles in the JSON files, add fuzzy matching, OCR, experience years, or more rules.

**19. Which technologies did you use and why?**  Python (language), Streamlit (quick web UI), PyMuPDF (PDF text), `re` (skill matching), Plotly (interactive charts), ReportLab (PDF report), JSON (knowledge storage).

**20. How are alternative roles chosen?**  The same scoring rule is applied to every other job profile; roles scoring at least 40 % are listed, highest first.
