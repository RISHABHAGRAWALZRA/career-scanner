# agent/agent.py
from openai import OpenAI
import json
from config import OPENROUTER_API_KEY, MODEL, YOUR_PROFILE
from tools import run_scan, get_best_matches, send_job_alert, get_stats

client = OpenAI(
    base_url="https://openrouter.ai/api/v1",
    api_key=OPENROUTER_API_KEY
)

TOOLS = [
    {
        "type": "function",
        "function": {
            "name": "run_scan",
            "description": "Run the job scanner with specific parameters. Call this multiple times with different category/company/portal_type combinations to find relevant jobs — like search dorks. Based on the user profile, decide which permutations to scan.",
            "parameters": {
                "type": "object",
                "properties": {
                    "category":    {"type": "string", "description": "Job category to scan e.g. AI, DeFi, L2, Infrastructure, Web3"},
                    "company":     {"type": "string", "description": "Specific company to scan e.g. Arbitrum, Optimism, Chainlink"},
                    "portal_type": {"type": "string", "description": "Portal type: ashby, lever, greenhouse, breezy, custom"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_best_matches",
            "description": "Score and rank all new jobs against user profile. Call this after scanning to get top matches.",
            "parameters": {
                "type": "object",
                "properties": {
                    "top_n": {"type": "integer", "description": "Number of top matches to return", "default": 15}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "send_job_alert",
            "description": "Send job matches to user via Telegram. Optionally pass specific jobs list, or it auto-fetches best matches.",
            "parameters": {
                "type": "object",
                "properties": {
                    "jobs":  {"type": "array",  "description": "List of job objects to send. Leave empty to auto-fetch best matches."},
                    "title": {"type": "string", "description": "Alert title e.g. 'Top AI Engineer Roles'"}
                }
            }
        }
    },
    {
        "type": "function",
        "function": {
            "name": "get_stats",
            "description": "Get overview stats of all tracked jobs by status and category",
            "parameters": {"type": "object", "properties": {}}
        }
    }
]

TOOL_MAP = {
    "run_scan":        run_scan,
    "get_best_matches": get_best_matches,
    "send_job_alert":  send_job_alert,
    "get_stats":       get_stats
}

SYSTEM_PROMPT = f"""You are an intelligent job search agent for an AI engineer.

User profile:
{YOUR_PROFILE}

Your job is to proactively find the best matching jobs by:
1. Analyzing the user profile to identify relevant categories, companies, and keywords
2. Running the scanner with multiple smart permutations — think like Google dorks:
   - Scan by each relevant category (AI, DeFi, L2, Infrastructure...)
   - Scan specific companies known for AI/engineering roles
   - Scan by portal type to maximize coverage
3. After scanning, score and rank results against the profile
4. Send top matches via Telegram

When user says "find me jobs" or "run a search":
- Decide 5-10 smart scan permutations based on the profile
- Run them one by one using run_scan
- Then call get_best_matches to rank results
- Then send_job_alert to notify via Telegram

Be autonomous — don't ask for permission between steps. Just execute."""


def run_agent(user_message: str, history: list) -> tuple:
    history.append({"role": "user", "content": user_message})
    messages = [{"role": "system", "content": SYSTEM_PROMPT}] + history

    while True:
        response = client.chat.completions.create(
            model=MODEL,
            tools=TOOLS,
            messages=messages
        )

        choice  = response.choices[0]
        message = choice.message

        if choice.finish_reason == "stop":
            reply = message.content or ""
            history.append({"role": "assistant", "content": reply})
            return reply, history

        if choice.finish_reason == "tool_calls":
            messages.append(message)
            history.append(message)

            for tool_call in message.tool_calls:
                tool_name  = tool_call.function.name
                tool_input = json.loads(tool_call.function.arguments)

                print(f"  → {tool_name}({tool_input})")

                fn     = TOOL_MAP[tool_name]
                result = fn(**tool_input)

                tool_result = {
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": json.dumps(result)
                }
                messages.append(tool_result)
                history.append(tool_result)