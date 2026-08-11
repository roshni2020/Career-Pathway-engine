# ── rag/rag_explainer.py ───────────────────────────────────────────────────
# RAG (Retrieval-Augmented Generation) layer for the Career Intelligence Platform.
#
# This IS the RAG pipeline:
#   RETRIEVE  → engine.py / roadmap_engine.py / course_recommender.py
#   AUGMENT   → inject retrieved data into a structured Claude prompt
#   GENERATE  → Claude produces personalised natural language explanation
#
# Four RAG functions:
#   1. explain_skill_gap()    → explains gap analysis results
#   2. explain_roadmap()      → narrates the career roadmap
#   3. explain_courses()      → curates & explains recommended courses
#   4. chat_reply()           → conversational chatbot turn (multi-turn)
#
# Usage:
#   from rag.rag_explainer import explain_skill_gap
#   explanation = explain_skill_gap(gap_result, user_name="Roshni")
#
# API key setup:
#   Set env var: ANTHROPIC_API_KEY=your_key
#   Get a key at: https://console.anthropic.com
# ──────────────────────────────────────────────────────────────────────────

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.anthropic_client import get_api_key as _get_api_key, call_claude as _call_claude, call_claude_messages as _call_claude_messages
from ragx.retriever import evidence_prompt


def _format_skill_list(skills, max_items=8):
    """Format a list of skill strings into a comma-separated string."""
    if not skills:
        return "none"
    display = skills[:max_items]
    result  = ", ".join(display)
    if len(skills) > max_items:
        result += f" (and {len(skills) - max_items} more)"
    return result


def _format_recommended_skills(rec_skills, max_items=5):
    """Format recommended_next_skills list into readable text."""
    if not rec_skills:
        return "none"
    lines = []
    for s in rec_skills[:max_items]:
        lines.append(f"{s['Skill']} (importance: {s['Importance']:.1f}/5)")
    return ", ".join(lines)


# ── Public RAG Functions ───────────────────────────────────────────────────

def explain_skill_gap(gap_result, user_name=None, api_key=None, evidence=None):
    """
    RAG #1 — Explain a skill gap analysis result in plain English.

    RETRIEVE: gap_result from engine.skill_gap_analysis()
    AUGMENT:  build structured prompt with retrieved data
    GENERATE: Claude produces personalised explanation

    Args:
        gap_result: dict returned by engine.skill_gap_analysis()
        user_name:  optional, personalises the response
        api_key:    Anthropic API key (or ANTHROPIC_API_KEY env var)

    Returns:
        str — natural language explanation
    """
    key = _get_api_key(api_key)

    if "message" in gap_result:
        return f"Could not analyse: {gap_result['message']}"

    name_str      = f" for {user_name}" if user_name else ""
    matched_str   = _format_skill_list(gap_result["matched_skills"])
    missing_str   = _format_skill_list(gap_result["missing_skills"])
    rec_str       = _format_recommended_skills(gap_result["recommended_next_skills"])
    match_score   = gap_result["match_score"]
    target_role   = gap_result["target_role"]
    total_missing = len(gap_result["missing_skills"])

    # ── AUGMENT: build the RAG prompt ─────────────────────────────────────
    prompt = f"""You are a career guidance advisor. A user{name_str} has just completed 
a skill gap analysis for the role of "{target_role}".

Here is the retrieved data from our occupational skills database (O*NET):

MATCH SCORE: {match_score}%
MATCHED SKILLS ({len(gap_result['matched_skills'])}): {matched_str}
MISSING SKILLS ({total_missing}): {missing_str}
TOP SKILLS TO LEARN NEXT (ranked by importance): {rec_str}

RETRIEVED CAREER EVIDENCE:
{evidence_prompt(evidence)}

Your task:
1. Open with a brief, encouraging summary of where they stand ({match_score}% ready)
2. Acknowledge their strengths (matched skills) in 1-2 sentences
3. Explain what the most important missing skill actually MEANS in this role's day-to-day work (pick the top 1-2 from the recommended list)
4. Give 2-3 concrete, actionable next steps they can take this week
5. End with a motivating closing sentence

Use the deterministic score exactly as supplied; never recalculate it.
Cite career claims with [S1], [S2], or [S3]. If the evidence is insufficient, say so.

Keep the tone warm, direct and professional. Use plain English, no jargon.
Do not repeat the raw skill names as a list — weave them naturally into sentences.
Maximum 200 words."""

    return _call_claude(prompt, key, max_tokens=400)


def explain_roadmap(roadmap_result, api_key=None):
    """
    RAG #2 — Narrate a career roadmap in plain English.

    RETRIEVE: roadmap_result from roadmap_engine.build_roadmap()
    AUGMENT:  inject path, scores, and skills into a narrative prompt
    GENERATE: Claude tells the user's career story

    Args:
        roadmap_result: dict returned by roadmap_engine.build_roadmap()
        api_key:        Anthropic API key

    Returns:
        str — narrative career roadmap explanation
    """
    key = _get_api_key(api_key)

    if "error" in roadmap_result:
        return f"Could not generate roadmap: {roadmap_result['error']}"

    target_role = roadmap_result["target_role"]
    user_score  = roadmap_result["user_score"]
    nodes       = roadmap_result["nodes"]

    # Build path summary for the prompt
    path_lines = []
    for node in nodes:
        role  = node["role"]
        score = node["score"]
        skills = [s["Skill"] for s in node.get("skills_to_learn", [])]
        skills_str = f" — learn: {', '.join(skills)}" if skills else ""
        path_lines.append(f"  {role} ({score}% match){skills_str}")

    path_str = "\n".join(path_lines)

    # ── AUGMENT ────────────────────────────────────────────────────────────
    prompt = f"""You are a career coach. A user wants to become a "{target_role}" 
and currently matches {user_score}% of the required skills.

Here is their retrieved career pathway from our occupational database:

{path_str}

Write a motivating career narrative that:
1. Acknowledges where they are now ({user_score}% ready)
2. Explains why the stepping-stone roles make sense as a progression
3. For each step, mention why learning those specific skills unlocks the next level
4. Ends with an inspiring statement about reaching the target role

Keep it conversational, warm, and specific to the actual roles and skills shown.
Do not use bullet points — write flowing paragraphs.
Maximum 220 words."""

    return _call_claude(prompt, key, max_tokens=450)


def explain_courses(skill, courses, gap_context=None, api_key=None):
    """
    RAG #3 — Curate and explain YouTube course recommendations for a skill.

    RETRIEVE: courses list from course_recommender.get_courses_for_skill()
    AUGMENT:  inject course data + skill context into curation prompt
    GENERATE: Claude explains which course to pick and why

    Args:
        skill:       O*NET skill name e.g. "Systems Analysis"
        courses:     list of course dicts from course_recommender
        gap_context: optional — the target role, for extra context
        api_key:     Anthropic API key

    Returns:
        str — curated course recommendation with reasoning
    """
    key = _get_api_key(api_key)

    if not courses:
        return f"No courses found for '{skill}'. Try searching YouTube directly for '{skill} tutorial'."

    role_str = f" for someone targeting the role of {gap_context}" if gap_context else ""

    course_lines = []
    for i, c in enumerate(courses, 1):
        views = f"{c['view_count']:,}" if c.get("view_count") else "unknown"
        course_lines.append(
            f"  {i}. \"{c['title']}\" by {c['channel']} "
            f"| Duration: {c.get('duration', 'unknown')} | Views: {views}"
        )
    courses_str = "\n".join(course_lines)

    # ── AUGMENT ────────────────────────────────────────────────────────────
    prompt = f"""You are a learning advisor. A user needs to improve their "{skill}" skill{role_str}.

Here are the YouTube courses retrieved from our recommender:

{courses_str}

Write a short recommendation (3-4 sentences) that:
1. Picks the best course from the list and explains specifically why it fits
2. Mentions what they will concretely learn from it
3. Optionally mentions a second course if it complements the first

Be specific about the course titles. Keep it practical and encouraging.
Do not use bullet points. Maximum 100 words."""

    return _call_claude(prompt, key, max_tokens=200)


def app_help_reply(message):
    """Answer product-navigation questions without paying for or waiting on an LLM."""
    normalized = message.lower()
    if not any(phrase in normalized for phrase in (
        "how to use", "use the app", "use evidpath", "use this app",
        "efficiently", "what can this app do", "where do i start",
    )):
        return None
    return (
        "Start in New Analysis: choose a target role, type your skills or upload a PDF, "
        "and optionally add Project Evidence Beta for a separate project score. "
        "Review skill coverage first, then use Roadmap and Courses for next steps; "
        "Progress tracks learning, Saved Analyses keeps past results, and Profile stores your latest résumé evidence.\n"
        "Ask: Which feature should I use first for my target role?"
    )


def career_fallback_reply(profile_context):
    """Give useful deterministic advice when the optional LLM is unavailable."""
    gap = (profile_context or {}).get("gap")
    if gap:
        missing = gap.get("missing_skills", [])[:3]
        priorities = ", ".join(missing) if missing else "the next skills in your analysis"
        return (
            f"Your saved profile has {gap['match_score']}% skill coverage for {gap['target_role']}. "
            f"Prioritize {priorities}, then open Roadmap for the learning order and Courses for resources.\n"
            "Ask: Why is the first missing skill important for this role?"
        )
    if (profile_context or {}).get("skills"):
        return (
            "I can see your saved skills, but no target role was detected in the question. "
            "Run New Analysis for a specific role or use Explore Roles to find close matches.\n"
            "Ask: Which roles match my saved skills?"
        )
    return (
        "Add skills in New Analysis so I can ground suggestions in your profile instead of guessing.\n"
        "Ask: How do I create my first analysis?"
    )


def immediate_career_reply(message, profile_context):
    """Use exact gap data for common next-skill questions; no retrieval latency needed."""
    normalized = message.lower()
    if (profile_context or {}).get("gap") and any(phrase in normalized for phrase in (
        "learn next", "what should i learn", "next skill", "skills do i need",
        "what am i missing", "missing skills",
    )):
        return career_fallback_reply(profile_context)
    return None


def chat_reply(message, history=None, user_name=None, api_key=None, profile_context=None, evidence=None):
    """
    RAG #4 — Conversational reply for the ChatBot widget.

    RETRIEVE: caller looks up the user's saved skill profile, and — if the
              message names a role — runs it through smart_skill_gap() for
              real numbers (see profile_context below)
    AUGMENT:  inject that into the system prompt
    GENERATE: Claude answers using the real data instead of guessing

    Args:
        message:         the user's latest chat message
        history:         optional list of prior turns, each {"role": "user"|"bot", "text": str}
        user_name:       optional, personalises the response
        api_key:         Anthropic API key (or ANTHROPIC_API_KEY env var)
        profile_context: optional dict from the caller:
            {
                "skills": [str, ...],           # user's saved profile
                "gap": {                        # only if a role was detected in the message
                    "target_role": str,
                    "match_score": float,
                    "matched_skills": [str, ...],
                    "missing_skills": [str, ...],
                }
            }

    Returns:
        str — the assistant's reply
    """
    key = _get_api_key(api_key)

    system = (
        "You are Career AI, the assistant embedded in a career pathway platform. "
        "The platform has these features: New Analysis (typed skills or PDF résumé), "
        "Skill Coverage (deterministic comparison against a target role), Project Evidence Beta "
        "(a separate evidence score with an explicit 60/40 combined summary), Roadmap, Courses, "
        "Progress, Saved Analyses, Profile, Explore Roles, and Job Postings.\n\n"
        "Formatting rules — this renders in a plain-text chat bubble, not markdown:\n"
        "- Never use **, *, #, or any markdown syntax. Plain text only.\n"
        "- Maximum 3 sentences. Be direct, skip preamble and filler.\n"
        "- End with one short follow-up question you'd suggest the user ask next, "
        "on its own line starting with 'Ask: ', based on what they just said."
    )
    if user_name:
        system += f" The user's name is {user_name}."

    if profile_context and profile_context.get("skills"):
        skills_str = ", ".join(profile_context["skills"][:20])
        system += f"\n\nThe user has a saved skill profile: {skills_str}."

        gap = profile_context.get("gap")
        if gap:
            matched = ", ".join(gap["matched_skills"]) or "none of the core skills yet"
            missing = ", ".join(gap["missing_skills"])
            system += (
                f"\nThey're asking about {gap['target_role']}. Real skill-gap data — "
                f"use these exact numbers, don't estimate: {gap['match_score']}% match. "
                f"They already have: {matched}. Missing, in priority order: {missing}."
            )
        else:
            system += (
                " No specific target role detected in this message — if they name one, "
                "you'll get exact match data for it."
            )
    else:
        system += (
            "\n\nYou do not have access to the user's actual skill data in this "
            "conversation — if answering well requires it, tell them which page to "
            "use instead of guessing."
        )

    system += (
        "\n\nRetrieved career evidence:\n"
        + evidence_prompt(evidence)
        + "\nUse this evidence for career claims and cite it as [S1], [S2], or [S3]. "
          "Do not invent a source or change deterministic skill-gap numbers."
    )

    messages = []
    for turn in (history or [])[-10:]:
        role = "assistant" if turn.get("role") == "bot" else "user"
        text = turn.get("text", "")
        if text:
            messages.append({"role": role, "content": text})
    messages.append({"role": "user", "content": message})

    return _call_claude_messages(messages, key, system=system, max_tokens=120, timeout=15)


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    import sys
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

    from core.engine import skill_gap_analysis
    from roadmap.roadmap_engine import build_roadmap

    try:
        api_key = _get_api_key()
    except ValueError as e:
        print(f"\n{e}")
        exit(1)

    USER_SKILLS  = ["Programming", "Critical Thinking", "Active Listening",
                    "Mathematics", "Systems Analysis"]
    TARGET_ROLE  = "Business Intelligence Analysts"

    print("=" * 60)
    print("  RAG EXPLAINER TEST")
    print("=" * 60)

    # --- RAG #1: Skill Gap Explanation ---
    print("\n[1/3] Running skill gap analysis...")
    gap = skill_gap_analysis(USER_SKILLS, TARGET_ROLE)
    print(f"      match_score={gap['match_score']}%, "
          f"missing={len(gap['missing_skills'])} skills")

    print("\n[RAG #1] Generating skill gap explanation...")
    print("-" * 60)
    explanation = explain_skill_gap(gap, user_name="Roshni", api_key=api_key)
    print(explanation)

    # --- RAG #2: Roadmap Narrative ---
    print("\n\n[2/3] Building career roadmap...")
    roadmap = build_roadmap(USER_SKILLS, TARGET_ROLE, n_steps=3)
    path_roles = [n["role"] for n in roadmap.get("nodes", [])]
    print(f"      Path: {' → '.join(path_roles)}")

    print("\n[RAG #2] Generating roadmap narrative...")
    print("-" * 60)
    narrative = explain_roadmap(roadmap, api_key=api_key)
    print(narrative)

    # --- RAG #3: Course Explanation (mock courses, no YouTube key needed) ---
    print("\n\n[3/3] Testing course explanation with sample courses...")
    sample_courses = [
        {
            "title":      "Business Analysis Fundamentals",
            "channel":    "LinkedIn Learning",
            "duration":   "2h 15m",
            "view_count": 125000,
            "url":        "https://youtube.com/watch?v=example1"
        },
        {
            "title":      "Systems Analysis and Design Tutorial",
            "channel":    "freeCodeCamp",
            "duration":   "4h 30m",
            "view_count": 89000,
            "url":        "https://youtube.com/watch?v=example2"
        }
    ]
    print("\n[RAG #3] Generating course recommendation...")
    print("-" * 60)
    course_rec = explain_courses(
        "Systems Analysis",
        sample_courses,
        gap_context=TARGET_ROLE,
        api_key=api_key
    )
    print(course_rec)

    print("\n\n✅ All 3 RAG functions working correctly\n")
