"""Interactive chat CLI for the Stock Analyst Agent."""

import sys

from stockagent.agent import StockAnalystAgent
from stockagent.data import DatabaseSession, init_database


def run_chat():
    """Run interactive chat with the stock analyst."""
    print("\n" + "=" * 60)
    print("🤖 Taiwan Stock Analyst Agent")
    print("=" * 60)
    print("\nI'm your AI-powered stock analyst specializing in Taiwan value stocks.")
    print("Ask me about stocks, request analysis, or find value opportunities.")
    print("\nCommands:")
    print("  /analyze <code>  - Get detailed analysis (e.g., /analyze 2330)")
    print("  /thesis <code>   - Generate investment thesis")
    print("  /find            - Find value opportunities")
    print("  /clear           - Clear chat history")
    print("  /quit            - Exit")
    print("-" * 60 + "\n")

    # Initialize
    init_database()

    try:
        with DatabaseSession() as session:
            agent = StockAnalystAgent(session=session)

            while True:
                try:
                    user_input = input("You: ").strip()

                    if not user_input:
                        continue

                    # Handle commands
                    if user_input.lower() == "/quit":
                        print("\nGoodbye! Happy investing! 📈")
                        break

                    if user_input.lower() == "/clear":
                        agent.clear_history()
                        print("\n[Chat history cleared]\n")
                        continue

                    if user_input.lower().startswith("/analyze "):
                        code = user_input[9:].strip()
                        print(f"\n[Analyzing {code}...]\n")
                        response = agent.analyze_stock(code, session)
                    elif user_input.lower().startswith("/thesis "):
                        code = user_input[8:].strip()
                        print(f"\n[Generating investment thesis for {code}...]\n")
                        response = agent.generate_investment_thesis(code, session)
                    elif user_input.lower() == "/find":
                        print("\n[Finding value opportunities...]\n")
                        response = agent.find_value_opportunities(session)
                    else:
                        response = agent.chat(user_input, session)

                    print(f"\nAnalyst: {response}\n")

                except KeyboardInterrupt:
                    print("\n\nGoodbye! Happy investing! 📈")
                    break

    except ValueError as e:
        print(f"\n❌ Error: {e}")
        print("\nPlease set your OpenAI API key in the .env file:")
        print("  OPENAI_API_KEY=your_key_here")
        sys.exit(1)


if __name__ == "__main__":
    run_chat()
