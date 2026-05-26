# agent/config.py
import os

OPENROUTER_API_KEY = os.getenv("OPENROUTER_API_KEY")
MODEL = "nvidia/nemotron-3-super-120b-a12b:free"

TELEGRAM_BOT_TOKEN = os.getenv("TELEGRAM_BOT_TOKEN")  # from BotFather
TELEGRAM_CHAT_ID   = "2102801392"

JOBS_PATH    = "../data/jobs.json"
SCANNER_PATH = "../scan.mjs"

# ── Your profile — LLM uses this to decide what to scan ──
YOUR_PROFILE = """
Name: Rishabh Agrawal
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