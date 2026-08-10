from core.custom_roles_engine import custom_skill_gap
from core.engine import get_role_overview, skill_gap_analysis


def test_new_role_overview_uses_career_dataset():
    overview = get_role_overview("Computational Biology Engineer")

    assert overview["found_in_career_dataset"] is True
    assert overview["has_exact_skill_data"] is True
    assert overview["description"]
    assert overview["skills"]


def test_custom_role_returns_weighted_score_and_raw_coverage():
    partial = custom_skill_gap(["Python"], "AI Engineer")
    full = custom_skill_gap(
        partial["matched_skills"] + partial["missing_skills"], "AI Engineer"
    )

    assert partial["match_score"] > partial["skill_coverage"]
    assert full["match_score"] == 100
    assert full["skill_coverage"] == 100


def test_dataset_role_returns_weighted_score_and_raw_coverage():
    partial = skill_gap_analysis(["Biology"], "Bioinformatics Scientists")

    assert 0 < partial["match_score"]
    assert 0 < partial["skill_coverage"]
