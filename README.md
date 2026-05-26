# Career Scanner

An agentic job scanning system that autonomously monitors openings across a curated list of target companies — matching them to your profile and delivering rated results directly to your Telegram.

Built to solve a real problem: manually tracking job boards across a growing company list doesn't scale.

## Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                        CONFIGURATION                         │
│        Company List │ Candidate Profile │ Rating Weights     │
│          (skills, location, sector, experience, etc.)        │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     AGENT ORCHESTRATOR                       │
│                         (Python)                             │
│                                                              │
│   For each company:                                          │
│   1. Discover job portal                                     │
│   2. Scrape listings                                         │
│   3. Match & rate against profile                            │
│   4. Update state                                            │
└───────┬─────────────────────┬──────────────────┬────────────┘
        │                     │                  │
        ▼                     ▼                  ▼
┌───────────────┐   ┌─────────────────┐   ┌─────────────────┐
│  SEARCH TOOL  │   │  SCRAPING TOOL  │   │   LOCAL LLM     │
│               │   │                 │   │                 │
│  DuckDuckGo   │   │  TypeScript +   │   │  Ollama         │
│  Search API   │   │  Cheerio        │   │  (local inference│
│               │   │  (custom JS     │   │   profile match  │
│  Portal URL   │   │   scraping      │   │   + rating)     │
│  discovery    │   │   logic)        │   │                 │
└───────┬───────┘   └────────┬────────┘   └────────┬────────┘
        │                    │                      │
        └────────────────────┴──────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                      STATE MANAGER                           │
│                          (JSON)                              │
│                                                              │
│   • new_jobs       — jobs not seen in previous scans         │
│   • scan_logs      — timestamp, company, results per run     │
│   • failed_companies — portals that couldn't be resolved     │
└─────────────────────────────┬───────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────────┐
│                     TELEGRAM NOTIFIER                        │
│                                                              │
│   Sends:  ✅ New rated job matches                           │
│           ⚠️  Failed companies (manual review needed)        │
└─────────────────────────────────────────────────────────────┘
```

## How It Works

### 1. Configuration

Before the scan runs, you define:

- A list of target companies to monitor (`data/companies.json`)
- Your candidate profile (skills, experience, preferred location, sector)
- Rating weights per factor — you control how much each dimension matters

### 2. Portal Discovery

For each company, the agent uses DuckDuckGo search to find the correct job portal URL. No hardcoded links — works even as companies update their career pages.

The discovery script (`agent/scripts/company_ats_discover/discovery_ats.py`) automatically:

- Searches for company career pages across multiple job platforms (Lever, Greenhouse, Ashby, etc.)
- Validates pages with ATS fingerprints to ensure they're legitimate job boards
- Updates company records with proper API endpoints for scanning

### 3. Scraping

A custom TypeScript + Cheerio scraping layer (`src/portals.mjs`) fetches live job listings from the discovered portal. Handles varied page structures across different company career sites.

### 4. Profile Matching & Rating

The local LLM (via Ollama) evaluates each job against your profile using the weights you've defined. Returns a relevance score — not a binary yes/no, so borderline matches surface with context for your own judgment.

### 5. State Tracking

JSON-based state ensures:

- Only **new** jobs are surfaced each run (no duplicate noise)
- Every scan is logged with timestamp and results (`data/scan-log.json`)
- Failed companies (unresolvable portals) are tracked separately for manual follow-up (`data/unscannable-companies.json`)

### 6. Telegram Delivery

Results are pushed directly to Telegram — rated matches and a separate list of companies that need manual attention.

## Human-in-the-Loop Design

| Situation | System Behaviour |
|---|---|
| High-confidence match found | Autonomously rated and delivered |
| Job is a borderline match | Surfaced with score — human decides |
| Portal can't be resolved | Flagged as failed, escalated for manual check |
| Profile or weights need updating | Full human control via config |

## Agent Components

The agent system consists of several key components:

### Core Agent (`agent/agent.py`)

The main orchestration layer that uses OpenRouter to make decisions and coordinate scanning:

- Intelligent job search agent for an AI engineer
- Autonomous decision making based on user profile
- Tool orchestration for scanning, matching, and alerting

### Configuration (`agent/config.py`)

- OpenRouter API key configuration
- Telegram bot token and chat ID setup
- User profile definition for job matching
- File paths and model configuration

### Tools (`agent/tools.py`)

The functional tools available to the agent:

- `run_scan`: Execute job scanning with parameters (category, company, portal type)
- `get_best_matches`: Score and rank new jobs against user profile
- `send_job_alert`: Send job matches to Telegram
- `get_stats`: Get overview statistics of tracked jobs

### Telegram Alert System (`agent/telegram_alert.py`)

- Telegram bot integration for job notifications
- Message formatting for job listings
- Chunked message delivery for long job lists

### Portal Discovery Scripts (`agent/scripts/company_ats_discover/`)

Automated discovery of job portals:

- DuckDuckGo search integration for finding career pages
- ATS fingerprint detection for various job platforms
- Automated updating of company records with proper endpoints

## Stack

| Layer | Technology |
|---|---|
| Orchestration | Python |
| Scraping | TypeScript, Cheerio |
| Portal Discovery | DuckDuckGo Search API |
| LLM Inference | OpenRouter (cloud) / Ollama (local) |
| Notifications | Telegram Bot API |
| State Persistence | JSON |

## Usage

### Basic Commands

Run the agent interactively:

```bash
python agent/main.py
```

Available commands in the agent interface:

- "find me jobs" - Automatically scan relevant categories and companies
- "scan AI and DeFi categories" - Scan specific job categories
- "show my best matches" - Display top job matches based on profile
- "send alert to telegram" - Send job alerts via Telegram
- "stats" - Show job tracking statistics

### Direct Scanning

Run the scanner directly with various options:

```bash
# Scan all enabled companies
node cmd/scan.mjs

# Scan specific category
node cmd/scan.mjs --category "L2"

# Scan specific company
node cmd/scan.mjs --company "Arbitrum"

# Scan by portal type
node cmd/scan.mjs --type ashby

# Preview only (dry run)
node cmd/scan.mjs --dry-run

# Filter companies without scanning
node cmd/scan.mjs --filter-companies
```

### Portal Discovery

Automatically discover and update company job portals:

```bash
python agent/scripts/company_ats_discover/discovery_ats.py
```

## Profile Configuration

Customize your job preferences in `agent/config.py`:

```python
YOUR_PROFILE = """
Name: Your Name
Role target: AI Automation Engineer / AI Agent Engineer

Technical skills:
- Python, REST APIs, error handling, production systems
- LangGraph, CrewAI, tool calling, RAG pipelines
- Ollama, Anthropic API, OpenAI API, Groq
- LangSmith (observability)

Interests:
- AI agents, LLM orchestration, automation pipelines
- Backend engineering, platform/infrastructure
- Web3 / crypto companies (open to)
- Developer tooling, developer experience

Not interested in:
- Frontend, mobile, iOS, Android
- Design, UX, UI
- Marketing, sales, BD, legal, HR
- Data analyst, data scientist (pure)

Preferences:
- Remote or India-based
- Full-time or contract/freelance
- Companies actively building with AI or in Web3/crypto space
"""
```

## Project Status

Actively in use for personal job search. Features:

- Monitors 600+ Web3 and AI companies
- Multi-platform support (Ashby, Lever, Greenhouse, Breezy, custom HTML)
- Smart filtering based on candidate profile
- Duplicate detection to show only new jobs
- Parallel processing for fast scanning
- Detailed logging and error reporting
- Telegram notifications for job matches

## Data Structure

The scanner maintains several JSON files:

### Companies Data (`data/companies.json`)

```json
{
  "name": "Company Name",
  "category": "L2",
  "url": "https://company.careers",
  "portal_type": "ashby",
  "portal_id": "company-id",
  "api_url": "https://api.ashbyhq.com/posting-api/job-board/company-id"
}
```

### Jobs Data (`data/jobs.json`)

```json
{
  "title": "Senior Blockchain Engineer",
  "company": "Example Corp",
  "category": "L2",
  "url": "https://jobs.lever.co/company/12345",
  "location": "Remote",
  "team": "Engineering",
  "portal_type": "lever",
  "found_at": "2026-05-26",
  "status": "new"
}
```

## Adding New Companies

To add a new company to the scanner:

1. Edit `data/companies.json`
2. Add a new entry with:
   - Company name
   - Category (L1, L2, Infra, etc.)
   - Job portal URL
   - Portal type (ashby, lever, greenhouse, breezy, custom, notion, no_url, social_only)
   - API URL (for supported portals)
   - Enabled status

Example:

```json
{
  "name": "New Blockchain Company",
  "category": "L2",
  "url": "https://jobs.lever.co/company",
  "portal_type": "lever",
  "portal_id": "company",
  "api_url": "https://api.lever.co/v0/postings/company",
  "enabled": true
}
```

Then run the portal discovery script to automatically update the record with proper endpoints.

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- Thanks to all the Web3 companies that maintain public job boards
- Inspired by the need for better job discovery tools in the blockchain and AI spaces
- Built with modern tooling: Python, TypeScript, Node.js, and LLMs
