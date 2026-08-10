# ── skill_gap.py ───────────────────────────────────────────────────────────
# Human-readable CLI interface for skill gap analysis.
# Uses engine.py for all data logic — no duplicate code.
#
# Usage:
#   python3 skill_gap.py
#   (edit the USER_SKILLS and TARGET_ROLE variables at the bottom)
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import skill_gap_analysis, skill_roi, get_role_overview, hidden_roles
from core.utils import format_skill_list, format_skill_importance_list


def print_skill_gap(user_skills, target_role):
    """Run and pretty-print a full skill gap analysis."""

    print("\n" + "=" * 55)
    print("  SKILL GAP ANALYSIS")
    print("=" * 55)

    result = skill_gap_analysis(user_skills, target_role)

    # Handle missing role
    if "message" in result:
        print(f"\n  Role not found: {result['message']}")
        if result.get("suggested_roles"):
            print("\n  Did you mean one of these?")
            for r in result["suggested_roles"]:
                print(f"    • {r}")
        return

    print(f"\n  Target Role : {result['target_role']}")
    print(f"  Your Skills : {', '.join(user_skills)}")
    print(f"  Match Score : {result['match_score']}%")

    # Matched skills
    print(f"\n  ✅ Matched Skills ({len(result['matched_skills'])}):")
    if result["matched_skills"]:
        print(format_skill_list(result["matched_skills"]))
    else:
        print("    (none)")

    # Missing skills
    print(f"\n  ❌ Missing Skills ({len(result['missing_skills'])}):")
    if result["missing_skills"]:
        print(format_skill_list(result["missing_skills"]))
    else:
        print("    (none — perfect match!)")

    # Top recommended skills to learn next
    print(f"\n  📚 Recommended to Learn Next (by importance):")
    if result["recommended_next_skills"]:
        print(format_skill_importance_list(result["recommended_next_skills"]))
    else:
        print("    (nothing to recommend)")

    print()


def print_skill_roi(user_skills, target_role):
    """Print skill ROI — which skill to learn for the biggest score jump."""

    print("=" * 55)
    print("  SKILL ROI — WHAT TO LEARN FIRST")
    print("=" * 55)

    result = skill_roi(user_skills, target_role)

    if "message" in result:
        print(f"\n  {result['message']}")
        return

    print(f"\n  Current match score : {result['current_score']}%")
    print(f"\n  If you learn each skill in this order:")
    print(f"  {'Skill':<35} {'Importance':>10}   {'Score After':>11}")
    print("  " + "-" * 60)
    for item in result["roi_skills"]:
        print(f"  {item['skill']:<35} {item['importance']:>10.2f}   {item['score_after_learning']:>10.1f}%")
    print()


def print_hidden_roles(user_skills, top_n=5):
    """Print roles that best match the user's current skills."""

    print("=" * 55)
    print("  HIDDEN ROLES — WHERE YOU ALREADY FIT")
    print("=" * 55)

    results = hidden_roles(user_skills, top_n=top_n, min_overlap=2)

    if not results:
        print("\n  No matching roles found. Try adding more skills.")
        return

    print(f"\n  Based on: {', '.join(user_skills)}\n")
    print(f"  {'Role':<40} {'Score':>6}  {'Matched':>7}  {'Of Total':>8}")
    print("  " + "-" * 66)
    for r in results:
        print(
            f"  {r['role']:<40} {r['score']:>5.1f}%"
            f"  {r['matched_skills_count']:>7}  {r['role_total_skills']:>8}"
        )
    print()


# ── Run directly ──────────────────────────────────────────────────────────
if __name__ == "__main__":

    # ✏️  Edit these to try different inputs
    USER_SKILLS = [
        "Programming",
        "Critical Thinking",
        "Active Listening",
        "Mathematics",
        "Systems Analysis",
    ]

    TARGET_ROLE = "Business Intelligence Analysts"

    print_skill_gap(USER_SKILLS, TARGET_ROLE)
    print_skill_roi(USER_SKILLS, TARGET_ROLE)
    print_hidden_roles(USER_SKILLS, top_n=8)