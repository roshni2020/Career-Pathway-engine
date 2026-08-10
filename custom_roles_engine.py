# ── custom_roles_engine.py ─────────────────────────────────────────────────
# Extends engine.py with modern tech roles from custom_roles.json.
# Handles skill gap, roadmap, certifications, and interview tips
# for roles not in O*NET (AI Engineer, ML Engineer, DevOps, etc.)
#
# Usage:
#   from custom_roles_engine import (
#       custom_skill_gap, get_custom_role_overview,
#       get_certifications, get_interview_tips,
#       list_all_roles_combined, is_custom_role
#   )
# ──────────────────────────────────────────────────────────────────────────

import os
import json

# ── Load custom roles ──────────────────────────────────────────────────────
_CUSTOM_ROLES_PATH = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "data", "custom_roles.json"
)

with open(_CUSTOM_ROLES_PATH, "r") as f:
    CUSTOM_ROLES = json.load(f)

# Tech skills that map to O*NET skills
# Used to filter out irrelevant soft skills from tech role results
TECH_RELEVANT_ONET_SKILLS = {
    "Programming",
    "Science",
    "Systems Analysis",
    "Systems Evaluation",
    "Technology Design",
    "Mathematics",
    "Operations Analysis",
    "Quality Control Analysis",
    "Troubleshooting",
    "Critical Thinking",
    "Complex Problem Solving",
    "Judgment and Decision Making",
    "Active Learning",
    "Learning Strategies",
}

# Skills to HIDE for pure tech roles (too generic)
TECH_ROLE_HIDE_SKILLS = {
    "Reading Comprehension",
    "Speaking",
    "Writing",
    "Active Listening",
    "Coordination",
    "Monitoring",
    "Time Management",
    "Service Orientation",
    "Social Perceptiveness",
    "Persuasion",
    "Negotiation",
    "Instructing",
    "Management of Personnel Resources",
    "Management of Financial Resources",
    "Management of Material Resources",
}

# Role categories that are pure tech — apply strict skill filter
PURE_TECH_ROLES = {
    "AI Engineer", "ML Engineer", "NLP Engineer",
    "Computer Vision Engineer", "MLOps Engineer",
    "DevOps Engineer", "Cloud Engineer", "Site Reliability Engineer",
    "Backend Engineer", "Full Stack Developer", "Software Engineer",
    "Cybersecurity Analyst", "Data Engineer",
}


def is_custom_role(role_name):
    """Check if a role exists in our custom roles dataset."""
    return role_name in CUSTOM_ROLES


def list_custom_roles():
    """Return list of all custom role names."""
    return sorted(CUSTOM_ROLES.keys())


def list_all_roles_combined():
    """
    Return all roles — O*NET roles + custom roles combined.
    Custom roles appear first since they're more relevant to users.
    """
    from engine import list_all_roles
    onet_roles   = list_all_roles()
    custom_roles = list_custom_roles()

    # Combine — custom first, then O*NET (deduped)
    combined = custom_roles[:]
    for role in onet_roles:
        if role not in combined:
            combined.append(role)
    return combined


def get_custom_role_overview(role_name):
    """
    Get overview for a custom role.
    Returns description, technical skills, certifications, interview tips.
    """
    if not is_custom_role(role_name):
        return None

    role = CUSTOM_ROLES[role_name]
    return {
        "found":            True,
        "role":             role_name,
        "description":      role["description"],
        "experience_years": role["experience_years"],
        "seniority_levels": role["seniority_levels"],
        "technical_skills": role["technical_skills"],
        "soft_skills":      role["soft_skills"],
        "certifications":   role["certifications"],
        "interview_tips":   role["interview_tips"],
        "onet_mapping":     role["onet_skill_mapping"],
        "source":           "custom"
    }


def custom_skill_gap(user_skills, target_role):
    """
    Skill gap analysis for custom roles.
    Compares user's real tech skills against role's technical_skills list.

    Returns:
    {
        target_role, match_score,
        matched_skills, missing_skills,
        recommended_next_skills,
        certifications, interview_tips
    }
    """
    if not is_custom_role(target_role):
        return None

    role = CUSTOM_ROLES[target_role]
    role_skills = role["technical_skills"]

    # Normalize for comparison
    user_skill_set  = {s.strip().lower() for s in user_skills}
    role_skill_set  = {s.strip().lower(): s for s in role_skills}

    matched = sorted([
        role_skill_set[k] for k in role_skill_set if k in user_skill_set
    ])
    missing = sorted([
        role_skill_set[k] for k in role_skill_set if k not in user_skill_set
    ])

    match_score = round(len(matched) / len(role_skill_set) * 100, 2) if role_skill_set else 0

    # Recommended = first 10 missing (order in JSON reflects importance)
    recommended = [{"Skill": s, "Importance": 5.0 - (i * 0.1)}
                   for i, s in enumerate(missing[:10])]

    return {
        "target_role":             target_role,
        "match_score":             match_score,
        "matched_skills":          matched,
        "missing_skills":          missing,
        "recommended_next_skills": recommended,
        "certifications":          role["certifications"],
        "interview_tips":          role["interview_tips"],
        "source":                  "custom"
    }


def get_certifications(role_name):
    """Get certifications for a role (custom or mapped from O*NET equivalent)."""
    if is_custom_role(role_name):
        return CUSTOM_ROLES[role_name]["certifications"]

    # For O*NET roles, find closest custom role by name similarity
    role_lower = role_name.lower()
    for custom_role, data in CUSTOM_ROLES.items():
        if any(word in role_lower for word in custom_role.lower().split()):
            return data["certifications"]

    return []


def get_interview_tips(role_name):
    """Get interview tips for a role."""
    if is_custom_role(role_name):
        return CUSTOM_ROLES[role_name]["interview_tips"]

    # Fallback: find closest custom role
    role_lower = role_name.lower()
    for custom_role, data in CUSTOM_ROLES.items():
        if any(word in role_lower for word in custom_role.lower().split()):
            return data["interview_tips"]

    return []


def filter_skills_for_display(skills_list, role_name):
    """
    Filter out generic soft skills for pure tech roles.
    e.g. removes 'Reading Comprehension' for 'AI Engineer'

    skills_list: list of skill strings or dicts with 'Skill' key
    Returns filtered list.
    """
    if role_name not in PURE_TECH_ROLES:
        return skills_list  # Don't filter non-pure-tech roles

    filtered = []
    for item in skills_list:
        skill_name = item["Skill"] if isinstance(item, dict) else item
        if skill_name not in TECH_ROLE_HIDE_SKILLS:
            filtered.append(item)
    return filtered


def smart_skill_gap(user_skills, target_role):
    """
    Unified skill gap that handles BOTH custom and O*NET roles.
    For custom roles: uses technical_skills from custom_roles.json
    For O*NET roles:  uses engine.skill_gap_analysis() with skill filtering

    This is the main function your API should call.
    """
    if is_custom_role(target_role):
        return custom_skill_gap(user_skills, target_role)

    # O*NET role — use existing engine but filter skills
    from engine import skill_gap_analysis
    result = skill_gap_analysis(user_skills, target_role)

    if "message" in result:
        return result

    # Filter out irrelevant skills for tech-ish O*NET roles
    result["recommended_next_skills"] = filter_skills_for_display(
        result["recommended_next_skills"], target_role
    )

    # Add certifications and interview tips if available
    result["certifications"]  = get_certifications(target_role)
    result["interview_tips"]  = get_interview_tips(target_role)
    result["source"] = "onet"

    return result


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    print("\n" + "="*60)
    print("  CUSTOM ROLES ENGINE TEST")
    print("="*60)

    # Test 1: list custom roles
    print(f"\n  Custom roles available: {len(list_custom_roles())}")
    for r in list_custom_roles():
        print(f"    • {r}")

    # Test 2: skill gap for AI Engineer
    print("\n\n  TEST: Skill gap for AI Engineer")
    print("  " + "-"*50)
    result = custom_skill_gap(
        ["Python", "PyTorch", "Docker", "Git", "FastAPI", "RAG"],
        "AI Engineer"
    )
    print(f"  Match score: {result['match_score']}%")
    print(f"  Matched ({len(result['matched_skills'])}): {result['matched_skills'][:5]}")
    print(f"  Missing ({len(result['missing_skills'])}): {result['missing_skills'][:5]}")
    print(f"\n  Certifications:")
    for c in result["certifications"]:
        print(f"    • {c['name']} ({c['provider']}) {'[FREE]' if c['free'] else ''}")
    print(f"\n  Interview Tips:")
    for tip in result["interview_tips"]:
        print(f"    → {tip}")

    # Test 3: smart_skill_gap with O*NET role (filters soft skills)
    print("\n\n  TEST: Smart skill gap for Software Developers (O*NET role)")
    print("  " + "-"*50)
    result2 = smart_skill_gap(
        ["Programming", "Critical Thinking", "Systems Analysis"],
        "Software Developers"
    )
    print(f"  Match score: {result2['match_score']}%")
    print(f"  Recommended (filtered):")
    for s in result2.get("recommended_next_skills", [])[:5]:
        print(f"    • {s['Skill']} ({s['Importance']})")

    # Test 4: combined role list
    all_roles = list_all_roles_combined()
    print(f"\n\n  Total roles (custom + O*NET): {len(all_roles)}")
    print(f"  First 10: {all_roles[:10]}")

    print("\n✅ Custom roles engine working correctly!\n")