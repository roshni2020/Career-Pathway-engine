# ── market/job_market.py ───────────────────────────────────────────────────
# Live job-posting counts from Adzuna — grounds skill/role demand in real
# postings instead of static O*NET importance scores.
#
# API key setup (free, 2 mins):
#   1. Sign up at https://developer.adzuna.com
#   2. Copy your app_id + app_key
#   3. Set env vars: ADZUNA_APP_ID=..., ADZUNA_APP_KEY=...
# ──────────────────────────────────────────────────────────────────────────

import os
import requests

ADZUNA_SEARCH_URL = "https://api.adzuna.com/v1/api/jobs/{country}/search/1"


def _get_credentials(app_id=None, app_key=None):
    """Resolve Adzuna credentials from arguments or environment variables."""
    app_id  = app_id or os.environ.get("ADZUNA_APP_ID")
    app_key = app_key or os.environ.get("ADZUNA_APP_KEY")
    if not app_id or not app_key:
        raise ValueError(
            "Adzuna API credentials not found.\n"
            "Set env vars: ADZUNA_APP_ID=your_id  ADZUNA_APP_KEY=your_key\n"
            "Get a free key at: https://developer.adzuna.com"
        )
    return app_id, app_key


def get_job_count(query, country="us", app_id=None, app_key=None):
    """Return the number of live job postings matching `query` (a role or skill name)."""
    app_id, app_key = _get_credentials(app_id, app_key)

    response = requests.get(
        ADZUNA_SEARCH_URL.format(country=country),
        params={
            "app_id":            app_id,
            "app_key":           app_key,
            "what":              query,
            "results_per_page":  1,
        },
        timeout=10,
    )
    response.raise_for_status()
    return response.json().get("count", 0)


def get_job_listings(query, country="us", location=None, max_results=20, app_id=None, app_key=None):
    """
    Return real job postings matching `query` — title, company, location,
    salary (when Adzuna has it), posted date, and the apply URL.
    """
    app_id, app_key = _get_credentials(app_id, app_key)

    params = {
        "app_id":           app_id,
        "app_key":          app_key,
        "what":             query,
        "results_per_page": min(max_results, 50),
        "sort_by":          "date",
    }
    if location:
        params["where"] = location

    response = requests.get(ADZUNA_SEARCH_URL.format(country=country), params=params, timeout=10)
    response.raise_for_status()
    results = response.json().get("results", [])

    return [
        {
            "title":       job.get("title"),
            "company":     (job.get("company") or {}).get("display_name"),
            "location":    (job.get("location") or {}).get("display_name"),
            "salary_min":  job.get("salary_min"),
            "salary_max":  job.get("salary_max"),
            "created":     job.get("created"),
            "apply_url":   job.get("redirect_url"),
        }
        for job in results
    ]


def get_demand_for_skills(skills, country="us", app_id=None, app_key=None):
    """Return {skill: live_job_count}, one Adzuna search per skill. Failed lookups → None."""
    app_id, app_key = _get_credentials(app_id, app_key)

    demand = {}
    for skill in skills:
        try:
            demand[skill] = get_job_count(skill, country=country, app_id=app_id, app_key=app_key)
        except requests.RequestException:
            demand[skill] = None
    return demand


# ── Run directly for testing ───────────────────────────────────────────────
if __name__ == "__main__":
    # No network call — just verifies the missing-credentials error path,
    # since this file has no API key configured in this environment.
    try:
        get_job_count("Python Developer", app_id=None, app_key=None)
        print("❌ FAIL: expected ValueError for missing credentials")
    except ValueError:
        print("✅ PASS: missing-credentials error path works")

    if os.environ.get("ADZUNA_APP_ID") and os.environ.get("ADZUNA_APP_KEY"):
        count = get_job_count("Python Developer")
        print(f"✅ Live check: {count} postings found for 'Python Developer'")
    else:
        print("ℹ️  Set ADZUNA_APP_ID / ADZUNA_APP_KEY to run a live API check.")
