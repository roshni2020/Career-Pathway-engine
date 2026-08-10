from core.engine import combine_evidence_scores, calculate_project_evidence_score


def test_combined_evidence_score_is_explicit_and_deterministic():
    assert combine_evidence_scores(60, 40) == 52
    assert combine_evidence_scores(100, 100) == 100


def test_project_evidence_scores_five_visible_dimensions():
    score, dimensions = calculate_project_evidence_score(
        ["FastAPI", "RAG", "PostgreSQL", "pytest", "Docker"]
    )
    assert score == 100
    assert all(dimensions.values())
