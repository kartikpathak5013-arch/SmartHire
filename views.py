"""
views.py
--------
All page contents of SmartHire. Each function draws one page.
"""

import hashlib
from html import escape

import streamlit as st

from expert_system import InferenceEngine, KnowledgeBase, fmt_pct
from report_generator import DISCLAIMER, generate_pdf_report, generate_text_report
from resume_parser import extract_text_from_pdf, format_file_size
from sample_data import SAMPLE_RESUMES
from skill_extractor import (find_skill_name, group_by_category, make_custom_skill_entry)
import ui_components as ui

CUSTOM_JOB = "Custom job requirements"


@st.cache_resource
def get_kb():
    """Load the knowledge base only once."""
    return KnowledgeBase()


def go_to(page):
    """Button callback: switch the sidebar page."""
    st.session_state["page"] = page


def pick_role_and_analyze(role):
    """Callback used by the Job Profiles page."""
    st.session_state["job_choice"] = role
    st.session_state["page"] = "Resume Analyzer"


# ===========================================================================
# HOME
# ===========================================================================
def home_page():
    kb = get_kb()
    ui.html_block("""
    <div class="sh-hero">
    <span class="sh-pill">Rule-based AI Expert System</span>
    <h1>Unlock Your Career Potential with <span class="sh-grad">Intelligent Resume Analysis</span></h1>
    <p>SmartHire reads your resume, finds your technical skills and compares them with a job role using
    transparent IF-THEN rules. You get a skill-match score, your skill gaps and a learning roadmap &mdash;
    every result comes with an explanation.</p>
    </div>""")
    st.button("Analyze Your Resume", type="primary", on_click=go_to, args=("Resume Analyzer",), key="home_cta")

    st.markdown('<div class="sh-section">What SmartHire does</div>', unsafe_allow_html=True)
    cards = [
        ("upload", "Resume Upload", "Upload a PDF or paste text. The text is extracted in memory and never stored."),
        ("search", "Skill Extraction", "Regular expressions with aliases and word boundaries detect technical skills."),
        ("brain", "Expert System Reasoning", "A knowledge base and an inference engine apply IF-THEN rules to your skills."),
        ("chart", "Match Dashboard", "A transparent 0-100 skill-alignment score with charts and colour-coded badges."),
        ("route", "Skill Gap Roadmap", "Missing skills are ranked by priority with topics to study and alternative roles."),
        ("file", "Downloadable Report", "Export the analysis with the rules that were applied as a PDF or text file."),
    ]
    ui.html_block('<div class="sh-grid">' + "".join(ui.card(i, t, d) for i, t, d in cards) + "</div>")

    st.markdown('<div class="sh-section">How the analysis works</div>', unsafe_allow_html=True)
    ui.pipeline([("Upload", "PDF or pasted text"), ("Extract Text", "PyMuPDF reads the PDF"), ("Find Skills", "Regex + aliases"),
                 ("Knowledge Base", "Jobs, skills, rules"), ("Inference Engine", "IF-THEN rules fire"), ("Score", "Weighted 0-100"),
                 ("Advice", "Gaps and roadmap")])

    st.markdown('<div class="sh-section">Supported job roles</div>', unsafe_allow_html=True)
    chips = "".join(ui.badge(n, "info") for n in kb.job_names())
    ui.html_block(f'<div class="sh-card">{chips}<p style="margin-top:0.7rem">You can also enter your own custom job requirements.</p></div>')

    st.markdown('<div class="sh-section">Why rule-based AI?</div>', unsafe_allow_html=True)
    ui.html_block("""
    <div class="sh-grid wide">
    <div class="sh-card"><h4 style="margin-top:0">Explainable</h4>
    <p>Every score comes from visible rules such as "IF all required skills are present THEN strong alignment".
    Nothing is hidden inside a black-box model.</p></div>
    <div class="sh-card"><h4 style="margin-top:0">Simple and free</h4>
    <p>No model training, no GPU, no API keys and no database. The knowledge lives in small JSON files that
    anyone can read and edit.</p></div>
    <div class="sh-card"><h4 style="margin-top:0">Responsible</h4>
    <p>Only technical skills are analysed. Personal attributes are ignored, resumes are not stored, and the result
    is never a hiring decision.</p></div>
    </div>""")
    ui.footer()


# ===========================================================================
# RESUME ANALYZER
# ===========================================================================
def _resume_input_section():
    """Step 1 - get resume text. Returns (text, info_dict) where text may be ''."""
    st.markdown('<div class="sh-section" style="margin-top:0.6rem">Step 1 &middot; Add your resume</div>', unsafe_allow_html=True)
    method = st.radio("Input method", ["Upload PDF", "Paste text", "Use a sample resume"], horizontal=True,
                      key="input_method", label_visibility="collapsed")
    info = {"source": method, "name": None, "size": None}
    text = ""

    if method == "Upload PDF":
        uploaded = st.file_uploader("Drag and drop your resume (PDF, max 5 MB)", type=["pdf"], key="resume_pdf")
        if uploaded is not None:
            data = uploaded.getvalue()
            digest = hashlib.md5(data).hexdigest()
            cached = st.session_state.get("pdf_cache")
            if not cached or cached["digest"] != digest:       # parse only once per file
                cached = {"digest": digest, "name": uploaded.name, "size": len(data), "result": extract_text_from_pdf(data)}
                st.session_state["pdf_cache"] = cached
        else:
            cached = st.session_state.get("pdf_cache")
            if cached:
                st.caption("Showing the last uploaded file. Upload another PDF to replace it.")
        if cached:
            res = cached["result"]
            info.update(name=cached["name"], size=cached["size"])
            st.markdown(f"**{escape(cached['name'])}** &nbsp;&middot;&nbsp; {format_file_size(cached['size'])}"
                        f" &nbsp;&middot;&nbsp; {res['pages']} page(s)", unsafe_allow_html=True)
            if res["ok"]:
                st.success(res["message"])
                text = res["text"]
            else:
                st.error(res["message"])
                if res["error"] == "scanned" and res["text"]:
                    text = ""
    elif method == "Paste text":
        text = st.text_area("Paste your resume text here", height=240, key="manual_text",
                            placeholder="Paste the text of your resume here, including a Skills section...")
        info["name"] = "Pasted text"
    else:
        choice = st.selectbox("Choose a fictional sample resume", list(SAMPLE_RESUMES.keys()), key="sample_choice")
        text = SAMPLE_RESUMES[choice]
        info["name"] = choice
        st.caption("These are made-up resumes for testing. No personal data is used.")

    if text:
        info["words"] = len(text.split())
        with st.expander(f"Preview extracted text ({info['words']} words)"):
            st.text_area("Extracted text", text, height=260, disabled=True, label_visibility="collapsed", key="preview_box")
    return text, info


def _job_selection_section(kb):
    """Step 2 - choose the job role. Returns (job_dict, extra_skills_dict, error_message)."""
    st.markdown('<div class="sh-section">Step 2 &middot; Choose the job role</div>', unsafe_allow_html=True)
    options = kb.job_names() + [CUSTOM_JOB]
    choice = st.selectbox("Job role", options, key="job_choice", label_visibility="collapsed")
    extra = {}
    if choice != CUSTOM_JOB:
        job = kb.jobs[choice]
        ui.html_block(f"""
        <div class="sh-card"><b>{escape(job['name'])}</b>
        <p style="margin:0.3rem 0 0.2rem 0">{escape(job['description'])}</p>
        <div class="sh-label">Required skills</div>{ui.badges(job['required'], 'info')}
        <div class="sh-label">Preferred skills</div>{ui.badges(job['preferred'], 'neutral', 'None')}
        <div class="sh-label">Relevant tools</div>{ui.badges(job['tools'], 'neutral', 'None')}
        <div class="sh-label">Experience</div><p>{escape(job['experience'])}</p></div>""")
        return job, extra, None

    # custom requirements
    all_skills = sorted(kb.skills.keys(), key=str.lower)
    c1, c2 = st.columns(2)
    req_pick = c1.multiselect("Required skills", all_skills, key="custom_req")
    pref_pick = c2.multiselect("Preferred skills (optional)", all_skills, key="custom_pref")
    c3, c4 = st.columns(2)
    req_typed = c3.text_input("Other required skills (comma separated)", key="custom_req_extra", placeholder="e.g. Rust, Figma")
    pref_typed = c4.text_input("Other preferred skills (comma separated)", key="custom_pref_extra")

    def resolve(picked, typed):
        names = list(picked)
        for raw in typed.split(","):
            raw = raw.strip()
            if not raw:
                continue
            known = find_skill_name(kb.skills, raw)
            if known:
                names.append(known)
            else:                                       # unknown skill -> temporary entry matched literally
                clean = raw[:40]
                extra[clean] = make_custom_skill_entry(clean)
                names.append(clean)
        seen, unique = set(), []
        for n in names:
            if n.lower() not in seen:
                seen.add(n.lower()); unique.append(n)
        return unique

    required = resolve(req_pick, req_typed)
    preferred = [p for p in resolve(pref_pick, pref_typed) if p.lower() not in {r.lower() for r in required}]
    if not required:
        return None, extra, "Add at least one required skill to analyze a custom role."
    return kb.make_custom_job(required, preferred), extra, None


def resume_analyzer_page():
    kb = get_kb()
    ui.page_title("Resume Analyzer", "Add a resume, choose a role and let the expert system reason about your skills.")
    ui.html_block('<div class="sh-note blue">Privacy: your resume is processed in memory only and is never saved. '
                  'Only technical skills are analysed &mdash; not gender, age, religion, caste, race, disability or photographs.</div>')

    text, info = _resume_input_section()
    job, extra, job_error = _job_selection_section(kb)
    if job_error:
        st.warning(job_error)

    st.write("")
    clicked = st.button("Analyze Resume", type="primary", key="analyze_btn")
    if clicked:
        if not text.strip():
            st.error("Please add a resume first (upload a readable PDF, paste text, or pick a sample).")
        elif job is None:
            st.error(job_error or "Please choose a job role.")
        else:
            engine = InferenceEngine(kb)
            with st.spinner("Inference engine is applying the rules..."):
                wm = engine.run(text, job, extra)
                st.session_state["result"] = wm
                st.session_state["resume_text"] = text
                st.session_state["resume_info"] = info
                st.session_state["extra_skills"] = extra
                st.session_state["report_pdf"] = generate_pdf_report(wm)
                st.session_state["report_txt"] = generate_text_report(wm)

    wm = st.session_state.get("result")
    if wm is not None:
        st.divider()
        render_dashboard(wm, kb)
    ui.footer()


def render_dashboard(wm, kb):
    """The professional results dashboard."""
    catalog = wm.skill_catalog
    band = wm.band
    st.markdown('<div class="sh-section" style="margin-top:0">Results dashboard</div>', unsafe_allow_html=True)
    if wm.limitation:
        ui.html_block(f'<div class="sh-note"><b>Limitation (rule R1):</b> {escape(wm.limitation)}</div>')

    left, right = st.columns([1, 1.25], gap="large")
    with left:
        ui.show_chart(ui.gauge_chart(wm.score, band["color"]))
        ui.html_block(f"""
        <div style="text-align:center;margin-top:-0.6rem">
        <span class="sh-badge neutral" style="font-size:0.9rem;color:{band['color']};border-color:{band['color']}">{escape(band['label'])}</span>
        <p style="color:#9AA4BF;font-size:0.88rem;margin-top:0.5rem">{escape(band['message'])}</p></div>""")
    with right:
        ui.html_block(f'<div class="sh-label" style="margin-top:0">Selected role</div><div style="font-size:1.5rem;font-weight:800;margin-bottom:0.6rem">{escape(wm.job["name"])}</div>')
        pref_total = len(wm.job["preferred"])
        ui.metric_grid([
            (len(wm.resume_skills), "Skills detected", None),
            (f"{len(wm.matched_required)}/{len(wm.job['required'])}", "Required matched", ui.GREEN),
            (len(wm.missing_required), "Missing required", ui.RED if wm.missing_required else ui.GREEN),
            (f"{len(wm.matched_preferred)}/{pref_total}" if pref_total else "n/a", "Preferred matched", ui.BLUE),
        ])
        ui.html_block('<div class="sh-note blue" style="font-size:0.82rem">This is a predefined <b>skill-alignment score</b>. '
                      'It is not a prediction of hiring success or professional competence.</div>')

    c1, c2 = st.columns(2, gap="large")
    with c1:
        ui.show_chart(ui.comparison_chart(wm))
    with c2:
        ui.show_chart(ui.skill_status_chart(wm))

    st.markdown('<div class="sh-section">Skill badges</div>', unsafe_allow_html=True)
    ui.html_block(f"""
    <div class="sh-card">
    <div class="sh-label" style="margin-top:0">Required skills matched</div>{ui.badges(wm.matched_required, 'ok')}
    <div class="sh-label">Required skills missing</div>{ui.badges(wm.missing_required, 'bad', 'None - all required skills found')}
    <div class="sh-label">Preferred skills matched</div>{ui.badges(wm.matched_preferred, 'ok')}
    <div class="sh-label">Preferred skills to improve</div>{ui.badges(wm.missing_preferred, 'warn', 'None')}
    <div class="sh-label">All detected skills</div>{ui.badges(sorted(wm.resume_skills), 'info')}
    </div>""")

    s1, s2 = st.columns(2, gap="large")
    with s1:
        items = "".join(f"<li>{escape(s)}</li>" for s in wm.strengths)
        ui.html_block(f'<div class="sh-card"><h4 style="margin-top:0;color:#6EE7A0">Strengths</h4><ul>{items}</ul></div>')
    with s2:
        items = "".join(f"<li>{escape(s)}</li>" for s in wm.improvements)
        ui.html_block(f'<div class="sh-card"><h4 style="margin-top:0;color:#FBC25A">Improvement areas</h4><ul>{items}</ul></div>')

    st.markdown('<div class="sh-section">Personalized learning recommendations</div>', unsafe_allow_html=True)
    if wm.recommendations:
        for r in wm.recommendations[:8]:
            kind = {"High": "bad", "Medium": "warn", "Low": "neutral"}[r["priority"]]
            topics = "".join(f"<li>{escape(t)}</li>" for t in r["topics"])
            ui.html_block(f'<div class="sh-card" style="margin-bottom:0.6rem;height:auto"><b>{escape(r["skill"])}</b> {ui.badge(r["priority"] + " priority", kind)}<ul>{topics}</ul></div>')
        if len(wm.recommendations) > 8:
            st.caption(f"{len(wm.recommendations) - 8} more recommendations are on the Skill Gap Analysis page.")
        st.button("Open full Skill Gap Analysis", on_click=go_to, args=("Skill Gap Analysis",), key="to_gap")
    else:
        st.success("No skill gaps found for this role. Keep building projects to deepen your skills.")

    st.markdown('<div class="sh-section">Rules applied by the inference engine</div>', unsafe_allow_html=True)
    st.caption("Green = the rule fired for this resume. Grey = the condition was not true.")
    with st.expander("Show expert system reasoning", expanded=False):
        for rule in wm.fired_rules:
            ui.rule_card(rule)

    st.markdown('<div class="sh-section">Download report</div>', unsafe_allow_html=True)
    d1, d2, _ = st.columns([1, 1, 2])
    d1.download_button("Download PDF report", st.session_state.get("report_pdf", b""), file_name="SmartHire_Report.pdf",
                       mime="application/pdf", key="dl_pdf")
    d2.download_button("Download text report", st.session_state.get("report_txt", ""), file_name="SmartHire_Report.txt",
                       mime="text/plain", key="dl_txt")
    st.caption(DISCLAIMER)


# ===========================================================================
# JOB PROFILES
# ===========================================================================
def job_profiles_page():
    kb = get_kb()
    ui.page_title("Job Profiles", "The knowledge base: required skills, preferred skills and tools for every supported role.")
    ui.html_block('<div class="sh-note blue">These profiles are illustrative examples created for this educational project. '
                  'Real job requirements differ between employers.</div>')
    names = kb.job_names()
    tabs = st.tabs(names)
    for tab, name in zip(tabs, names):
        job = kb.jobs[name]
        with tab:
            ui.html_block(f"""
            <div class="sh-card" style="height:auto"><h4 style="margin-top:0">{escape(job['name'])}</h4>
            <p>{escape(job['description'])}</p>
            <div class="sh-label">Required skills ({len(job['required'])})</div>{ui.badges(job['required'], 'info')}
            <div class="sh-label">Preferred skills ({len(job['preferred'])})</div>{ui.badges(job['preferred'], 'neutral')}
            <div class="sh-label">Relevant tools and technologies</div>{ui.badges(job['tools'], 'neutral')}
            <div class="sh-label">Illustrative experience</div><p>{escape(job['experience'])}</p></div>""")
            st.write("")
            st.button(f"Analyze a resume for {name}", key=f"pick_{job['id']}", on_click=pick_role_and_analyze, args=(name,))
    st.markdown('<div class="sh-section">Skills in the knowledge base</div>', unsafe_allow_html=True)
    with st.expander(f"Show all {len(kb.skills)} skills and their categories"):
        for cat, skills in group_by_category(kb.skills.keys(), kb.skills).items():
            ui.html_block(f'<div class="sh-label">{escape(cat)}</div>{ui.badges(skills, "neutral")}')
    ui.footer()


# ===========================================================================
# SKILL GAP ANALYSIS
# ===========================================================================
def skill_gap_page():
    kb = get_kb()
    ui.page_title("Skill Gap Analysis", "See what you already have, what is missing and how to close the gap.")
    last = st.session_state.get("result")
    resume_text = st.session_state.get("resume_text")
    if last is None or not resume_text:
        ui.html_block('<div class="sh-card" style="height:auto"><h4 style="margin-top:0">No resume analysed yet</h4>'
                      '<p>Analyze a resume first. This page then shows your skill gaps, a learning roadmap and alternative roles.</p></div>')
        st.write("")
        st.button("Go to Resume Analyzer", type="primary", on_click=go_to, args=("Resume Analyzer",), key="gap_go")
        ui.footer()
        return

    options = kb.job_names()
    if last.job["name"] not in options:
        options = [last.job["name"]] + options
    if st.session_state.get("gap_job") not in options:
        st.session_state["gap_job"] = last.job["name"]
    chosen = st.selectbox("Target role", options, key="gap_job")

    if chosen == last.job["name"]:
        wm = last
    else:   # recompute for another predefined role using the same resume (kept only in memory)
        wm = InferenceEngine(kb).run(resume_text, kb.jobs[chosen], st.session_state.get("extra_skills"))

    catalog = wm.skill_catalog
    groups = group_by_category(wm.resume_skills.keys(), catalog)
    ui.metric_grid([(fmt_pct(wm.score) + "%", wm.band["label"], wm.band["color"]), (len(wm.resume_skills), "Existing skills", None),
                    (len(wm.missing_required), "Missing required", ui.RED if wm.missing_required else ui.GREEN),
                    (len(wm.missing_preferred), "Missing preferred", ui.AMBER)])

    c1, c2 = st.columns([1, 1], gap="large")
    with c1:
        st.markdown('<div class="sh-section" style="margin-top:0.4rem">Existing skills</div>', unsafe_allow_html=True)
        if groups:
            for cat, skills in groups.items():
                ui.html_block(f'<div class="sh-label">{escape(cat)}</div>{ui.badges(skills, "ok")}')
        else:
            st.info("No known skills were detected in this resume.")
    with c2:
        if groups:
            ui.show_chart(ui.category_donut(groups))

    st.markdown('<div class="sh-section">Missing skills and improvement priorities</div>', unsafe_allow_html=True)
    if wm.recommendations:
        rows = ""
        for r in wm.recommendations:
            kind = {"High": "bad", "Medium": "warn", "Low": "neutral"}[r["priority"]]
            rows += f"<tr><td style='padding:6px 10px'><b>{escape(r['skill'])}</b></td><td>{ui.badge(r['priority'], kind)}</td><td style='color:#9AA4BF;padding:6px 10px'>{escape(' / '.join(r['topics']))}</td></tr>"
        ui.html_block(f"""<div class="sh-card" style="height:auto;overflow-x:auto"><table style="width:100%;border-collapse:collapse;font-size:0.88rem">
        <tr style="color:#9AA4BF;text-align:left"><th style="padding:6px 10px">Skill</th><th>Priority</th><th style="padding:6px 10px">Topics to study</th></tr>{rows}</table></div>""")
        st.caption("High = required for the role. Medium = preferred skill. Low = relevant tool (not scored).")
    else:
        st.success("No missing skills for this role.")

    st.markdown('<div class="sh-section">Suggested learning roadmap</div>', unsafe_allow_html=True)
    items = ""
    for ph in wm.roadmap:
        items += (f'<div class="item"><b>{escape(ph["phase"])} &middot; {escape(ph["title"])}</b><br>'
                  f'{ui.badges(ph["items"], "info")}</div>')
    ui.html_block(f'<div class="sh-card" style="height:auto"><div class="sh-timeline">{items}</div></div>')

    st.markdown('<div class="sh-section">Alternative job profiles for your skills</div>', unsafe_allow_html=True)
    if wm.alternative_roles:
        ui.show_chart(ui.alt_roles_chart(wm.alternative_roles))
        st.caption("Computed with the same scoring rule for every other predefined role (minimum 40%).")
    else:
        st.info("No other predefined role reached the minimum score of 40% with the detected skills.")
    ui.footer()


# ===========================================================================
# HOW IT WORKS
# ===========================================================================
def how_it_works_page():
    kb = get_kb()
    ui.page_title("How It Works", "The architecture of a rule-based expert system, explained simply.")
    ui.pipeline([("Resume Upload", "PDF or text"), ("Text Extraction", "PyMuPDF"), ("Skill Extraction", "Regex + aliases"),
                 ("Knowledge Base", "Jobs and rules"), ("Inference Engine", "IF-THEN rules"), ("Match Score", "80% / 20%"),
                 ("Recommendations", "Gaps and roadmap")])

    steps = [
        ("upload", "1. Resume Upload & Text Extraction", "The PDF is read in memory with PyMuPDF. Scanned or password-protected PDFs are detected and a friendly message is shown. Example: a PDF page becomes plain text such as <i>Skills: Python, SQL</i>."),
        ("search", "2. Skill Extraction", "Regular expressions look for every skill name and alias. Word boundaries stop wrong matches: <i>Java</i> is not found inside <i>JavaScript</i>, and <i>SQL</i> is not found inside <i>MySQL</i>."),
        ("layers", "3. Knowledge Base", "JSON files store the 75 skills, the 10 job profiles and the 12 rules. This is the knowledge representation of the system: facts and rules written as data."),
        ("brain", "4. Inference Engine", "The engine takes the facts (resume skills) and applies the rules one by one (forward chaining). Each rule checks an IF condition and, when it is true, adds a THEN conclusion."),
        ("target", "5. Match Score", "Score = 80% x required-skill match + 20% x preferred-skill match. If a role has no preferred skills, required skills get 100%."),
        ("route", "6. Recommendations & Explanation", "Missing skills become learning priorities with topics to study. The Explanation Module lists every rule that fired and why."),
    ]
    ui.html_block('<div class="sh-grid wide">' + "".join(ui.card(i, t, d) for i, t, d in steps) + "</div>")

    st.markdown('<div class="sh-section">Why is this an Artificial Intelligence Expert System?</div>', unsafe_allow_html=True)
    ui.html_block("""
    <div class="sh-card" style="height:auto"><p>
    An <b>expert system</b> is an AI program that copies the decision-making of a human expert using stored knowledge and logical rules &mdash;
    it does not need to learn from data. SmartHire has all the classic parts:
    </p><ul>
    <li><b>Knowledge Base</b> &ndash; job requirements, skills and IF-THEN rules (JSON files).</li>
    <li><b>Working Memory</b> &ndash; the skills found in the current resume and the intermediate results.</li>
    <li><b>Inference Engine</b> &ndash; applies the rules to the facts to reach conclusions.</li>
    <li><b>Explanation Module</b> &ndash; tells the user which rules were used and why.</li>
    </ul><p style="margin-top:0.6rem">Because the knowledge is written by people and the reasoning is symbolic, it is <i>classical (symbolic) AI</i>, not machine learning.</p></div>""")

    st.markdown('<div class="sh-section">Live example</div>', unsafe_allow_html=True)
    example = st.text_input("Type a sentence and see which skills the system recognises", "I built a web app using Java, JavaScript, MySQL and Git.", key="how_example")
    from skill_extractor import extract_skills
    found = extract_skills(example, kb.skills, kb.patterns)
    ui.html_block(f'<div class="sh-card" style="height:auto"><div class="sh-label" style="margin-top:0">Skills found</div>{ui.badges(sorted(found), "ok", "No known skills found")}'
                  '<p style="margin-top:0.6rem">Notice that <i>Java</i>, <i>JavaScript</i> and <i>MySQL</i> are found separately because of word boundaries.</p></div>')

    st.markdown('<div class="sh-section">The rules in the knowledge base</div>', unsafe_allow_html=True)
    ui.html_block('<div class="sh-code">Example of rule-based reasoning\n\n'
                  'FACT   : resume skills = {Python, SQL, Excel, Statistics}\n'
                  'FACT   : Data Analyst needs {SQL, Excel, Statistics, Data Visualization, Python}\n'
                  'RULE R2: required skill found      -> MATCHED   (4 matched)\n'
                  'RULE R5: required skill not found  -> MISSING   (Data Visualization = High priority)\n'
                  'RULE R7: score = 0.8 x 80 + 0.2 x preferred%  -> category by RULE R9</div>')
    st.write("")
    with st.expander("View all 12 rules (from data/rules.json)", expanded=False):
        for r in kb.rules:
            ui.html_block(f'<div class="sh-rule idle"><div class="h">{escape(r["id"])} &middot; {escape(r["name"])}</div>'
                          f'<div class="c"><b>IF</b> {escape(r["if"])}<br><b>THEN</b> {escape(r["then"])}</div></div>')
    ui.footer()


# ===========================================================================
# ABOUT
# ===========================================================================
def about_page():
    ui.page_title("About Project", "SmartHire - AI-Based Resume Screening Expert System")
    ui.html_block("""
    <div class="sh-grid wide">
    <div class="sh-card"><h4 style="margin-top:0">Project title</h4><p>SmartHire &ndash; AI-Based Resume Screening Expert System<br><i>Smarter Screening. Better Opportunities.</i></p></div>
    <div class="sh-card"><h4 style="margin-top:0">Institution and course</h4><p>Manav Rachna University<br>Artificial Intelligence Lab &ndash; Mini Project</p></div>
    </div>
    <div class="sh-card" style="height:auto"><h4 style="margin-top:0">Objective</h4>
    <p>To build a simple, explainable rule-based expert system that extracts technical skills from a resume, compares them with a job profile,
    calculates a transparent skill-alignment score and recommends what to learn next.</p></div>""")
    st.write("")
    team = [("Kartik Pathak", "2K25CSUN01031"), ("Kamal Singh", "2K25CSUN01028"), ("Deepak Kumar", "2K25CSUN01016"),
            ("Abhay Kumar", "2K25CSUN01001"), ("Vaibhav Vashishth", "2K25CSUN01065")]
    members = "".join(f'<div class="sh-metric"><div class="l" style="margin:0 0 0.2rem 0">{escape(roll)}</div>'
                      f'<div style="font-weight:700">{escape(name)}</div></div>' for name, roll in team)
    ui.html_block(f'<div class="sh-card" style="height:auto"><h4 style="margin-top:0">Team members</h4>'
                  f'<div class="sh-metrics" style="margin-bottom:0">{members}</div></div>')
    st.write("")
    c1, c2 = st.columns(2, gap="large")
    with c1:
        ui.html_block(f"""
        <div class="sh-card" style="height:auto"><h4 style="margin-top:0">Technologies used</h4>
        {ui.badges(['Python', 'Streamlit', 'PyMuPDF', 'Regular Expressions', 'Plotly', 'ReportLab', 'JSON', 'Custom CSS'], 'info')}</div>""")
    with c2:
        ui.html_block(f"""
        <div class="sh-card" style="height:auto"><h4 style="margin-top:0">AI concepts implemented</h4>
        {ui.badges(['Rule-Based Expert System', 'Knowledge Representation', 'Knowledge Base', 'Inference Engine', 'Forward Chaining', 'String Processing', 'Logical Reasoning', 'Explanation Module'], 'ok')}</div>""")
    st.write("")
    a, b, c = st.columns(3, gap="large")
    adv = ["Fully explainable results", "No training data or GPU needed", "Free to deploy", "Easy to extend: edit JSON files", "Privacy friendly: nothing is stored"]
    lim = ["Only recognises skills listed in the knowledge base", "Cannot read scanned PDFs (no OCR)", "Does not judge skill depth or quality", "Job profiles are illustrative examples", "Not a hiring decision tool"]
    fut = ["OCR support for scanned resumes", "More job roles and skills", "Weighted skills and experience years", "Fuzzy matching for spelling mistakes", "Multi-language resumes"]
    for col, title, items in ((a, "Advantages", adv), (b, "Limitations", lim), (c, "Future scope", fut)):
        with col:
            li = "".join(f"<li>{escape(i)}</li>" for i in items)
            ui.html_block(f'<div class="sh-card" style="height:auto"><h4 style="margin-top:0">{title}</h4><ul>{li}</ul></div>')

    st.markdown('<div class="sh-section">Responsible AI & privacy</div>', unsafe_allow_html=True)
    ui.html_block("""
    <div class="sh-card" style="height:auto"><ul>
    <li>Uploaded resumes are processed temporarily in memory and are not stored permanently.</li>
    <li>The analysis uses only technical skills and transparent rules. Gender, age, religion, caste, race, disability and photographs are never evaluated.</li>
    <li>SmartHire is an educational AI expert system and must not be used as an automated hiring or rejection tool.</li></ul></div>""")
    ui.footer()
