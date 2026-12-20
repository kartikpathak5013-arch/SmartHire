"""
skill_extractor.py
------------------
Finds technical skills inside resume text using Regular Expressions.

How it works (simple explanation):
1. Every skill in data/skills.json has a name and a list of aliases
   (e.g. "JavaScript" -> "JS", "ES6").
2. For every alias we build a regular expression with "word boundaries" so that
   "Java" does NOT match inside "JavaScript" and "SQL" does NOT match inside "MySQL".
3. Matching is case-insensitive ("python" == "Python").
"""

import json
import re
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"

# Characters that may NOT touch a skill name on either side.
# (letters, digits, '+' and '#' so that "C" is not found in "C++" or "C#")
_LEFT_GUARD = r"(?<![A-Za-z0-9+#.])"
_RIGHT_GUARD = r"(?![A-Za-z0-9+#])"


def load_skills(path=None):
    """Load the skills knowledge base and return a dict {skill_name: entry}."""
    path = Path(path) if path else DATA_DIR / "skills.json"
    with open(path, "r", encoding="utf-8") as f:
        data = json.load(f)
    return {entry["name"]: entry for entry in data["skills"]}


def normalize_text(text):
    """Clean the text a little so that matching is reliable."""
    if not text:
        return ""
    text = text.replace("\u00a0", " ")          # non-breaking space
    text = re.sub(r"[\u2010-\u2015]", "-", text)  # fancy dashes -> normal dash
    text = re.sub(r"[ \t]+", " ", text)          # many spaces -> one space
    return text.strip()


def _alias_to_regex(alias):
    """Turn an alias such as 'Power BI' into a safe regex with word boundaries."""
    escaped = re.escape(alias.strip())
    # a space in the alias may be a space or a dash in the resume ("machine-learning")
    escaped = escaped.replace(r"\ ", r"[\s\-]+")
    return _LEFT_GUARD + escaped + _RIGHT_GUARD


def build_patterns(skills):
    """Compile regex patterns for every skill. Returns {skill_name: [compiled, ...]}."""
    patterns = {}
    for name, entry in skills.items():
        compiled = []
        # 1) normal aliases (case-insensitive) - the skill name itself is always included
        # (skills with "skip_name" - like the language "C" - use hand-written patterns instead)
        names = entry.get("aliases", []) if entry.get("skip_name") else [name] + entry.get("aliases", [])
        for alias in names:
            compiled.append(re.compile(_alias_to_regex(alias), re.IGNORECASE))
        # 2) aliases that must match exact capitalisation (e.g. "ML", "REST")
        for alias in entry.get("case_sensitive_aliases", []):
            compiled.append(re.compile(_alias_to_regex(alias)))
        # 3) hand-written regex for tricky skills such as the language "C"
        for raw in entry.get("patterns", []):
            compiled.append(re.compile(raw))
        patterns[name] = compiled
    return patterns


def extract_skills(text, skills, patterns=None):
    """
    Find all known skills in `text`.

    Returns a dict:  {skill_name: {"count": n, "matched_as": ["python", ...]}}
    """
    text = normalize_text(text)
    patterns = patterns or build_patterns(skills)
    found = {}
    for name, regex_list in patterns.items():
        count = 0
        seen = set()
        for rx in regex_list:
            for m in rx.finditer(text):
                count += 1
                seen.add(m.group(0).strip())
        if count:
            found[name] = {"count": count, "matched_as": sorted(seen, key=str.lower)}
    return found


def find_skill_name(skills, typed):
    """
    Convert something a user typed (e.g. 'js', 'powerbi') into a canonical skill name.
    Returns None if it is not in the knowledge base.
    """
    typed_clean = typed.strip().lower()
    if not typed_clean:
        return None
    for name, entry in skills.items():
        options = [name] + entry.get("aliases", []) + entry.get("case_sensitive_aliases", []) + entry.get("typed_aliases", [])
        if typed_clean in [o.lower() for o in options]:
            return name
    return None


def make_custom_skill_entry(name):
    """Create a temporary skill entry for a skill typed by the user that is not in the KB."""
    return {"name": name, "category": "Custom", "aliases": [], "learn": [
        f"Fundamentals of {name}", f"Hands-on practice projects using {name}", f"Real-world use cases of {name}"]}


def group_by_category(skill_names, skills):
    """Group skill names by category -> {category: [skill, ...]} (sorted)."""
    groups = {}
    for s in skill_names:
        cat = skills.get(s, {}).get("category", "Other")
        groups.setdefault(cat, []).append(s)
    return {c: sorted(v) for c, v in sorted(groups.items())}
