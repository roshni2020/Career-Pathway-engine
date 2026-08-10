# ── utils.py ───────────────────────────────────────────────────────────────
# Shared helper functions used across engine.py, skill_gap.py, etc.
# ──────────────────────────────────────────────────────────────────────────


def normalize_text(text):
    """Lowercase + strip whitespace. Used for all case-insensitive comparisons."""
    return str(text).strip().lower()


def unique_list_keep_order(items):
    """Deduplicate a list while preserving insertion order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result


def get_soc_prefix(soc_code):
    """
    Extract the 2-digit major group from an O*NET SOC code.
    e.g. '15-1252.00' → '15'
    """
    return str(soc_code).strip()[:2]


def is_tech_soc(soc_code, prefixes=("11", "13", "15", "17", "19")):
    """
    Return True if the SOC code belongs to a tech-relevant major group.
    Default prefixes match the same whitelist used in combine_data.py.
    """
    return get_soc_prefix(soc_code) in prefixes


def format_skill_list(skills, indent=4):
    """
    Pretty-print a list of skill strings with a leading dash.
    indent: number of spaces before each dash.
    """
    pad = " " * indent
    return "\n".join(f"{pad}- {s}" for s in skills)


def format_skill_importance_list(skill_dicts, indent=4):
    """
    Pretty-print a list of {'Skill': ..., 'Importance': ...} dicts.
    e.g.   - Programming  (4.00)
    """
    pad = " " * indent
    lines = []
    for item in skill_dicts:
        skill = item.get("Skill", "")
        imp   = item.get("Importance", "")
        lines.append(f"{pad}- {skill:<35} ({imp:.2f})" if isinstance(imp, float) else f"{pad}- {skill}")
    return "\n".join(lines)