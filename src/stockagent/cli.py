"""Command-line interface for StockAgent."""

import argparse
import logging
from datetime import date, timedelta

from stockagent.data import init_database, sync_stock_data, DatabaseSession
from stockagent.data.models import Stock
from stockagent.analysis import (
    StockScreener,
    get_deep_value_criteria,
    get_dividend_champion_criteria,
    get_quality_value_criteria,
)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def cmd_init(args):
    """Initialize database."""
    logger.info("Initializing database...")
    init_database()
    logger.info("Database initialized successfully!")


def cmd_sync(args):
    """Sync stock data."""
    logger.info("Starting data sync...")
    
    codes = args.codes.split(",") if args.codes else None
    end_date = date.today()
    start_date = end_date - timedelta(days=args.days)
    
    result = sync_stock_data(codes=codes, start_date=start_date, end_date=end_date)
    logger.info(f"Sync complete: {result}")


def cmd_screen(args):
    """Screen stocks based on criteria."""
    init_database()
    
    # Select screening strategy
    strategies = {
        "deep_value": get_deep_value_criteria,
        "quality": get_quality_value_criteria,
        "dividend": get_dividend_champion_criteria,
    }
    
    criteria_func = strategies.get(args.strategy, get_deep_value_criteria)
    criteria = criteria_func()
    
    with DatabaseSession() as session:
        screener = StockScreener(session)
        results = screener.screen_all(criteria=criteria, limit=args.limit)
        
        if not results:
            print("\nNo stocks found matching criteria.")
            return
        
        print(f"\n{'='*80}")
        print(f"TOP {len(results)} VALUE STOCKS - Strategy: {args.strategy.upper()}")
        print(f"{'='*80}\n")
        
        for i, result in enumerate(results, 1):
            m = result.metrics
            print(f"{i:2}. {m.stock_code} - {m.stock_name}")
            print(f"    Price: ${m.current_price or 'N/A'}")
            
            pe_str = f"{float(m.pe_ratio):.1f}" if m.pe_ratio else "N/A"
            pb_str = f"{float(m.pb_ratio):.2f}" if m.pb_ratio else "N/A"
            yield_str = f"{float(m.dividend_yield)*100:.1f}%" if m.dividend_yield else "N/A"
            print(f"    PE: {pe_str} | PB: {pb_str} | Yield: {yield_str}")
            
            roe_str = f"{float(m.roe)*100:.1f}%" if m.roe else "N/A"
            de_str = f"{float(m.debt_to_equity)*100:.0f}%" if m.debt_to_equity else "N/A"
            print(f"    ROE: {roe_str} | D/E: {de_str}")
            
            score_str = f"{float(m.value_score):.0f}/100" if m.value_score else "N/A"
            print(f"    Value Score: {score_str}")
            print()


def cmd_info(args):
    """Show stock information."""
    init_database()
    
    with DatabaseSession() as session:
        stock = session.query(Stock).filter_by(code=args.code).first()
        if not stock:
            print(f"Stock {args.code} not found.")
            return
        
        from stockagent.analysis import ValueMetricsCalculator
        calculator = ValueMetricsCalculator(session)
        metrics = calculator.calculate_metrics(args.code)
        
        print(f"\n{'='*60}")
        print(f"STOCK INFO: {stock.code} - {stock.name}")
        print(f"{'='*60}")
        print(f"Market: {stock.market}")
        print(f"Industry: {stock.industry or 'N/A'}")
        print(f"Active: {'Yes' if stock.is_active else 'No'}")
        
        if metrics:
            print(f"\n--- Valuation ---")
            print(f"Price: ${metrics.current_price}")
            print(f"P/E Ratio: {metrics.pe_ratio:.2f}" if metrics.pe_ratio else "P/E: N/A")
            print(f"P/B Ratio: {metrics.pb_ratio:.2f}" if metrics.pb_ratio else "P/B: N/A")
            print(f"Dividend Yield: {metrics.dividend_yield*100:.2f}%" 
                  if metrics.dividend_yield else "Yield: N/A")
            
            print(f"\n--- Profitability ---")
            print(f"ROE: {metrics.roe*100:.1f}%" if metrics.roe else "ROE: N/A")
            print(f"ROA: {metrics.roa*100:.1f}%" if metrics.roa else "ROA: N/A")
            print(f"Net Margin: {metrics.net_margin*100:.1f}%" 
                  if metrics.net_margin else "Net Margin: N/A")
            
            print(f"\n--- Financial Health ---")
            print(f"Debt/Equity: {metrics.debt_to_equity*100:.0f}%" 
                  if metrics.debt_to_equity else "D/E: N/A")
            print(f"Current Ratio: {metrics.current_ratio:.2f}" 
                  if metrics.current_ratio else "Current Ratio: N/A")
            
            print(f"\n--- Value Score ---")
            print(f"Score: {metrics.value_score:.0f}/100" if metrics.value_score else "N/A")
        print()


def cmd_chat(args):
    """Start interactive AI chat."""
    from stockagent.agent.chat import run_chat
    run_chat()


def cmd_dashboard(args):
    """Start web dashboard."""
    from stockagent.dashboard import run_dashboard
    run_dashboard(debug=args.debug, port=args.port)


def main():
    """Main entry point."""
    parser = argparse.ArgumentParser(
        prog="stockagent",
        description="Taiwan Stock Value Analysis Agent",
    )
    subparsers = parser.add_subparsers(dest="command", help="Available commands")

    # Init command
    init_parser = subparsers.add_parser("init", help="Initialize database")
    init_parser.set_defaults(func=cmd_init)

    # Sync command
    sync_parser = subparsers.add_parser("sync", help="Sync stock data")
    sync_parser.add_argument(
        "--codes",
        type=str,
        help="Comma-separated stock codes to sync (e.g., 2330,2317,2454)",
    )
    sync_parser.add_argument(
        "--days",
        type=int,
        default=365,
        help="Number of days of history to fetch (default: 365)",
    )
    sync_parser.set_defaults(func=cmd_sync)

    # Screen command
    screen_parser = subparsers.add_parser("screen", help="Screen stocks")
    screen_parser.add_argument(
        "--strategy",
        type=str,
        choices=["deep_value", "quality", "dividend"],
        default="deep_value",
        help="Screening strategy to use",
    )
    screen_parser.add_argument(
        "--limit",
        type=int,
        default=20,
        help="Maximum number of results",
    )
    screen_parser.set_defaults(func=cmd_screen)

    # Info command
    info_parser = subparsers.add_parser("info", help="Show stock info")
    info_parser.add_argument("code", type=str, help="Stock code")
    info_parser.set_defaults(func=cmd_info)

    # Chat command
    chat_parser = subparsers.add_parser("chat", help="Start AI chat assistant")
    chat_parser.set_defaults(func=cmd_chat)

    # Dashboard command
    dashboard_parser = subparsers.add_parser("dashboard", help="Start web dashboard")
    dashboard_parser.add_argument(
        "--port",
        type=int,
        default=8050,
        help="Port to run dashboard on (default: 8050)",
    )
    dashboard_parser.add_argument(
        "--debug",
        action="store_true",
        help="Run in debug mode",
    )
    dashboard_parser.set_defaults(func=cmd_dashboard)

    args = parser.parse_args()
    
    if args.command is None:
        parser.print_help()
        return
    
    args.func(args)


if __name__ == "__main__":
    main()
