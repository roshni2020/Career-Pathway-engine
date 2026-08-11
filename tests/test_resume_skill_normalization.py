from core.custom_roles_engine import custom_skill_gap
from parser.resume_parser import _clean_skills, _education_level


def test_resume_recovery_and_custom_role_aliases():
    skills = _clean_skills(
        ["Python", "OpenAI APIs", "Fast API", "GitHub"],
        "Built a RAG service with Git and CI/CD automation.",
    )
    gap = custom_skill_gap(skills, "AI Engineer")

    assert {
        "Python", "OpenAI API", "FastAPI", "RAG", "Git", "CI/CD pipelines"
    } <= set(gap["matched_skills"])


def test_highest_education_level_is_derived_from_parsed_degrees():
    assert _education_level(["BSc Computing", "MSc Artificial Intelligence"]) == "Master's"
    assert _education_level(["BTech Computer Science"]) == "Undergraduate"
