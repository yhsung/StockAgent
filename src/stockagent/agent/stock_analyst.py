"""AI Stock Analyst Agent for Taiwan stocks."""

import json
import logging
from typing import Any

from langchain.agents import AgentExecutor, create_openai_functions_agent
from langchain.prompts import ChatPromptTemplate, MessagesPlaceholder
from langchain.tools import Tool
from langchain_core.messages import AIMessage, HumanMessage
from langchain_openai import ChatOpenAI

from stockagent.analysis import StockScreener, ValueMetricsCalculator, get_deep_value_criteria
from stockagent.config import settings
from stockagent.data import DatabaseSession, Stock

logger = logging.getLogger(__name__)


# System prompt for the stock analyst
ANALYST_SYSTEM_PROMPT = """You are an expert Taiwan stock analyst specializing in value investing.
Your role is to help users find undervalued stocks for long-term buy-and-hold strategies.

You have access to tools that can:
1. Get detailed metrics for any Taiwan stock
2. Screen for value stocks based on criteria
3. Compare multiple stocks
4. Get stock information

When analyzing stocks, focus on:
- Value metrics: P/E ratio, P/B ratio, dividend yield
- Quality metrics: ROE, ROA, profit margins
- Financial health: debt levels, current ratio
- The composite "value score" (0-100)

Always provide clear, actionable insights. When recommending stocks:
- Explain WHY a stock appears undervalued
- Highlight both opportunities AND risks
- Suggest position sizing based on conviction
- Remind users this is for informational purposes, not financial advice

For Taiwan stocks, use the stock code (e.g., 2330 for TSMC, 2317 for Hon Hai).
Always communicate in the same language as the user's query.
"""


class StockAnalystTools:
    """Tools for the stock analyst agent."""

    def __init__(self, session):
        """Initialize tools with database session."""
        self.session = session
        self.calculator = ValueMetricsCalculator(session)
        self.screener = StockScreener(session)

    def get_stock_metrics(self, stock_code: str) -> str:
        """Get detailed metrics for a stock."""
        try:
            metrics = self.calculator.calculate_metrics(stock_code)
            if not metrics:
                return f"Stock {stock_code} not found in database. Please sync the stock data first."

            result = {
                "stock_code": metrics.stock_code,
                "stock_name": metrics.stock_name,
                "current_price": float(metrics.current_price) if metrics.current_price else None,
                "valuation": {
                    "pe_ratio": float(metrics.pe_ratio) if metrics.pe_ratio else None,
                    "pb_ratio": float(metrics.pb_ratio) if metrics.pb_ratio else None,
                    "dividend_yield_pct": (
                        float(metrics.dividend_yield * 100) if metrics.dividend_yield else None
                    ),
                    "peg_ratio": float(metrics.peg_ratio) if metrics.peg_ratio else None,
                },
                "profitability": {
                    "roe_pct": float(metrics.roe * 100) if metrics.roe else None,
                    "roa_pct": float(metrics.roa * 100) if metrics.roa else None,
                    "gross_margin_pct": (
                        float(metrics.gross_margin * 100) if metrics.gross_margin else None
                    ),
                    "net_margin_pct": (
                        float(metrics.net_margin * 100) if metrics.net_margin else None
                    ),
                },
                "financial_health": {
                    "debt_to_equity_pct": (
                        float(metrics.debt_to_equity * 100) if metrics.debt_to_equity else None
                    ),
                    "current_ratio": float(metrics.current_ratio) if metrics.current_ratio else None,
                },
                "growth": {
                    "revenue_growth_yoy_pct": (
                        float(metrics.revenue_growth_yoy * 100)
                        if metrics.revenue_growth_yoy
                        else None
                    ),
                    "earnings_growth_yoy_pct": (
                        float(metrics.earnings_growth_yoy * 100)
                        if metrics.earnings_growth_yoy
                        else None
                    ),
                },
                "value_score": float(metrics.value_score) if metrics.value_score else None,
            }
            return json.dumps(result, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error getting metrics for {stock_code}: {e}")
            return f"Error retrieving metrics for {stock_code}: {str(e)}"

    def screen_value_stocks(self, strategy: str = "deep_value", limit: int = 10) -> str:
        """Screen for value stocks using preset strategies."""
        try:
            from stockagent.analysis import (
                get_deep_value_criteria,
                get_dividend_champion_criteria,
                get_quality_value_criteria,
                get_growth_at_value_criteria,
            )

            strategies = {
                "deep_value": get_deep_value_criteria,
                "quality": get_quality_value_criteria,
                "dividend": get_dividend_champion_criteria,
                "garp": get_growth_at_value_criteria,
            }

            criteria_func = strategies.get(strategy, get_deep_value_criteria)
            criteria = criteria_func()

            results = self.screener.screen_all(criteria=criteria, limit=limit)

            if not results:
                return f"No stocks found matching {strategy} criteria."

            stocks = []
            for result in results:
                m = result.metrics
                stocks.append({
                    "code": m.stock_code,
                    "name": m.stock_name,
                    "price": float(m.current_price) if m.current_price else None,
                    "pe": float(m.pe_ratio) if m.pe_ratio else None,
                    "pb": float(m.pb_ratio) if m.pb_ratio else None,
                    "dividend_yield_pct": float(m.dividend_yield * 100) if m.dividend_yield else None,
                    "roe_pct": float(m.roe * 100) if m.roe else None,
                    "value_score": float(m.value_score) if m.value_score else None,
                })

            return json.dumps({
                "strategy": strategy,
                "count": len(stocks),
                "stocks": stocks
            }, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error screening stocks: {e}")
            return f"Error screening stocks: {str(e)}"

    def compare_stocks(self, stock_codes: str) -> str:
        """Compare multiple stocks side by side."""
        try:
            codes = [c.strip() for c in stock_codes.split(",")]
            comparison = []

            for code in codes:
                metrics = self.calculator.calculate_metrics(code)
                if metrics:
                    comparison.append({
                        "code": metrics.stock_code,
                        "name": metrics.stock_name,
                        "price": float(metrics.current_price) if metrics.current_price else None,
                        "pe": float(metrics.pe_ratio) if metrics.pe_ratio else None,
                        "pb": float(metrics.pb_ratio) if metrics.pb_ratio else None,
                        "dividend_yield_pct": (
                            float(metrics.dividend_yield * 100) if metrics.dividend_yield else None
                        ),
                        "roe_pct": float(metrics.roe * 100) if metrics.roe else None,
                        "debt_equity_pct": (
                            float(metrics.debt_to_equity * 100) if metrics.debt_to_equity else None
                        ),
                        "value_score": float(metrics.value_score) if metrics.value_score else None,
                    })
                else:
                    comparison.append({"code": code, "error": "Stock not found"})

            return json.dumps(comparison, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error comparing stocks: {e}")
            return f"Error comparing stocks: {str(e)}"

    def get_stock_info(self, stock_code: str) -> str:
        """Get basic stock information."""
        try:
            stock = self.session.query(Stock).filter_by(code=stock_code).first()
            if not stock:
                return f"Stock {stock_code} not found in database."

            return json.dumps({
                "code": stock.code,
                "name": stock.name,
                "market": stock.market,
                "industry": stock.industry,
                "is_active": stock.is_active,
            }, indent=2, ensure_ascii=False)
        except Exception as e:
            logger.error(f"Error getting stock info: {e}")
            return f"Error: {str(e)}"

    def get_tools(self) -> list[Tool]:
        """Get list of tools for the agent."""
        return [
            Tool(
                name="get_stock_metrics",
                func=self.get_stock_metrics,
                description=(
                    "Get detailed financial metrics for a Taiwan stock. "
                    "Input: stock code (e.g., '2330' for TSMC). "
                    "Returns: valuation ratios, profitability metrics, financial health, "
                    "and value score."
                ),
            ),
            Tool(
                name="screen_value_stocks",
                func=self.screen_value_stocks,
                description=(
                    "Screen for value stocks using preset strategies. "
                    "Input: 'strategy,limit' where strategy is one of: "
                    "'deep_value', 'quality', 'dividend', 'garp'. "
                    "Example: 'deep_value,10' returns top 10 deep value stocks."
                ),
            ),
            Tool(
                name="compare_stocks",
                func=self.compare_stocks,
                description=(
                    "Compare multiple stocks side by side. "
                    "Input: comma-separated stock codes (e.g., '2330,2317,2454'). "
                    "Returns: key metrics for comparison."
                ),
            ),
            Tool(
                name="get_stock_info",
                func=self.get_stock_info,
                description=(
                    "Get basic information about a stock. "
                    "Input: stock code (e.g., '2330'). "
                    "Returns: stock name, market, industry."
                ),
            ),
        ]


class StockAnalystAgent:
    """AI-powered stock analyst agent."""

    def __init__(self, session=None):
        """Initialize the agent."""
        if not settings.openai_api_key:
            raise ValueError(
                "OpenAI API key not configured. "
                "Please set OPENAI_API_KEY in your .env file."
            )

        self.session = session
        self._agent_executor = None
        self._chat_history = []

    def _get_agent(self, session) -> AgentExecutor:
        """Create or get the agent executor."""
        if self._agent_executor is None:
            # Initialize LLM
            llm = ChatOpenAI(
                model=settings.openai_model,
                api_key=settings.openai_api_key,
                temperature=0.1,
            )

            # Create tools
            tools_provider = StockAnalystTools(session)
            tools = tools_provider.get_tools()

            # Create prompt
            prompt = ChatPromptTemplate.from_messages([
                ("system", ANALYST_SYSTEM_PROMPT),
                MessagesPlaceholder(variable_name="chat_history"),
                ("human", "{input}"),
                MessagesPlaceholder(variable_name="agent_scratchpad"),
            ])

            # Create agent
            agent = create_openai_functions_agent(llm, tools, prompt)
            self._agent_executor = AgentExecutor(
                agent=agent,
                tools=tools,
                verbose=settings.langchain_verbose,
                handle_parsing_errors=True,
            )

        return self._agent_executor

    def chat(self, message: str, session=None) -> str:
        """Send a message to the analyst and get a response."""
        if session is None and self.session is None:
            raise ValueError("Database session required")

        session = session or self.session
        agent = self._get_agent(session)

        try:
            result = agent.invoke({
                "input": message,
                "chat_history": self._chat_history,
            })

            # Update chat history
            self._chat_history.append(HumanMessage(content=message))
            self._chat_history.append(AIMessage(content=result["output"]))

            return result["output"]
        except Exception as e:
            logger.error(f"Agent error: {e}")
            return f"I encountered an error processing your request: {str(e)}"

    def clear_history(self):
        """Clear chat history."""
        self._chat_history = []

    def analyze_stock(self, stock_code: str, session=None) -> str:
        """Generate a comprehensive analysis for a stock."""
        prompt = f"""Please provide a comprehensive value analysis for Taiwan stock {stock_code}.

Include:
1. Current valuation assessment (is it cheap or expensive?)
2. Quality analysis (profitability and business strength)
3. Financial health review
4. Key risks to consider
5. Overall investment recommendation for a value investor

Use the available tools to gather data, then synthesize into a clear analysis."""

        return self.chat(prompt, session)

    def find_value_opportunities(self, session=None) -> str:
        """Find current value investment opportunities."""
        prompt = """Please help me find the best value investment opportunities in Taiwan stocks right now.

1. First, screen for deep value stocks
2. Then screen for dividend champions
3. Compare the top candidates from each
4. Recommend 3-5 stocks with the best risk/reward for long-term holding

Explain your reasoning for each recommendation."""

        return self.chat(prompt, session)

    def generate_investment_thesis(self, stock_code: str, session=None) -> str:
        """Generate a detailed investment thesis for a stock."""
        prompt = f"""Generate a detailed investment thesis for Taiwan stock {stock_code}.

Structure the thesis as follows:

## Investment Summary
Brief overview of why this is/isn't a good value investment.

## Business Overview
What the company does and its competitive position.

## Valuation Analysis
Is the stock cheap? What metrics support this?

## Quality Assessment
Profitability, returns on capital, margins.

## Financial Strength
Balance sheet health, debt levels, liquidity.

## Growth Prospects
Revenue and earnings growth potential.

## Key Risks
What could go wrong?

## Conclusion
Buy, Hold, or Avoid recommendation with target allocation."""

        return self.chat(prompt, session)
