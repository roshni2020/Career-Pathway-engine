# ── engine.py ──────────────────────────────────────────────────────────────
# Core data engine for the Career Pathway Intelligence Platform.
# All public functions return plain dicts — no printing, no side effects.
# ──────────────────────────────────────────────────────────────────────────

import pandas as pd
from utils import normalize_text, unique_list_keep_order, is_tech_soc


# ── Load datasets once at import time ─────────────────────────────────────
skills_df = pd.read_csv("final_dataset.csv")

occ_df = pd.read_csv("Occupation Data.txt", sep="\t")
occ_df.columns = occ_df.columns.str.strip()

# Filter occupation data to tech roles only (keeps it consistent with the CSV)
_occ_code_col = [c for c in occ_df.columns if "O*NET" in c and "Code" in c][0]
occ_df = occ_df[occ_df[_occ_code_col].apply(is_tech_soc)].reset_index(drop=True)

# Pre-group skills by role for O(1) lookups — avoids iterating full DataFrame
_role_skills_cache = {
    normalize_text(role): group
    for role, group in skills_df.groupby("Role")
}


# ── Internal helpers ───────────────────────────────────────────────────────

def find_role_in_occupation_data(role_name):
    """
    Return the first occupation row whose Title contains role_name (case-insensitive).
    Returns None if not found.
    """
    matches = occ_df[occ_df["Title"].str.contains(role_name, case=False, na=False)]
    return None if matches.empty else matches.iloc[0]


def get_exact_role_skills(role_name):
    """
    Return skills DataFrame for a role using exact (case-insensitive) name match.
    Returns empty DataFrame if role not found.
    Sorted by Importance descending.
    """
    key = normalize_text(role_name)
    group = _role_skills_cache.get(key)
    if group is None:
        return pd.DataFrame()
    return group.sort_values(by="Importance", ascending=False)


def find_closest_roles_with_skills(role_name, limit=5):
    """
    Find the closest roles in the skills dataset to role_name.

    Strategy (in priority order):
      1. All query words present in role name        → highest score
      2. Partial substring match of the full query   → medium score
      3. Any single query word matches               → lowest score

    Only returns roles that actually exist in the skills cache.
    """
    role_name_lower = normalize_text(role_name)
    words = [w for w in role_name_lower.split() if len(w) > 2]

    scored = {}
    for role_key in _role_skills_cache:
        score = 0

        # Full substring match (e.g. "data scientist" in "data scientists")
        if role_name_lower in role_key:
            score += 10

        # Count how many query words appear in the role key
        word_hits = sum(1 for w in words if w in role_key)
        score += word_hits * 2

        if score > 0:
            scored[role_key] = score

    # Sort by score desc, then alphabetically for deterministic output
    sorted_keys = sorted(scored, key=lambda k: (-scored[k], k))

    result = []
    seen = set()
    for role_key in sorted_keys:
        if role_key not in seen:
            seen.add(role_key)
            group = _role_skills_cache[role_key]
            result.append(group["Role"].iloc[0])
        if len(result) >= limit:
            break

    return result


def list_all_roles():
    """Return a sorted list of all role names in the skills dataset."""
    return sorted(skills_df["Role"].dropna().unique().tolist())


# ── Public API ─────────────────────────────────────────────────────────────

def get_role_overview(role_name):
    """
    Look up a role and return its description + skill profile.

    Returns a dict with:
      - found_in_occupation_data (bool)
      - matched_role, description
      - has_exact_skill_data (bool)
      - skills (list)                  — if exact data exists
      - closest_roles_with_skills      — if falling back
      - fallback_skills (dict)         — if falling back
    """
    occ_match = find_role_in_occupation_data(role_name)

    if occ_match is None:
        return {
            "found_in_occupation_data": False,
            "searched_role": role_name,
            "message": f"'{role_name}' was not found in the occupation dataset."
        }

    exact_title = occ_match["Title"]
    description = occ_match["Description"]
    exact_skills = get_exact_role_skills(exact_title)

    if not exact_skills.empty:
        return {
            "found_in_occupation_data": True,
            "searched_role": role_name,
            "matched_role": exact_title,
            "description": description,
            "has_exact_skill_data": True,
            "skills": exact_skills[["Skill", "Importance"]].to_dict(orient="records")
        }

    # No exact skill data — fall back to closest matching roles
    closest_roles = find_closest_roles_with_skills(role_name)

    fallback_skills = {}
    for role in closest_roles:
        role_skills = get_exact_role_skills(role)
        if not role_skills.empty:
            fallback_skills[role] = (
                role_skills[["Skill", "Importance"]].head(10).to_dict(orient="records")
            )

    return {
        "found_in_occupation_data": True,
        "searched_role": role_name,
        "matched_role": exact_title,
        "description": description,
        "has_exact_skill_data": False,
        "closest_roles_with_skills": closest_roles,
        "fallback_skills": fallback_skills
    }


def skill_gap_analysis(user_skills, target_role):
    """
    Compare user_skills against the skill requirements of target_role.

    Returns a dict with:
      - target_role
      - match_score (0–100 %)
      - matched_skills (list, original casing)
      - missing_skills (list, original casing)
      - recommended_next_skills (top 10 missing, ranked by Importance)
    """
    exact_skills = get_exact_role_skills(target_role)

    if exact_skills.empty:
        # Try to find the closest match and suggest it
        closest = find_closest_roles_with_skills(target_role, limit=3)
        return {
            "target_role": target_role,
            "message": f"No exact skill data for '{target_role}'.",
            "suggested_roles": closest
        }

    user_skill_set = {normalize_text(s) for s in user_skills}

    # Build a lowercase→original-case map to preserve dataset casing in output
    role_skills_map = {normalize_text(s): s for s in exact_skills["Skill"].tolist()}

    matched = sorted([role_skills_map[k] for k in role_skills_map if k in user_skill_set])
    missing = sorted([role_skills_map[k] for k in role_skills_map if k not in user_skill_set])

    match_score = (len(matched) / len(role_skills_map)) * 100 if role_skills_map else 0

    missing_df = exact_skills[
        exact_skills["Skill"].isin(missing)
    ].sort_values(by="Importance", ascending=False)

    return {
        "target_role": target_role,
        "match_score": round(match_score, 2),
        "matched_skills": matched,
        "missing_skills": missing,
        "recommended_next_skills": (
            missing_df[["Skill", "Importance"]].head(10).to_dict(orient="records")
        )
    }


def compare_roles(role1, role2):
    """
    Compare the skill profiles of two roles.

    Returns a dict with:
      - role1, role2
      - common_skills
      - only_role1 (skills unique to role1)
      - only_role2 (skills unique to role2)
      - similarity_score (% of combined skills that are shared)
    """
    role1_df = get_exact_role_skills(role1)
    role2_df = get_exact_role_skills(role2)

    missing = [r for r, df in [(role1, role1_df), (role2, role2_df)] if df.empty]
    if missing:
        return {"message": f"No skill data found for: {', '.join(missing)}"}

    role1_map = {s.lower(): s for s in role1_df["Skill"].tolist()}
    role2_map = {s.lower(): s for s in role2_df["Skill"].tolist()}

    common_keys = sorted(set(role1_map) & set(role2_map))
    only1_keys  = sorted(set(role1_map) - set(role2_map))
    only2_keys  = sorted(set(role2_map) - set(role1_map))

    all_skills_count = len(set(role1_map) | set(role2_map))
    similarity = round(len(common_keys) / all_skills_count * 100, 2) if all_skills_count else 0

    return {
        "role1": role1,
        "role2": role2,
        "similarity_score": similarity,
        "common_skills":  [role1_map[k] for k in common_keys],
        "only_role1":     [role1_map[k] for k in only1_keys],
        "only_role2":     [role2_map[k] for k in only2_keys]
    }


def hidden_roles(user_skills, top_n=5, min_overlap=2):
    """
    Discover roles that best match the user's existing skills.

    Scoring: geometric mean of two ratios:
      - role_coverage:  overlap / role_skill_count  (penalises roles with few skills)
      - user_coverage:  overlap / user_skill_count  (rewards how much of user skill is used)

    min_overlap: minimum number of matching skills required (default 2, filters noise).

    Returns a list of dicts sorted by score descending.
    """
    if not user_skills:
        return []

    user_skill_set = {normalize_text(s) for s in user_skills}
    results = []

    for role_key, group in _role_skills_cache.items():
        role_skill_keys = {normalize_text(s) for s in group["Skill"].tolist()}
        role_size = len(role_skill_keys)

        if role_size == 0:
            continue

        overlap = len(user_skill_set & role_skill_keys)
        if overlap < min_overlap:
            continue

        role_coverage = overlap / role_size
        user_coverage = overlap / len(user_skill_set)
        score = (role_coverage * user_coverage) ** 0.5  # geometric mean

        results.append({
            "role":                 group["Role"].iloc[0],
            "score":                round(score * 100, 2),
            "match_ratio":          round(role_coverage * 100, 2),
            "matched_skills_count": overlap,
            "role_total_skills":    role_size
        })

    results.sort(key=lambda x: x["score"], reverse=True)
    return results[:top_n]


def skill_roi(user_skills, target_role, top_n=10):
    """
    Rank missing skills by their ROI — how much each missing skill
    would improve the user's match score for the target role.

    Since each skill contributes equally to match_score (1/total_skills),
    ROI here = Importance score. Higher importance = learn this first.

    Returns a list of dicts: {skill, importance, new_match_score_if_learned}
    """
    gap = skill_gap_analysis(user_skills, target_role)

    if "message" in gap:
        return gap  # pass error through

    total_skills = len(gap["matched_skills"]) + len(gap["missing_skills"])
    score_per_skill = (1 / total_skills) * 100 if total_skills else 0

    exact_skills = get_exact_role_skills(target_role)
    missing_df = exact_skills[
        exact_skills["Skill"].isin(gap["missing_skills"])
    ].sort_values(by="Importance", ascending=False).head(top_n)

    current_score = gap["match_score"]
    roi_list = []
    running_score = current_score

    for _, row in missing_df.iterrows():
        running_score = round(running_score + score_per_skill, 2)
        roi_list.append({
            "skill":               row["Skill"],
            "importance":          row["Importance"],
            "score_after_learning": min(running_score, 100.0)
        })

    return {
        "target_role":    target_role,
        "current_score":  current_score,
        "roi_skills":     roi_list
    }