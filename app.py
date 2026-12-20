"""
SmartHire - AI-Based Resume Screening Expert System
Smarter Screening. Better Opportunities.

Run with:  streamlit run app.py
"""

from pathlib import Path

import streamlit as st

import ui_components as ui
import views

st.set_page_config(page_title="SmartHire - AI Resume Screening", page_icon="\U0001F6E1\uFE0F", layout="wide",
                   initial_sidebar_state="expanded")

PAGES = {
    "Home": views.home_page,
    "Resume Analyzer": views.resume_analyzer_page,
    "Job Profiles": views.job_profiles_page,
    "Skill Gap Analysis": views.skill_gap_page,
    "How It Works": views.how_it_works_page,
    "About Project": views.about_page,
}

# Widget keys whose values must survive when the user moves to another page.
# (Streamlit forgets widget values of pages that are not drawn - re-assigning keeps them.)
PERSISTENT_KEYS = ["input_method", "manual_text", "sample_choice", "job_choice", "custom_req", "custom_pref",
                   "custom_req_extra", "custom_pref_extra", "gap_job", "how_example"]


def load_css():
    css = (Path(__file__).parent / "assets" / "style.css").read_text(encoding="utf-8")
    st.markdown(f"<style>{css}</style>", unsafe_allow_html=True)


def main():
    load_css()
    st.session_state.setdefault("page", "Home")
    for key in PERSISTENT_KEYS:
        if key in st.session_state:
            st.session_state[key] = st.session_state[key]

    with st.sidebar:
        ui.html_block(f"""
        <div class="sh-brand"><div class="sh-logo">{ui.logo_svg()}</div>
        <div><div class="sh-brand-name">SmartHire</div><div class="sh-brand-tag">Smarter Screening. Better Opportunities.</div></div></div>""")
        st.radio("Navigation", list(PAGES.keys()), key="page", label_visibility="collapsed")
        ui.html_block('<div class="sh-side-note"><b>Educational AI project</b><br>Rule-based expert system. Resumes are processed in memory '
                      'and never stored. Not for automated hiring decisions.</div>')

    PAGES[st.session_state["page"]]()


main()
