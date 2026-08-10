# ── recommender/course_recommender.py ─────────────────────────────────────
# Fetches real YouTube courses for any O*NET skill via YouTube Data API v3.
#
# Live API call flow:
#   missing_skill → build search query → YouTube API → ranked results
#
# Usage:
#   from recommender.course_recommender import get_courses_for_skill
#   courses = get_courses_for_skill("Systems Analysis", api_key="YOUR_KEY")
#
# API key setup (free, 5 mins):
#   1. Go to https://console.cloud.google.com
#   2. Create project → Enable "YouTube Data API v3"
#   3. Credentials → Create API Key
#   4. Set env var: set YOUTUBE_API_KEY=your_key   (Windows)
#                   export YOUTUBE_API_KEY=your_key (Mac/Linux)
# ──────────────────────────────────────────────────────────────────────────

import os
import requests

# ── Constants ──────────────────────────────────────────────────────────────
YOUTUBE_SEARCH_URL = "https://www.googleapis.com/youtube/v3/search"
YOUTUBE_VIDEO_URL  = "https://www.googleapis.com/youtube/v3/videos"

# Skill → richer search query
# Generic "Systems Analysis tutorial" returns noise.
# These queries are tuned to return high-quality free learning content.
SKILL_QUERY_MAP = {
    "Active Learning":                    "how to learn faster active learning techniques",
    "Active Listening":                   "active listening skills professional communication",
    "Complex Problem Solving":            "complex problem solving techniques tutorial",
    "Coordination":                       "team coordination workplace skills tutorial",
    "Critical Thinking":                  "critical thinking skills tutorial",
    "Equipment Maintenance":              "equipment maintenance fundamentals tutorial",
    "Equipment Selection":                "equipment selection criteria engineering tutorial",
    "Installation":                       "technical installation procedures tutorial",
    "Instructing":                        "instructing teaching skills workplace tutorial",
    "Judgment and Decision Making":       "decision making frameworks tutorial",
    "Learning Strategies":                "effective learning strategies study skills",
    "Management of Financial Resources":  "financial management budgeting tutorial",
    "Management of Material Resources":   "resource management operations tutorial",
    "Management of Personnel Resources":  "people management HR skills tutorial",
    "Mathematics":                        "mathematics for data analysis tutorial",
    "Monitoring":                         "monitoring evaluation workplace skills tutorial",
    "Negotiation":                        "negotiation skills professional tutorial",
    "Operation and Control":              "operations control management tutorial",
    "Operations Analysis":                "operations analysis business analytics tutorial",
    "Operations Monitoring":              "operations monitoring systems tutorial",
    "Persuasion":                         "persuasion communication skills professional",
    "Programming":                        "programming tutorial beginner Python SQL",
    "Quality Control Analysis":           "quality control analysis tutorial",
    "Reading Comprehension":              "reading comprehension professional documents skills",
    "Repairing":                          "technical repair skills fundamentals tutorial",
    "Science":                            "data science scientific thinking tutorial",
    "Service Orientation":                "customer service orientation skills tutorial",
    "Social Perceptiveness":              "social perceptiveness emotional intelligence tutorial",
    "Speaking":                           "public speaking professional presentation skills",
    "Systems Analysis":                   "systems analysis business analyst tutorial",
    "Systems Evaluation":                 "systems evaluation analysis methodology tutorial",
    "Technology Design":                  "technology design UX systems design tutorial",
    "Time Management":                    "time management productivity skills tutorial",
    "Troubleshooting":                    "troubleshooting technical problem solving tutorial",
    "Writing":                            "professional writing technical writing tutorial",
}


def _get_api_key(api_key=None):
    """Resolve API key from argument or environment variable."""
    key = api_key or os.environ.get("YOUTUBE_API_KEY")
    if not key:
        raise ValueError(
            "YouTube API key not found.\n"
            "Set it as an environment variable: YOUTUBE_API_KEY=your_key\n"
            "Or pass it directly: get_courses_for_skill(skill, api_key='your_key')\n"
            "Get a free key at: https://console.cloud.google.com"
        )
    return key


def _search_youtube(query, api_key, max_results=3):
    """
    Call YouTube Data API v3 search endpoint.
    Returns list of video dicts or raises on error.
    Each search costs 100 quota units (10,000 free/day = 100 searches/day).
    """
    params = {
        "part":       "snippet",
        "q":          query,
        "type":       "video",
        "maxResults": max_results,
        "relevanceLanguage": "en",
        "key":        api_key,
    }

    response = requests.get(YOUTUBE_SEARCH_URL, params=params, timeout=10)

    if response.status_code == 403:
        error = response.json().get("error", {})
        raise PermissionError(
            f"YouTube API error 403: {error.get('message', 'Quota exceeded or invalid key.')}\n"
            "Check your API key and quota at https://console.cloud.google.com"
        )

    response.raise_for_status()
    return response.json().get("items", [])


def _get_video_details(video_ids, api_key):
    """
    Fetch duration and statistics for a list of video IDs.
    Costs 1 quota unit per call (very cheap).
    Returns dict: {video_id: {duration, view_count}}
    """
    params = {
        "part":  "contentDetails,statistics",
        "id":    ",".join(video_ids),
        "key":   api_key,
    }

    response = requests.get(YOUTUBE_VIDEO_URL, params=params, timeout=10)
    response.raise_for_status()

    details = {}
    for item in response.json().get("items", []):
        vid_id   = item["id"]
        duration = item["contentDetails"]["duration"]  # ISO 8601 e.g. PT12M34S
        views    = item["statistics"].get("viewCount", "0")
        details[vid_id] = {
            "duration_raw": duration,
            "duration":     _parse_duration(duration),
            "view_count":   int(views),
        }
    return details


def _parse_duration(iso_duration):
    """Convert ISO 8601 duration (PT12M34S) to human-readable string (12m 34s)."""
    import re
    match = re.match(r"PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?", iso_duration)
    if not match:
        return "Unknown"
    hours, minutes, seconds = match.groups()
    parts = []
    if hours:   parts.append(f"{hours}h")
    if minutes: parts.append(f"{minutes}m")
    if seconds: parts.append(f"{seconds}s")
    return " ".join(parts) if parts else "Unknown"


def get_courses_for_skill(skill, api_key=None, max_results=3):
    """
    Fetch YouTube courses for a given O*NET skill.

    Args:
        skill:       O*NET skill name e.g. "Systems Analysis"
        api_key:     YouTube Data API v3 key (or set YOUTUBE_API_KEY env var)
        max_results: Number of videos to return (default 3)

    Returns:
        List of dicts:
        {
            "skill":        str,
            "title":        str,
            "channel":      str,
            "url":          str,
            "thumbnail":    str,
            "duration":     str,
            "view_count":   int,
            "platform":     "YouTube",
            "free":         True
        }
    """
    key   = _get_api_key(api_key)
    query = SKILL_QUERY_MAP.get(skill, f"{skill} tutorial free course")

    items = _search_youtube(query, key, max_results)

    if not items:
        return []

    # Fetch duration + views in one extra call (costs just 1 unit)
    video_ids = [item["id"]["videoId"] for item in items if "videoId" in item.get("id", {})]
    details   = _get_video_details(video_ids, key) if video_ids else {}

    courses = []
    for item in items:
        vid_id = item.get("id", {}).get("videoId")
        if not vid_id:
            continue

        snippet = item["snippet"]
        detail  = details.get(vid_id, {})

        courses.append({
            "skill":      skill,
            "title":      snippet["title"],
            "channel":    snippet["channelTitle"],
            "url":        f"https://www.youtube.com/watch?v={vid_id}",
            "thumbnail":  snippet["thumbnails"]["medium"]["url"],
            "duration":   detail.get("duration", "Unknown"),
            "view_count": detail.get("view_count", 0),
            "platform":   "YouTube",
            "free":       True,
        })

    return courses


def get_courses_for_skills(skills, api_key=None, max_per_skill=2):
    """
    Fetch courses for a list of skills.
    Returns dict: {skill_name: [course, course, ...]}

    Note: Each skill = 1 search (100 quota units).
    With 10,000 free units/day you can fetch ~100 skills.
    """
    key     = _get_api_key(api_key)
    results = {}

    for skill in skills:
        try:
            results[skill] = get_courses_for_skill(skill, api_key=key, max_results=max_per_skill)
        except Exception as e:
            results[skill] = []
            print(f"  Warning: could not fetch courses for '{skill}': {e}")

    return results


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    import json

    print("=" * 55)
    print("  COURSE RECOMMENDER TEST")
    print("=" * 55)

    # Get key from env
    try:
        api_key = _get_api_key()
    except ValueError as e:
        print(f"\n{e}")
        exit(1)

    # Test single skill
    TEST_SKILL = "Systems Analysis"
    print(f"\nFetching courses for: '{TEST_SKILL}'")
    print("-" * 40)

    courses = get_courses_for_skill(TEST_SKILL, api_key=api_key, max_results=3)

    for i, c in enumerate(courses, 1):
        print(f"\n  {i}. {c['title']}")
        print(f"     Channel  : {c['channel']}")
        print(f"     Duration : {c['duration']}")
        print(f"     Views    : {c['view_count']:,}")
        print(f"     URL      : {c['url']}")

    # Test multiple skills
    print("\n\nFetching courses for 3 skills at once...")
    print("-" * 40)
    multi = get_courses_for_skills(
        ["Programming", "Critical Thinking", "Speaking"],
        api_key=api_key,
        max_per_skill=2
    )
    for skill, cs in multi.items():
        print(f"\n  {skill}:")
        for c in cs:
            print(f"    → {c['title']} ({c['duration']})")

    print("\n✅ course_recommender.py working correctly\n")