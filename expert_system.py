"""
expert_system.py
----------------
The heart of SmartHire: a small RULE-BASED EXPERT SYSTEM.

Parts of the expert system (classic AI architecture):
  1. KnowledgeBase    - job profiles, skills and rules loaded from JSON files.
  2. WorkingMemory    - facts about ONE analysis (resume skills, matches, scores ...).
  3. InferenceEngine  - applies IF-THEN rules step by step (forward chaining).
  4. Explanation      - every rule that fires writes a sentence explaining WHY.

There is NO machine learning here. Every decision can be traced to a rule.
"""

import json
import re
from datetime import datetime
from pathlib import Path

from skill_extractor import (build_patterns, extract_skills, group_by_category,
                             load_skills, make_custom_skill_entry)

DATA_DIR = Path(__file__).parent / "data"


# ---------------------------------------------------------------------------
# 1. KNOWLEDGE BASE
# ---------------------------------------------------------------------------
class KnowledgeBase:
    """Stores everything the system 'knows'. Loaded from JSON files."""

    def __init__(self, data_dir=DATA_DIR):
        data_dir = Path(data_dir)
        self.skills = load_skills(data_dir / "skills.json")
        with open(data_dir / "job_profiles.json", "r", encoding="utf-8") as f:
            profiles = json.load(f)["job_profiles"]
        self.jobs = {p["name"]: p for p in profiles}
        with open(data_dir / "rules.json", "r", encoding="utf-8") as f:
            rules = json.load(f)
        self.params = rules["parameters"]
        self.rules = rules["rules"]
        self.rule_lookup = {r["id"]: r for r in self.rules}
        # compile all skill patterns once (fast)
        self.patterns = build_patterns(self.skills)

    def job_names(self):
        return list(self.jobs.keys())

    def get_band(self, score):
        """Return the match band (label, colour, message) for a score."""
        for band in self.params["bands"]:           # bands are sorted high -> low
            if score >= band["min"]:
                return band
        return self.params["bands"][-1]

    def make_custom_job(self, required, preferred):
        """Build a job profile dictionary from user-typed requirements."""
        return {"id": "custom", "name": "Custom Job Requirements",
                "description": "Skills entered by the user.",
                "experience": "Not specified.", "required": required,
                "preferred": preferred, "tools": []}


# ---------------------------------------------------------------------------
# 2. WORKING MEMORY
# ---------------------------------------------------------------------------
class WorkingMemory:
    """Holds the facts and intermediate results of one analysis."""

    def __init__(self, resume_text, job):
        self.resume_text = resume_text
        self.job = job
        self.analysis_date = datetime.now().strftime("%d %B %Y, %H:%M")
        self.word_count = len(resume_text.split())
        self.resume_skills = {}          # {skill: {"count":..,"matched_as":[..]}}
        self.matched_required = []
        self.missing_required = []
        self.matched_preferred = []
        self.missing_preferred = []
        self.required_pct = 0.0
        self.preferred_pct = None        # None when the role has no preferred skills
        self.score = 0.0
        self.band = {}
        self.limitation = None           # message when information is insufficient
        self.experience_hits = []
        self.tools_found = []
        self.tools_missing = []
        self.alternative_roles = []      # [(role, score, band_label)]
        self.strengths = []
        self.improvements = []
        self.recommendations = []        # [{"skill","priority","topics"}]
        self.roadmap = []                # [{"phase","title","items"}]
        self.fired_rules = []            # explanation log

    def log(self, rule, fired, detail):
        """Write one line into the explanation log."""
        self.fired_rules.append({"id": rule["id"], "name": rule["name"], "if": rule["if"],
                                 "then": rule["then"], "fired": fired, "detail": detail})


# ---------------------------------------------------------------------------
# helper: pure scoring function (also used for alternative roles)
# ---------------------------------------------------------------------------
def compute_score(job, skill_names, params):
    """Return (score, required_pct, preferred_pct, matched_req, matched_pref)."""
    skill_names = set(skill_names)
    req = job["required"]
    pref = job["preferred"]
    matched_req = [s for s in req if s in skill_names]
    matched_pref = [s for s in pref if s in skill_names]
    req_pct = 100.0 * len(matched_req) / len(req) if req else 0.0
    if pref:   # Rule R7: 80% required + 20% preferred
        pref_pct = 100.0 * len(matched_pref) / len(pref)
        score = params["required_weight"] * req_pct + params["preferred_weight"] * pref_pct
    else:      # Rule R8: required skills get the full weight
        pref_pct = None
        score = req_pct
    return round(score, 1), round(req_pct, 1), pref_pct, matched_req, matched_pref


def fmt_pct(value):
    """Format 80.0 as '80' and 66.7 as '66.7'."""
    return f"{value:.1f}".rstrip("0").rstrip(".")


# ---------------------------------------------------------------------------
# 3. INFERENCE ENGINE
# ---------------------------------------------------------------------------
class InferenceEngine:
    """Applies the IF-THEN rules in order (forward chaining)."""

    EXPERIENCE_PATTERN = re.compile(
        r"\b(internships?|interns?|projects?|certifications?|certificates?|certified|hackathons?|"
        r"open[- ]source|freelanc\w+|workshops?|training|github\.com)\b", re.IGNORECASE)

    def __init__(self, kb):
        self.kb = kb

    def run(self, resume_text, job, extra_skills=None):
        """Run the full reasoning process and return the WorkingMemory."""
        kb = self.kb
        wm = WorkingMemory(resume_text or "", job)

        # Step 0: skill extraction (facts go into working memory)
        skills, patterns = kb.skills, kb.patterns
        if extra_skills:                                   # custom skills typed by the user
            skills = {**kb.skills, **extra_skills}
            patterns = build_patterns(skills)
        wm.resume_skills = extract_skills(wm.resume_text, skills, patterns)
        wm.skill_catalog = skills                          # used by the UI/report for categories & topics

        # Fire the rules one by one
        for rule_fn in (self.r1_insufficient_information, self.r2_required_matching,
                        self.r3_preferred_matching, self.r4_full_required_coverage,
                        self.r5_required_gap, self.r6_preferred_gap, self.r7_r8_weighted_score,
                        self.r9_match_category, self.r10_alternative_roles,
                        self.r11_experience_indicators, self.r12_tools_awareness):
            rule_fn(wm)

        self.build_recommendations(wm)
        return wm

    # ----- individual rules ------------------------------------------------
    def _rule(self, rid):
        return self.kb.rule_lookup[rid]

    def r1_insufficient_information(self, wm):
        p = self.kb.params
        few_words = wm.word_count < p["min_resume_words"]
        few_skills = len(wm.resume_skills) < p["min_skills_detected"]
        if few_words or few_skills:
            wm.limitation = (f"Limited information: {wm.word_count} words and {len(wm.resume_skills)} recognised skill(s) found. "
                             "The score may not reflect the real skills of the candidate. "
                             "Add a clear 'Skills' section for a better analysis.")
            wm.log(self._rule("R1"), True, wm.limitation)
        else:
            wm.log(self._rule("R1"), False, f"{wm.word_count} words and {len(wm.resume_skills)} skills found - enough information.")

    def r2_required_matching(self, wm):
        have = set(wm.resume_skills)
        wm.matched_required = [s for s in wm.job["required"] if s in have]
        wm.missing_required = [s for s in wm.job["required"] if s not in have]
        total = len(wm.job["required"])
        wm.log(self._rule("R2"), True, f"{len(wm.matched_required)} of {total} required skills matched.")

    def r3_preferred_matching(self, wm):
        have = set(wm.resume_skills)
        wm.matched_preferred = [s for s in wm.job["preferred"] if s in have]
        wm.missing_preferred = [s for s in wm.job["preferred"] if s not in have]
        total = len(wm.job["preferred"])
        if total:
            wm.log(self._rule("R3"), True, f"{len(wm.matched_preferred)} of {total} preferred skills matched.")
        else:
            wm.log(self._rule("R3"), False, "This role has no preferred skills.")

    def r4_full_required_coverage(self, wm):
        if wm.job["required"] and not wm.missing_required:
            wm.log(self._rule("R4"), True, "All required skills are present, so the resume shows strong alignment with the role.")
        else:
            wm.log(self._rule("R4"), False, f"Not all required skills are present ({len(wm.missing_required)} missing).")

    def r5_required_gap(self, wm):
        if wm.missing_required:
            wm.log(self._rule("R5"), True, "High-priority learning needs: " + ", ".join(wm.missing_required) + ".")
        else:
            wm.log(self._rule("R5"), False, "No required skills are missing.")

    def r6_preferred_gap(self, wm):
        if wm.missing_preferred:
            wm.log(self._rule("R6"), True, "Optional improvements (medium priority): " + ", ".join(wm.missing_preferred) + ".")
        else:
            wm.log(self._rule("R6"), False, "No preferred skills are missing." if wm.job["preferred"] else "This role has no preferred skills.")

    def r7_r8_weighted_score(self, wm):
        p = self.kb.params
        score, req_pct, pref_pct, _, _ = compute_score(wm.job, wm.resume_skills, p)
        wm.score, wm.required_pct, wm.preferred_pct = score, req_pct, pref_pct
        rw, pw = int(p["required_weight"] * 100), int(p["preferred_weight"] * 100)
        if wm.job["preferred"]:
            detail = (f"Score = {rw}% x {fmt_pct(req_pct)} (required) + {pw}% x {fmt_pct(pref_pct)} (preferred) "
                      f"= {fmt_pct(score)} / 100.")
            wm.log(self._rule("R7"), True, detail)
            wm.log(self._rule("R8"), False, "The role has preferred skills, so the 80/20 weighting was used.")
        else:
            wm.log(self._rule("R7"), False, "Not used because the role has no preferred skills.")
            wm.log(self._rule("R8"), True, f"Score = 100% x {fmt_pct(req_pct)} (required) = {fmt_pct(score)} / 100.")

    def r9_match_category(self, wm):
        wm.band = self.kb.get_band(wm.score)
        wm.log(self._rule("R9"), True, f"A score of {fmt_pct(wm.score)} falls in the '{wm.band['label']}' band.")

    def r10_alternative_roles(self, wm):
        p = self.kb.params
        results = []
        for name, job in self.kb.jobs.items():
            if name == wm.job["name"]:
                continue
            score, *_ = compute_score(job, wm.resume_skills, p)
            if score >= p["alternative_role_min_score"]:
                results.append((name, score, self.kb.get_band(score)["label"]))
        results.sort(key=lambda r: -r[1])
        wm.alternative_roles = results[:p["alternative_role_count"]]
        if wm.alternative_roles:
            text = ", ".join(f"{n} ({fmt_pct(s)}%)" for n, s, _ in wm.alternative_roles)
            wm.log(self._rule("R10"), True, "Roles with good overlap: " + text + ".")
        else:
            wm.log(self._rule("R10"), False, "No other job profile reached the minimum score.")

    def r11_experience_indicators(self, wm):
        hits = {m.group(0).lower().rstrip("s") if m.group(0).lower().endswith(("projects", "certifications", "internships", "interns", "hackathons", "workshops")) else m.group(0).lower() for m in self.EXPERIENCE_PATTERN.finditer(wm.resume_text)}
        wm.experience_hits = sorted(hits)
        if hits:
            wm.log(self._rule("R11"), True, "Found supporting evidence words: " + ", ".join(wm.experience_hits) + ". (Not part of the score.)")
        else:
            wm.log(self._rule("R11"), False, "No project, internship or certification words found - consider adding them.")

    def r12_tools_awareness(self, wm):
        tools = wm.job.get("tools", [])
        have = set(wm.resume_skills)
        wm.tools_found = [t for t in tools if t in have]
        wm.tools_missing = [t for t in tools if t not in have]
        if tools:
            wm.log(self._rule("R12"), True, f"{len(wm.tools_found)} of {len(tools)} relevant tools found. (Not part of the score.)")
        else:
            wm.log(self._rule("R12"), False, "This role lists no tools.")

    # ----- recommendations (also rule based) ------------------------------
    def build_recommendations(self, wm):
        catalog = wm.skill_catalog

        def topics(skill):
            return catalog.get(skill, make_custom_skill_entry(skill)).get("learn", [])

        # Strengths
        if wm.matched_required:
            wm.strengths.append(f"Matches {len(wm.matched_required)} of {len(wm.job['required'])} required skills: "
                                + ", ".join(wm.matched_required) + ".")
        if wm.matched_preferred:
            wm.strengths.append("Shows preferred skills: " + ", ".join(wm.matched_preferred) + ".")
        if wm.tools_found:
            wm.strengths.append("Relevant tools mentioned: " + ", ".join(wm.tools_found) + ".")
        if wm.experience_hits:
            wm.strengths.append("Includes supporting evidence such as " + ", ".join(wm.experience_hits[:4]) + ".")
        if not wm.strengths:
            wm.strengths.append("No strengths for this role could be detected from the resume text yet.")

        # Improvement areas
        if wm.missing_required:
            wm.improvements.append("Required skills not found: " + ", ".join(wm.missing_required) + ".")
        if wm.missing_preferred:
            wm.improvements.append("Preferred skills not found: " + ", ".join(wm.missing_preferred) + ".")
        if not wm.experience_hits:
            wm.improvements.append("Add a 'Projects' or 'Internship' section to show practical use of your skills.")
        if wm.limitation:
            wm.improvements.append("Write a clear 'Technical Skills' section so every skill can be recognised.")
        if not wm.improvements:
            wm.improvements.append("No major gaps found. Keep building projects to deepen these skills.")

        # Learning recommendations with priority
        for s in wm.missing_required:
            wm.recommendations.append({"skill": s, "priority": "High", "topics": topics(s)})
        for s in wm.missing_preferred:
            wm.recommendations.append({"skill": s, "priority": "Medium", "topics": topics(s)})
        for s in wm.tools_missing:
            wm.recommendations.append({"skill": s, "priority": "Low", "topics": topics(s)})

        # Learning roadmap in three phases
        high = [r for r in wm.recommendations if r["priority"] == "High"]
        med = [r for r in wm.recommendations if r["priority"] == "Medium"]
        low = [r for r in wm.recommendations if r["priority"] == "Low"]
        if high:
            wm.roadmap.append({"phase": "Phase 1", "title": "Core required skills (do these first)", "items": [r["skill"] for r in high]})
        if med:
            wm.roadmap.append({"phase": f"Phase {len(wm.roadmap) + 1}", "title": "Preferred skills (stand out)", "items": [r["skill"] for r in med]})
        if low:
            wm.roadmap.append({"phase": f"Phase {len(wm.roadmap) + 1}", "title": "Tools to practise", "items": [r["skill"] for r in low]})
        if not wm.roadmap:
            wm.roadmap.append({"phase": "Next step", "title": "Strengthen what you know", "items": ["Build a larger project using the matched skills"]})
