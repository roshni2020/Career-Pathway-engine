from ragx.rag_explainer import app_help_reply, career_fallback_reply, immediate_career_reply


def test_app_help_explains_the_efficient_flow_without_an_llm():
    reply = app_help_reply("How do I use EvidPath efficiently?")
    assert "New Analysis" in reply
    assert "Project Evidence Beta" in reply
    assert "Roadmap and Courses" in reply


def test_career_question_stays_on_the_grounded_ai_path():
    assert app_help_reply("What skills do I need for AI Engineer?") is None


def test_slow_llm_fallback_uses_deterministic_gap_data():
    reply = career_fallback_reply({"gap": {
        "target_role": "AI Engineer",
        "match_score": 42.5,
        "missing_skills": ["PyTorch", "Evaluation", "AWS"],
    }})
    assert "42.5% skill coverage" in reply
    assert "PyTorch, Evaluation, AWS" in reply


def test_common_next_skill_question_skips_slow_retrieval():
    context = {"gap": {
        "target_role": "AI Engineer",
        "match_score": 42.5,
        "missing_skills": ["PyTorch"],
    }}
    assert "PyTorch" in immediate_career_reply("What should I learn next?", context)
