# agent/tools.py
import json
import os
import subprocess
from config import JOBS_PATH, SCANNER_PATH, YOUR_PROFILE
from telegram_alert import send_telegram, format_jobs_for_telegram


def _jobs_path():
    return os.path.join(os.path.dirname(__file__), JOBS_PATH)


def load_jobs() -> list:
    path = _jobs_path()
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return json.load(f)


def run_scan(category: str = "", company: str = "", portal_type: str = "") -> dict:
    """
    Run the Node.js job scanner with specific parameters.
    LLM calls this multiple times with different permutations based on user profile.
    category: e.g. 'AI', 'DeFi', 'L2', 'Infrastructure'
    company: e.g. 'Arbitrum', 'Optimism'
    portal_type: e.g. 'ashby', 'lever', 'greenhouse'
    """
    scanner = os.path.join(os.path.dirname(__file__), SCANNER_PATH)

    cmd = ["node", scanner]
    if category:
        cmd += ["--category", category]
    if company:
        cmd += ["--company", company]
    if portal_type:
        cmd += ["--type", portal_type]

    print(f"  🔍 Scanning: {' '.join(cmd[2:]) or 'all'}")

    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=60,
            cwd=os.path.join(os.path.dirname(__file__), "..")
        )

        # Parse summary from output
        output = result.stdout
        new_jobs = 0
        total    = 0

        for line in output.splitlines():
            if "New (not seen):" in line:
                try:
                    new_jobs = int(''.join(filter(str.isdigit, line)))
                except:
                    pass
            if "Total jobs found:" in line:
                try:
                    total = int(''.join(filter(str.isdigit, line)))
                except:
                    pass

        return {
            "success": True,
            "params": {"category": category, "company": company, "portal_type": portal_type},
            "total_found": total,
            "new_jobs": new_jobs,
            "output_summary": output[-500:] if output else ""  # last 500 chars
        }

    except subprocess.TimeoutExpired:
        return {"error": "Scanner timed out after 60s"}
    except Exception as e:
        return {"error": str(e)}


def get_best_matches(top_n: int = 15) -> dict:
    """
    Score and rank all new jobs against user profile.
    Returns top matches sorted by relevance score.
    """
    jobs = load_jobs()
    new_jobs = [j for j in jobs if j.get("status") == "new"]

    # Keywords derived from YOUR_PROFILE
    high_value = [
        "ai", "agent", "automation", "llm", "ml engineer",
        "platform", "infrastructure", "backend", "solutions engineer",
        "developer experience", "devex", "integration engineer",
        "protocol", "blockchain engineer", "core engineer"
    ]
    medium_value = [
        "software engineer", "fullstack", "full stack",
        "python", "golang", "rust", "systems", "distributed",
        "developer tools", "node", "sequencer"
    ]
    negative = [
        "frontend", "mobile", "ios", "android", "designer",
        "marketing", "sales", "finance", "legal", "recruiter",
        "data analyst", "data scientist", "product manager",
        "community", "content", "seo", "copywriter"
    ]

    def score(job):
        title = job.get("title", "").lower()
        if any(kw in title for kw in negative):
            return -1
        s  = sum(3 for kw in high_value   if kw in title)
        s += sum(1 for kw in medium_value if kw in title)
        return s

    scored = [(j, score(j)) for j in new_jobs]
    scored = [(j, s) for j, s in scored if s > 0]  # drop negatives
    scored.sort(key=lambda x: x[1], reverse=True)

    top = [j for j, _ in scored[:top_n]]

    return {
        "total_new": len(new_jobs),
        "total_matched": len(scored),
        "top_matches": top
    }


def send_job_alert(jobs: list = None, title: str = "Top Job Matches") -> dict:
    """
    Send job alert via Telegram.
    If jobs not provided, fetches best matches automatically.
    """
    if not jobs:
        result = get_best_matches(top_n=15)
        jobs = result["top_matches"]

    if not jobs:
        return {"error": "No matching jobs found to send"}

    message = format_jobs_for_telegram(jobs, title)
    return send_telegram(message)


def get_stats() -> dict:
    """Overview of all tracked jobs"""
    jobs = load_jobs()
    by_status   = {}
    by_category = {}

    for j in jobs:
        s = j.get("status", "unknown")
        c = j.get("category", "unknown")
        by_status[s]   = by_status.get(s, 0) + 1
        by_category[c] = by_category.get(c, 0) + 1

    return {
        "total_jobs": len(jobs),
        "by_status": by_status,
        "by_category": sorted(by_category.items(), key=lambda x: x[1], reverse=True)
    }