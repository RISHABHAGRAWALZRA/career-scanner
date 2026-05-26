#!/usr/bin/env python3
"""
discover_ats_by_name_duckduckgo.py
==================================

Take `unscannable-companies.json`, use DuckDuckGo to locate the correct
career‑board URL for each company, validate the page with ATS fingerprints,
and write a new file `scan-ready-companies-augmented.json`.

Only companies that match one of the **supported** portals become
scan‑ready; everything else stays unchanged (including the original
`issue: "unsupported_portal"` flag).

Author: ChatGPT – 2024‑06‑23
"""

import json
import re
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import requests
from bs4 import BeautifulSoup
from tqdm import tqdm

# ----------------------------------------------------------------------
# 1️⃣ Configuration
# ----------------------------------------------------------------------
INPUT_FILE  = Path("unscannable-companies.json")
OUTPUT_FILE = Path("scan-ready-companies-augmented.json")

# How many DuckDuckGo results we will examine for each portal.
SEARCH_RESULTS_PER_PORTAL = 5

# Delay between *career‑site* requests (be nice to the host).
PAGE_DELAY = 1.0

# ----------------------------------------------------------------------
# 2️⃣ Supported portals (the ones we can auto‑import)
# ----------------------------------------------------------------------
SUPPORTED_PORTALS = {
    "lever",
    "greenhouse",
    "ashby",
    "breezy",
    "workable",
    "smartrecruiters",
    "icims",
    "jazzhr",
}

# ----------------------------------------------------------------------
# 3️⃣ Mapping portal → domain used in the `site:` query
# ----------------------------------------------------------------------
PORTAL_DOMAINS = {
    "lever":          "lever.co",
    "greenhouse":    "greenhouse.io",
    "ashby":         "ashbyhq.com",
    "breezy":        "breezy.hr",
    "workable":      "workable.com",
    "smartrecruiters": "smartrecruiters.com",
    "icims":         "icims.com",
    "jazzhr":        "jazzhr.com",
}

# ----------------------------------------------------------------------
# 4️⃣ ATS fingerprint table (same as in the previous script)
# ----------------------------------------------------------------------
ATS_FINGERPRINTS = [
    # Lever --------------------------------------------------------------
    {
        "portal_type": "lever",
        "patterns": [
            r"jobs\.lever\.co/([^/\"'>]+)",
            r"api\.lever\.co/v0/postings/([^/\"'>]+)",
        ],
        "api_template": "https://api.lever.co/v0/postings/{portal_id}",
    },
    # Greenhouse ---------------------------------------------------------
    {
        "portal_type": "greenhouse",
        "patterns": [
            r"boards\.greenhouse\.io/([^/\"'>]+)",
            r"greenhouse\.io/jobs/([^/\"'>]+)",
            r"app\.greenhouse\.io/companies/([^/\"'>]+)",
        ],
        "api_template": "https://boards-api.greenhouse.io/v1/boards/{portal_id}/jobs",
    },
    # Ashby --------------------------------------------------------------
    {
        "portal_type": "ashby",
        "patterns": [
            r"jobs\.ashbyhq\.com/([^/\"'>]+)",
            r"api\.ashbyhq\.com.+/job-board/([^/\"'>]+)",
        ],
        "api_template": "https://api.ashbyhq.com/posting-api/job-board/{portal_id}?includeCompensation=true",
    },
    # Breezy -------------------------------------------------------------
    {
        "portal_type": "breezy",
        "patterns": [
            r"breezy\.hr/([^/\"'>]+)",
            r"api\.breezy\.hr/v3/company/([^/\"'>]+)/positions",
        ],
        "api_template": "https://api.breezy.hr/v3/company/{portal_id}/positions?state=published",
    },
    # Workable -----------------------------------------------------------
    {
        "portal_type": "workable",
        "patterns": [
            r"apply\.workable\.com/([^/\"'>]+)",
            r"workable\.com/jobs/([^/\"'>]+)",
        ],
        "api_template": "https://api.workable.com/v3/accounts/{portal_id}/jobs",
    },
    # SmartRecruiters ----------------------------------------------------
    {
        "portal_type": "smartrecruiters",
        "patterns": [
            r"jobs\.smartrecruiters\.com/([^/\"'>]+)",
        ],
        "api_template": "https://api.smartrecruiters.com/v1/companies/{portal_id}/jobs",
    },
    # iCIMS -------------------------------------------------------------
    {
        "portal_type": "icims",
        "patterns": [
            r"talent\.icims\.com/([^/\"'>]+)",
            r"icims\.com/jobs/([^/\"'>]+)",
        ],
        "api_template": "https://api.icims.com/jobs/v2/company/{portal_id}",
    },
    # JazzHR -------------------------------------------------------------
    {
        "portal_type": "jazzhr",
        "patterns": [
            r"jazzhr\.com/([^/\"'>]+)",
        ],
        "api_template": "https://api.jazzhr.com/v2/jobs?company={portal_id}",
    },
    # Social‑only (left in for completeness – not a supported ATS)
    {
        "portal_type": "social_only",
        "patterns": [
            r"linkedin\.com/company/([^/\"'>]+)",
            r"linkedin\.com/jobs/view/([^/\"'>]+)",
            r"x\.com/([^/\"'>]+)",
            r"twitter\.com/([^/\"'>]+)",
        ],
        "api_template": None,
    },
    {
        "portal_type": "notion",
        "patterns": [
            r"notion\.site/([^/\"'>]+)",
        ],
        "api_template": None,
    },
]

# ----------------------------------------------------------------------
# 5️⃣ Import the DuckDuckGo search wrapper (must be in PYTHONPATH)
# ----------------------------------------------------------------------
from duckduckgo_search import duckduckgo_search

# ----------------------------------------------------------------------
# 6️⃣ Helper utilities
# ----------------------------------------------------------------------
def fetch_html(url: str) -> Optional[str]:
    """GET the URL – returns the raw HTML or None on failure."""
    try:
        resp = requests.get(
            url,
            timeout=15,
            headers={"User-Agent": "Mozilla/5.0 (compatible; ATS‑finder/1.0)"},
        )
        resp.raise_for_status()
        return resp.text
    except Exception:
        return None


def detect_ats(html: str) -> Dict[str, Optional[str]]:
    """Run all fingerprint regexes against the supplied page source."""
    for fp in ATS_FINGERPRINTS:
        for pat in fp["patterns"]:
            if re.search(pat, html, flags=re.I):
                m = re.search(pat, html, flags=re.I)
                portal_id = m.group(1).strip()
                portal_id = portal_id.split("?")[0].split("#")[0].strip("/")
                api_url = (
                    fp["api_template"].format(portal_id=portal_id)
                    if fp["api_template"]
                    else None
                )
                return {
                    "portal_type": fp["portal_type"],
                    "portal_id": portal_id,
                    "api_url": api_url,
                }
    return {"portal_type": None, "portal_id": None, "api_url": None}


def make_scan_ready(entry: dict, detection: dict) -> dict:
    """Return a brand‑new dict that follows exactly the scan‑ready schema."""
    return {
        "name": entry.get("name"),
        "category": entry.get("category"),
        "url": entry.get("url"),               # we will overwrite with the discovered career URL
        "portal_type": detection["portal_type"],
        "portal_id": detection["portal_id"],
        "api_url": detection["api_url"],
        "enabled": entry.get("enabled", True),
        "priority": entry.get("priority", "normal"),
        "notes": entry.get("notes", ""),
        "last_scanned": None,
        "last_jobs_found": None,
    }


def search_for_portal(company_name: str, portal: str) -> Optional[Tuple[str, dict]]:
    """
    1️⃣ Build a DuckDuckGo `site:` query for the portal domain.
    2️⃣ Retrieve up to SEARCH_RESULTS_PER_PORTAL candidate URLs.
    3️⃣ Download each candidate, run the fingerprint detector.
    4️⃣ If a candidate’s fingerprint reports the *same* portal we are testing,
       return that URL and the detection dict.
    5️⃣ If none match, return None.
    """
    domain = PORTAL_DOMAINS.get(portal)
    if not domain:
        return None

    # Quote the company name so that the search engine treats it as an exact phrase.
    # The surrounding double quotes force an exact‑match phrase.
    query = f'site:{domain} "{company_name}"'

    try:
        candidates = duckduckgo_search(query, count=SEARCH_RESULTS_PER_PORTAL)
    except Exception as exc:
        print(f"[⚠️] DuckDuckGo error for {company_name} ({portal}): {exc}")
        return None

    for url in candidates:
        html = fetch_html(url)
        if not html:
            continue
        detection = detect_ats(html)

        # Success if the detected portal is the one we asked for **and**
        # it is in our SUPPORTED set.
        if detection["portal_type"] == portal and portal in SUPPORTED_PORTALS:
            return url, detection

        # Occasionally the page redirects to a *different* supported portal.
        # If the fingerprint says “lever” (for example) even though we were
        # looking for “greenhouse”, we still accept it – it means we found a
        # real career board, just not the one we expected.
        if detection["portal_type"] in SUPPORTED_PORTALS:
            return url, detection

    # No viable match among the search results.
    return None


def process_entry(entry: dict) -> dict:
    """
    Try every supported portal via a DuckDuckGo search.
    Return a scan‑ready dict on first success,
    otherwise return the original entry untouched.
    """
    name = entry.get("name")
    if not name:
        return entry

    for portal in SUPPORTED_PORTALS:
        result = search_for_portal(name, portal)
        if result:
            found_url, detection = result
            # Overwrite the URL with the *real* career‑board URL we discovered.
            entry["url"] = found_url
            return make_scan_ready(entry, detection)

    # If we get here none of the portals matched → keep original.
    return entry


# ----------------------------------------------------------------------
# 7️⃣ Main driver
# ----------------------------------------------------------------------
def main():
    with INPUT_FILE.open("r", encoding="utf-8") as f:
        companies = json.load(f)

    processed = []
    for comp in tqdm(companies, desc="Discovering via DuckDuckGo"):
        processed.append(process_entry(comp))
        time.sleep(PAGE_DELAY)   # throttle the career‑site fetches

    with OUTPUT_FILE.open("w", encoding="utf-8") as out:
        json.dump(processed, out, indent=2, ensure_ascii=False)

    print(
        f"\n✅ Finished – {len(processed)} entries written to {OUTPUT_FILE}\n"
        "   * Records that matched a supported ATS are now in the scan‑ready format.\n"
        "   * All others retain their original fields (including the `issue` flag)."
    )


if __name__ == "__main__":
    main()
