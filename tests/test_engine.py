# ── test_engine.py ─────────────────────────────────────────────────────────
# Manual test suite for engine.py
# Run with:  python3 test_engine.py
# Each section prints PASS/FAIL + details on failure.
# ──────────────────────────────────────────────────────────────────────────

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from core.engine import (
    get_role_overview,
    skill_gap_analysis,
    compare_roles,
    hidden_roles,
    skill_roi,
    list_all_roles,
)

PASS = "✅ PASS"
FAIL = "❌ FAIL"

errors = []

def check(label, condition, detail=""):
    if condition:
        print(f"  {PASS}  {label}")
    else:
        msg = f"  {FAIL}  {label}"
        if detail:
            msg += f"\n         → {detail}"
        print(msg)
        errors.append(label)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  1. get_role_overview")
print("="*55)

# 1a — role with exact skill data
ov = get_role_overview("Software Developer")
check("1a: found in occupation data",          ov["found_in_occupation_data"])
check("1a: matched_role is set",               bool(ov.get("matched_role")))
check("1a: description is set",                bool(ov.get("description")))
check("1a: has_exact_skill_data is True",      ov.get("has_exact_skill_data") is True)
check("1a: skills list is non-empty",          len(ov.get("skills", [])) > 0)
check("1a: skills contain Importance key",     all("Importance" in s for s in ov.get("skills", [])))

# 1b — role that exists in occupation data but may lack exact skill data (Data Scientist)
ov2 = get_role_overview("Data Scientist")
check("1b: found in occupation data",          ov2["found_in_occupation_data"])
check("1b: matched_role returned",             bool(ov2.get("matched_role")))
if not ov2.get("has_exact_skill_data"):
    check("1b: fallback roles provided",       len(ov2.get("closest_roles_with_skills", [])) > 0)
    check("1b: fallback_skills non-empty",     len(ov2.get("fallback_skills", {})) > 0)

# 1c — completely unknown role
ov3 = get_role_overview("Underwater Basket Weaver")
check("1c: not found returns correct flag",    ov3["found_in_occupation_data"] is False)
check("1c: message key present",               "message" in ov3)

# 1d — role known to be in the tech-filtered dataset
ov4 = get_role_overview("Database Administrator")
check("1d: DB Admin found",                    ov4["found_in_occupation_data"])


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  2. skill_gap_analysis")
print("="*55)

ga = skill_gap_analysis(
    ["Programming", "Critical Thinking", "Active Listening",
     "Mathematics", "Systems Analysis"],
    "Business Intelligence Analysts"
)
check("2a: target_role returned",              ga["target_role"] == "Business Intelligence Analysts")
check("2a: match_score is float 0–100",        0 <= ga["match_score"] <= 100,
      f"got {ga.get('match_score')}")
check("2a: matched_skills is list",            isinstance(ga["matched_skills"], list))
check("2a: missing_skills is list",            isinstance(ga["missing_skills"], list))
check("2a: recommended_next_skills <= 10",    len(ga["recommended_next_skills"]) <= 10)
check("2a: casing preserved (not lowercase)",  any(s[0].isupper() for s in ga["matched_skills"]),
      f"got {ga['matched_skills'][:3]}")
check("2a: Programming matched",               "Programming" in ga["matched_skills"])

# 2b — all skills matched
# Full v2 skill set for this role (42 skills: essential/knowledge/technical_tool/
# transferable) — v2 adds concrete tool rows (Python, SQL, Tableau...) on top of
# the old dataset's 21 generic O*NET categories, so the list must cover both.
all_skills_result = skill_gap_analysis(
    ["Reading Comprehension", "Speaking", "Active Learning", "Writing",
     "Judgment and Decision Making", "Mathematics", "Complex Problem Solving",
     "Systems Evaluation", "Systems Analysis", "Monitoring", "Critical Thinking",
     "Active Listening", "Programming", "Coordination", "Instructing",
     "Negotiation", "Persuasion", "Service Orientation", "Social Perceptiveness",
     "Time Management", "Learning Strategies",
     "Computers and Electronics", "Education and Training", "Communications and Media",
     "Economics and Accounting", "Customer and Personal Service",
     "Administration and Management", "English Language",
     "Structured query language SQL", "Microsoft Power BI", "Tableau",
     "Microsoft PowerPoint", "Python", "Microsoft Excel", "Microsoft Azure software",
     "Microsoft Office software", "Salesforce software",
     "Amazon Web Services AWS software", "SAP software", "SAS", "Snowflake", "R"],
    "Business Intelligence Analysts"
)
check("2b: 100% match when all skills provided",
      all_skills_result["match_score"] == 100.0,
      f"got {all_skills_result.get('match_score')}")

# 2c — role not in dataset
ga_missing = skill_gap_analysis(["Python"], "Nonexistent Role XYZ")
check("2c: missing role returns message key",  "message" in ga_missing)
check("2c: suggested_roles provided",          len(ga_missing.get("suggested_roles", [])) >= 0)

# 2d — empty user skills
ga_empty = skill_gap_analysis([], "Business Intelligence Analysts")
check("2d: empty skills gives 0% match",       ga_empty["match_score"] == 0.0)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  3. compare_roles")
print("="*55)

cr = compare_roles("Business Intelligence Analysts", "Clinical Data Managers")
check("3a: role1 and role2 returned",          cr["role1"] and cr["role2"])
check("3a: common_skills is list",             isinstance(cr["common_skills"], list))
check("3a: only_role1 is list",                isinstance(cr["only_role1"], list))
check("3a: only_role2 is list",                isinstance(cr["only_role2"], list))
check("3a: similarity_score 0–100",            0 <= cr["similarity_score"] <= 100,
      f"got {cr.get('similarity_score')}")
check("3a: skills have correct casing",        all(s[0].isupper() for s in cr["common_skills"]),
      f"sample: {cr['common_skills'][:3]}")

# 3b — same role compared to itself
cr_same = compare_roles("Software Developers", "Software Developers")
check("3b: same role → no unique skills",
      len(cr_same["only_role1"]) == 0 and len(cr_same["only_role2"]) == 0)
check("3b: same role → 100% similarity",       cr_same["similarity_score"] == 100.0)

# 3c — one invalid role
cr_bad = compare_roles("Software Developers", "Totally Fake Role")
check("3c: invalid role returns message",      "message" in cr_bad)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  4. hidden_roles")
print("="*55)

hr = hidden_roles(
    ["Programming", "Critical Thinking", "Systems Analysis",
     "Mathematics", "Complex Problem Solving", "Active Learning", "Writing"],
    top_n=8,
    min_overlap=3
)
check("4a: returns list",                      isinstance(hr, list))
check("4a: returns <= top_n results",          len(hr) <= 8)
check("4a: each result has role key",          all("role" in r for r in hr))
check("4a: each result has score key",         all("score" in r for r in hr))
check("4a: scores are descending",
      all(hr[i]["score"] >= hr[i+1]["score"] for i in range(len(hr)-1)))
check("4a: no non-tech roles in results",
      not any(r["role"] in ["Slaughterers and Meat Packers",
                             "Packers and Packagers, Hand",
                             "Fast Food and Counter Workers"] for r in hr),
      f"got: {[r['role'] for r in hr]}")
check("4a: tech roles appear in results",
      any("Analyst" in r["role"] or "Engineer" in r["role"] or
          "Scientist" in r["role"] or "Developer" in r["role"] or
          "Programmer" in r["role"] or "Statistician" in r["role"]
          for r in hr),
      f"got: {[r['role'] for r in hr]}")

# 4b — empty skills
hr_empty = hidden_roles([], top_n=5)
check("4b: empty skills returns empty list",   hr_empty == [])

# 4c — min_overlap=1 returns more results
hr_loose = hidden_roles(["Programming"], top_n=5, min_overlap=1)
check("4c: min_overlap=1 returns results",     len(hr_loose) > 0)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  5. skill_roi")
print("="*55)

roi = skill_roi(
    ["Programming", "Critical Thinking"],
    "Business Intelligence Analysts"
)
check("5a: current_score present",             "current_score" in roi)
check("5a: roi_skills is list",                isinstance(roi.get("roi_skills", []), list))
check("5a: score_after_learning increases",
      all(roi["roi_skills"][i]["score_after_learning"] <=
          roi["roi_skills"][i+1]["score_after_learning"]
          for i in range(len(roi["roi_skills"])-1)),
      "scores should be non-decreasing")
check("5a: score never exceeds 100",
      all(r["score_after_learning"] <= 100 for r in roi["roi_skills"]))

# 5b — bad role
roi_bad = skill_roi(["Python"], "Nonexistent Role XYZ")
check("5b: bad role returns message",          "message" in roi_bad)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
print("  6. list_all_roles")
print("="*55)

roles = list_all_roles()
check("6a: returns a non-empty list",          len(roles) > 0)
check("6a: list is sorted",                    roles == sorted(roles))
check("6a: contains known tech role",          "Software Developers" in roles or
                                               "Business Intelligence Analysts" in roles)


# ─────────────────────────────────────────────────────────────────────────
print("\n" + "="*55)
if errors:
    print(f"  {len(errors)} test(s) FAILED:")
    for e in errors:
        print(f"    • {e}")
else:
    print(f"  ALL TESTS PASSED 🎉")
print("="*55 + "\n")