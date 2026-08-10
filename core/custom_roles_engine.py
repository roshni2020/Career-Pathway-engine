# ── custom_roles_engine.py ─────────────────────────────────────────────────
# Extends engine.py with modern tech roles from custom_roles.json.
# Handles skill gap, roadmap, certifications, and interview tips
# for roles not in O*NET (AI Engineer, ML Engineer, DevOps, etc.)
#
# Usage:
#   from core.custom_roles_engine import (
#       custom_skill_gap, get_custom_role_overview,
#       get_certifications, get_interview_tips,
#       list_all_roles_combined, is_custom_role
#   )
# ──────────────────────────────────────────────────────────────────────────

import os
import json
import re

# ── Load custom roles ──────────────────────────────────────────────────────
_CUSTOM_ROLES_PATH = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "data", "custom_roles.json"
)

with open(_CUSTOM_ROLES_PATH, "r", encoding="utf-8") as f:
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

CUSTOM_SKILL_ALIASES = {
    "openai apis": "openai api",
    "ci cd": "ci cd pipelines",
    "cicd": "ci cd pipelines",
    "fast api": "fastapi",
    "github": "git",
}


def _canonical_custom_skill(skill):
    normalized = re.sub(r"[\s\-_./]+", " ", skill.strip().lower())
    return CUSTOM_SKILL_ALIASES.get(normalized, normalized)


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
    from core.engine import list_all_roles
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

    user_skill_set = {_canonical_custom_skill(s) for s in user_skills}

    # Preserve technical_skills' JSON order (== importance order) — do NOT
    # alphabetize, that discards the intentional ranking (Python before
    # PyTorch before LangChain, etc.)
    matched = [s for s in role_skills if _canonical_custom_skill(s) in user_skill_set]
    missing = [s for s in role_skills if _canonical_custom_skill(s) not in user_skill_set]

    from core.engine import calculate_skill_scores, get_exact_role_skills

    dataset_rows = get_exact_role_skills(target_role).to_dict(orient="records")
    priorities = {
        _canonical_custom_skill(row["Skill"]): row for row in dataset_rows
    }
    scoring_rows = [
        {
            "Skill": skill,
            "Priority": priorities.get(_canonical_custom_skill(skill), {}).get("Priority", "recommended"),
        }
        for skill in role_skills
    ]
    match_score, skill_coverage = calculate_skill_scores(
        scoring_rows, matched, normalizer=_canonical_custom_skill
    )

    # Recommended = first 10 missing (order in JSON reflects importance)
    recommended = [{"Skill": s, "Importance": 5.0 - (i * 0.1)}
                   for i, s in enumerate(missing[:10])]

    return {
        "target_role":             target_role,
        "match_score":             match_score,
        "skill_coverage":          skill_coverage,
        "matched_skills":          matched,
        "missing_skills":          missing,
        "recommended_next_skills": recommended,
        "certifications":          role["certifications"],
        "interview_tips":          role["interview_tips"],
        "source":                  "custom"
    }


def custom_skill_roi(user_skills, target_role, top_n=10):
    """
    ROI ranking for custom roles — mirrors core.engine.skill_roi, but built
    on custom_skill_gap since custom roles aren't in the O*NET skills table
    that skill_roi's O*NET-only lookups depend on.
    """
    gap = custom_skill_gap(user_skills, target_role)
    if gap is None:
        return {"message": f"Role '{target_role}' not found"}

    current_score = gap["match_score"]
    learned = list(user_skills)
    roi_list = []
    for skill in gap["recommended_next_skills"][:top_n]:
        learned.append(skill["Skill"])
        running_score = custom_skill_gap(learned, target_role)["match_score"]
        roi_list.append({
            "skill":               skill["Skill"],
            "importance":          skill["Importance"],
            "score_after_learning": min(running_score, 100.0)
        })

    return {
        "target_role":   target_role,
        "current_score": current_score,
        "roi_skills":    roi_list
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


def smart_skill_gap(user_skills, target_role, mapper=None):
    """
    Unified skill gap that handles BOTH custom and O*NET roles.

    For custom roles: uses technical_skills from custom_roles.json directly —
                       user_skills should be real skill/tool names (e.g.
                       "Python", "PyTorch"), matched exactly.
    For O*NET roles:  O*NET's 35 skills are generic categories ("Programming",
                       "Critical Thinking"), not tool names, so real skill
                       names won't match them as-is. If `mapper` (a
                       mapper.skill_mapper.SkillMapper instance) is given,
                       user_skills are mapped to that category vocabulary
                       first. Without a mapper, falls back to comparing
                       user_skills as-is — only correct if the caller already
                       passed O*NET category names.

    This is the main function your API should call.
    """
    if is_custom_role(target_role):
        return custom_skill_gap(user_skills, target_role)

    # O*NET role — bridge real skill names to O*NET's category vocabulary
    from core.engine import skill_gap_analysis

    skills_for_match = user_skills
    if mapper is not None:
        skills_for_match = mapper.map_skills(user_skills)["mapped_skills"]

    result = skill_gap_analysis(skills_for_match, target_role)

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


def custom_roadmap(user_skills, target_role, n_steps=3):
    """
    Build a career roadmap toward a custom tech role (AI Engineer, MLOps Engineer, etc.)
    using that role's own technical_skills — NOT its O*NET soc_equivalent.

    The soc_equivalent exists for display/certification lookups, not for roadmap math:
    O*NET stepping stones are scored against generic soft-skill categories (Programming,
    Critical Thinking...) which has no coherent relationship to a tech stack like
    PyTorch/LangChain/RAG. Using it here made every custom role's roadmap collapse to
    the same "Software Developers" target with generic skill recommendations.

    Stepping stones are instead other custom roles, picked by technical_skills overlap
    with the target — same divide-into-bands strategy as roadmap_engine.build_roadmap().

    Returns the same node/edge shape as build_roadmap() so explain_roadmap() and the
    frontend roadmap view work unchanged.
    """
    if not is_custom_role(target_role):
        return None

    gap = custom_skill_gap(user_skills, target_role)
    from roadmap.roadmap_engine import build_learning_phases
    return build_learning_phases(
        user_skills, target_role, gap, custom_skill_gap, n_steps
    )

    # Legacy role-as-step roadmap retained below temporarily for reference.
    user_score = gap["match_score"]

    # Already close — trivial roadmap, same convention as the O*NET version
    if user_score >= 80:
        return {
            "user_score":   user_score,
            "target_role":  target_role,
            "target_score": 100.0,
            "achievable":   True,
            "message":      f"You're already {user_score}% ready! Focus on the remaining skills.",
            "remaining_skills": gap["recommended_next_skills"],
            "nodes": [
                {"id": "start", "role": "You", "score": user_score, "type": "start",
                 "skills_to_learn": gap["recommended_next_skills"][:3]},
                {"id": "target", "role": target_role, "score": 100.0, "type": "target",
                 "skills_to_learn": []},
            ],
            "edges": [{"from": "start", "to": "target"}]
        }

    target_skill_set = {s.strip().lower() for s in CUSTOM_ROLES[target_role]["technical_skills"]}

    # Score every OTHER custom role as a potential stepping stone
    candidates = []
    for role_name in CUSTOM_ROLES:
        if role_name == target_role:
            continue
        role_score = custom_skill_gap(user_skills, role_name)["match_score"]
        if role_score <= user_score or role_score >= 95:
            continue
        role_skill_set = {s.strip().lower() for s in CUSTOM_ROLES[role_name]["technical_skills"]}
        overlap = len(role_skill_set & target_skill_set)
        candidates.append((role_name, role_score, overlap))

    nodes = [{"id": "start", "role": "You", "score": user_score, "type": "start", "skills_to_learn": []}]
    edges = []

    if not candidates:
        # No coherent intermediate role available — go straight to target
        nodes.append({
            "id": "target", "role": target_role, "score": 100.0, "type": "target",
            "skills_to_learn": gap["recommended_next_skills"][:5]
        })
        edges.append({"from": "start", "to": "target"})
        return {
            "user_score": user_score, "target_role": target_role,
            "target_score": 100.0, "achievable": True, "nodes": nodes, "edges": edges
        }

    # Divide the score gap into bands, pick the best-overlap role per band
    band_size = (100 - user_score) / (n_steps + 1)
    stones = []
    used_roles = set()

    for i in range(1, n_steps + 1):
        band_min = user_score + (i - 1) * band_size
        band_max = user_score + i * band_size
        band = [c for c in candidates if band_min <= c[1] < band_max and c[0] not in used_roles]
        if not band:
            band = [c for c in candidates if c[0] not in used_roles]
        if not band:
            continue
        band.sort(key=lambda c: (-c[2], -c[1]))  # prefer skill overlap, then higher score
        best = band[0]
        stones.append(best)
        used_roles.add(best[0])

    stones.sort(key=lambda c: c[1])  # walk the path in increasing-score order

    accumulated = {s.strip().lower() for s in user_skills}
    prev_id = "start"

    for i, (stone_role, stone_score, _) in enumerate(stones):
        node_id = f"step_{i+1}"
        skills_needed = custom_skill_gap(list(accumulated), stone_role)["recommended_next_skills"][:3]
        for s in skills_needed:
            accumulated.add(s["Skill"].strip().lower())
        nodes.append({
            "id": node_id, "role": stone_role, "score": stone_score,
            "type": "stepping_stone", "skills_to_learn": skills_needed
        })
        edges.append({"from": prev_id, "to": node_id})
        prev_id = node_id

    final_skills = custom_skill_gap(list(accumulated), target_role)["recommended_next_skills"][:5]
    nodes.append({
        "id": "target", "role": target_role, "score": 100.0,
        "type": "target", "skills_to_learn": final_skills
    })
    edges.append({"from": prev_id, "to": "target"})

    return {
        "user_score": user_score, "target_role": target_role,
        "target_score": 100.0, "achievable": True, "nodes": nodes, "edges": edges
    }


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
