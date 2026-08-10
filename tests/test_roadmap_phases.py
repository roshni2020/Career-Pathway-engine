from core.custom_roles_engine import custom_roadmap


def test_custom_roadmap_uses_learning_phases_with_increasing_coverage():
    roadmap = custom_roadmap(["Python"], "AI Engineer", n_steps=3)
    phases = [node for node in roadmap["nodes"] if node["type"] == "stepping_stone"]

    assert phases
    assert all(node["role"].startswith("Phase ") for node in phases)
    scores = [roadmap["user_score"], *[node["score"] for node in phases]]
    assert scores == sorted(scores)
    assert roadmap["projected_score"] == phases[-1]["score"]
