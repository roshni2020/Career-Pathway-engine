# ── roadmap/roadmap_engine.py ──────────────────────────────────────────────
# Computes a visual career roadmap from the user's current skills
# to a target role, via realistic stepping-stone roles in between.
#
# Builds entirely on top of engine.py — no new data sources needed.
#
# Usage:
#   from roadmap.roadmap_engine import build_roadmap
#   roadmap = build_roadmap(
#       user_skills=["Programming", "Critical Thinking"],
#       target_role="Data Scientists"
#   )
# ──────────────────────────────────────────────────────────────────────────

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import skill_gap_analysis, list_all_roles, get_exact_role_skills
from core.utils import normalize_text


def build_learning_phases(user_skills, target_role, gap, scorer, n_steps=3):
    """Turn prioritized missing skills into measurable learning phases."""
    prioritized = gap["recommended_next_skills"][:n_steps * 3]
    phase_names = ["Core foundations", "Build and practice", "Production readiness"]
    nodes = [{
        "id": "start", "role": "You now", "score": gap["match_score"],
        "type": "start", "skills_to_learn": [],
    }]
    edges, accumulated, previous = [], list(user_skills), "start"

    for index in range(n_steps):
        skills = prioritized[index * 3:(index + 1) * 3]
        if not skills:
            break
        accumulated.extend(item["Skill"] for item in skills)
        score = scorer(accumulated, target_role)["match_score"]
        node_id = f"phase_{index + 1}"
        nodes.append({
            "id": node_id,
            "role": f"Phase {index + 1}: {phase_names[min(index, 2)]}",
            "score": score,
            "type": "stepping_stone",
            "skills_to_learn": skills,
        })
        edges.append({"from": previous, "to": node_id})
        previous = node_id

    nodes.append({
        "id": "target", "role": target_role, "score": 100.0,
        "type": "target", "skills_to_learn": [],
    })
    edges.append({"from": previous, "to": "target"})
    return {
        "user_score": gap["match_score"],
        "projected_score": nodes[-2]["score"] if len(nodes) > 2 else gap["match_score"],
        "target_role": target_role,
        "target_score": 100.0,
        "remaining_skill_count": max(0, len(gap["missing_skills"]) - len(prioritized)),
        "achievable": True,
        "nodes": nodes,
        "edges": edges,
    }


# ── Internal helpers ───────────────────────────────────────────────────────

def _score_all_roles(user_skills):
    """
    Score every role in the dataset against user_skills.
    Returns list of (role, match_score) sorted ascending.
    """
    scores = []
    for role in list_all_roles():
        result = skill_gap_analysis(user_skills, role)
        if "message" not in result:
            scores.append((role, result["match_score"]))
    scores.sort(key=lambda x: x[1])
    return scores


def _find_stepping_stones(user_skills, target_role, target_score, n_steps=3):
    """
    Find n_steps intermediate roles that form a natural progression
    between the user's current level and the target role.

    Strategy:
    - Divide the gap between current score and 100% into n_steps+1 bands
    - Pick the best role from each band
    - Each stepping stone should share skills with the target role
      (to ensure the path is coherent, not random)
    """
    all_scores = _score_all_roles(user_skills)

    # Get target role skills for coherence check
    target_skills_df = get_exact_role_skills(target_role)
    target_skill_set = set()
    if not target_skills_df.empty:
        target_skill_set = {normalize_text(s) for s in target_skills_df["Skill"].tolist()}

    # Filter: exclude target role itself, exclude very low matches
    candidates = [
        (role, score) for role, score in all_scores
        if normalize_text(role) != normalize_text(target_role)
        and score > target_score          # must be above current user score
        and score < 95                    # must not already be at target level
    ]

    if not candidates:
        return []

    # Divide the range into equal bands
    gap       = 100 - target_score
    band_size = gap / (n_steps + 1)

    stepping_stones = []
    used_scores     = set()

    for i in range(1, n_steps + 1):
        band_min = target_score + (i - 1) * band_size
        band_max = target_score + i * band_size

        # Roles in this score band
        band_roles = [
            (role, score) for role, score in candidates
            if band_min <= score < band_max
        ]

        if not band_roles:
            # Widen search if band is empty
            band_roles = [
                (role, score) for role, score in candidates
                if abs(score - (band_min + band_size / 2)) < band_size * 1.5
            ]

        if not band_roles:
            continue

        # Prefer roles that share skills with target role (coherent path)
        def coherence_score(item):
            role, score = item
            role_df = get_exact_role_skills(role)
            if role_df.empty:
                return 0
            role_skills = {normalize_text(s) for s in role_df["Skill"].tolist()}
            overlap = len(role_skills & target_skill_set)
            return overlap

        band_roles.sort(key=coherence_score, reverse=True)
        best_role, best_score = band_roles[0]

        # Avoid duplicate scores
        rounded = round(best_score)
        if rounded not in used_scores:
            stepping_stones.append((best_role, round(best_score, 1)))
            used_scores.add(rounded)

    return stepping_stones


def _skills_to_learn_between(from_skills, to_role, already_learned=None):
    """
    Given a set of skills the user has (or will have after previous steps),
    return the top skills to learn to reach the next role.
    """
    if already_learned is None:
        already_learned = set()

    combined_skills = list(set(from_skills) | already_learned)
    result = skill_gap_analysis(combined_skills, to_role)

    if "message" in result:
        return []

    # Return top 3 missing skills by importance
    return result["recommended_next_skills"][:3]


# ── Public API ─────────────────────────────────────────────────────────────

def build_roadmap(user_skills, target_role, n_steps=3, mapper=None):
    """
    Build a career roadmap from user's current skills to target_role.

    O*NET roles are scored in a generic category vocabulary ("Programming",
    "Critical Thinking"), not real tool names — pass `mapper` (a
    mapper.skill_mapper.SkillMapper instance) to map raw skills like "Python"
    into that vocabulary first. Without it, raw skill names won't match
    anything here and every score in the roadmap will be understated.

    Returns a dict:
    {
        "user_score":     float,        current match % to target
        "target_role":    str,
        "target_score":   100.0,
        "achievable":     bool,         False if user already at 80%+
        "nodes": [
            {
                "id":           str,    unique node id
                "role":         str,    role name ("You" for start node)
                "score":        float,  match % to target role
                "type":         str,    "start" | "stepping_stone" | "target"
                "skills_to_learn": [    top skills needed to reach NEXT node
                    {"Skill": str, "Importance": float}, ...
                ]
            },
            ...
        ],
        "edges": [
            {"from": str, "to": str},   directed connections between nodes
            ...
        ]
    }
    """
    if mapper is not None:
        user_skills = mapper.map_skills(user_skills)["mapped_skills"]

    # Score user against target
    user_result = skill_gap_analysis(user_skills, target_role)

    if "message" in user_result:
        return {
            "error": user_result.get("message"),
            "suggested_roles": user_result.get("suggested_roles", [])
        }

    return build_learning_phases(
        user_skills, target_role, user_result, skill_gap_analysis, n_steps
    )


def print_roadmap(roadmap):
    """Pretty-print a roadmap dict to the console."""
    print("\n" + "=" * 60)
    print("  CAREER ROADMAP")
    print("=" * 60)

    if "error" in roadmap:
        print(f"\n  Error: {roadmap['error']}")
        if roadmap.get("suggested_roles"):
            print("  Did you mean:", ", ".join(roadmap["suggested_roles"]))
        return

    print(f"\n  Target : {roadmap['target_role']}")
    print(f"  Status : {'✅ Already close!' if roadmap['user_score'] >= 80 else '🗺  Roadmap computed'}")

    nodes = roadmap["nodes"]
    edges = roadmap["edges"]

    # Build lookup
    node_map = {n["id"]: n for n in nodes}

    # Walk the path
    path = ["start"]
    visited = {"start"}
    while True:
        next_edges = [e for e in edges if e["from"] == path[-1]]
        if not next_edges:
            break
        next_id = next_edges[0]["to"]
        if next_id in visited:
            break
        path.append(next_id)
        visited.add(next_id)

    for i, node_id in enumerate(path):
        node = node_map[node_id]
        prefix = "  " + ("└─ " if i == len(path) - 1 else "├─ ")
        label  = "🎯" if node["type"] == "target" else ("👤" if node["type"] == "start" else "⬆")
        print(f"\n{prefix}{label}  {node['role']}  ({node['score']}% match)")

        if node["skills_to_learn"]:
            print(f"        Skills to learn next:")
            for s in node["skills_to_learn"]:
                print(f"          → {s['Skill']}  (importance: {s['Importance']})")

        if i < len(path) - 1:
            print("        │")

    print()


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":

    print("TEST 1: Low match user → Data Scientist")
    roadmap = build_roadmap(
        user_skills=["Programming", "Critical Thinking", "Active Listening"],
        target_role="Data Scientists",
        n_steps=3
    )
    print_roadmap(roadmap)

    print("\nTEST 2: Medium match user → Business Intelligence Analysts")
    roadmap2 = build_roadmap(
        user_skills=["Programming", "Critical Thinking", "Mathematics",
                     "Systems Analysis", "Active Learning", "Writing"],
        target_role="Business Intelligence Analysts",
        n_steps=3
    )
    print_roadmap(roadmap2)

    print("\nTEST 3: High match user (should give simple path)")
    roadmap3 = build_roadmap(
        user_skills=["Reading Comprehension", "Speaking", "Active Learning",
                     "Writing", "Judgment and Decision Making", "Mathematics",
                     "Complex Problem Solving", "Systems Evaluation",
                     "Systems Analysis", "Monitoring", "Critical Thinking",
                     "Active Listening", "Programming", "Coordination",
                     "Negotiation", "Persuasion", "Service Orientation",
                     "Social Perceptiveness", "Time Management",
                     "Learning Strategies", "Instructing"],
        target_role="Business Intelligence Analysts",
        n_steps=3
    )
    print_roadmap(roadmap3)
