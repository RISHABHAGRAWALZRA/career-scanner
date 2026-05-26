# agent/main.py
from agent import run_agent

def main():
    print("=== Job Search Agent ===")
    print("Commands:")
    print("  → find me jobs")
    print("  → scan AI and DeFi categories")
    print("  → show my best matches")
    print("  → send alert to telegram")
    print("  → stats\n")

    history = []

    while True:
        user_input = input("You: ").strip()
        if not user_input:
            continue
        if user_input.lower() == "quit":
            break

        response, history = run_agent(user_input, history)
        if response:
            print(f"\nAgent: {response}\n")

if __name__ == "__main__":
    main()