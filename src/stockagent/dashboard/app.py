"""Dash dashboard application for Taiwan Stock Analysis."""

import dash
from dash import dcc, html, dash_table, callback, Input, Output, State
import plotly.express as px
import plotly.graph_objects as go
import pandas as pd
from decimal import Decimal

from stockagent.data import DatabaseSession, init_database, Stock, PriceHistory
from stockagent.analysis import (
    StockScreener,
    ValueMetricsCalculator,
    get_deep_value_criteria,
    get_quality_value_criteria,
    get_dividend_champion_criteria,
    get_growth_at_value_criteria,
)


# Initialize database
init_database()

# Create Dash app
app = dash.Dash(
    __name__,
    title="StockAgent - Taiwan Value Stocks",
    suppress_callback_exceptions=True,
)

# Color scheme
COLORS = {
    "background": "#0f0f23",
    "surface": "#1a1a2e",
    "primary": "#00d4aa",
    "secondary": "#7c3aed",
    "text": "#e2e8f0",
    "text_muted": "#94a3b8",
    "success": "#10b981",
    "warning": "#f59e0b",
    "danger": "#ef4444",
}

# CSS styles
CARD_STYLE = {
    "backgroundColor": COLORS["surface"],
    "borderRadius": "12px",
    "padding": "24px",
    "marginBottom": "20px",
    "boxShadow": "0 4px 6px rgba(0, 0, 0, 0.3)",
}

HEADER_STYLE = {
    "color": COLORS["primary"],
    "marginBottom": "16px",
    "fontWeight": "600",
}


def get_screening_results(strategy: str, limit: int = 20):
    """Get screening results from database."""
    strategies = {
        "deep_value": get_deep_value_criteria,
        "quality": get_quality_value_criteria,
        "dividend": get_dividend_champion_criteria,
        "garp": get_growth_at_value_criteria,
    }

    with DatabaseSession() as session:
        screener = StockScreener(session)
        criteria = strategies.get(strategy, get_deep_value_criteria)()
        results = screener.screen_all(criteria=criteria, limit=limit)

        data = []
        for result in results:
            m = result.metrics
            data.append({
                "代碼": m.stock_code,
                "名稱": m.stock_name,
                "股價": float(m.current_price) if m.current_price else None,
                "本益比": round(float(m.pe_ratio), 1) if m.pe_ratio else None,
                "股價淨值比": round(float(m.pb_ratio), 2) if m.pb_ratio else None,
                "殖利率%": round(float(m.dividend_yield * 100), 1) if m.dividend_yield else None,
                "ROE%": round(float(m.roe * 100), 1) if m.roe else None,
                "負債比%": (
                    round(float(m.debt_to_equity * 100), 0) if m.debt_to_equity else None
                ),
                "價值分數": round(float(m.value_score), 0) if m.value_score else None,
            })
        return data


def get_stock_detail(code: str):
    """Get detailed stock information."""
    with DatabaseSession() as session:
        calculator = ValueMetricsCalculator(session)
        return calculator.calculate_metrics(code)


def get_price_history(code: str, days: int = 180):
    """Get price history for charting."""
    with DatabaseSession() as session:
        stock = session.query(Stock).filter_by(code=code).first()
        if not stock:
            return pd.DataFrame()

        prices = (
            session.query(PriceHistory)
            .filter_by(stock_id=stock.id)
            .order_by(PriceHistory.date.desc())
            .limit(days)
            .all()
        )

        if not prices:
            return pd.DataFrame()

        data = [{
            "date": p.date,
            "open": float(p.open),
            "high": float(p.high),
            "low": float(p.low),
            "close": float(p.close),
            "volume": p.volume,
        } for p in reversed(prices)]

        return pd.DataFrame(data)


# Layout
app.layout = html.Div(
    style={"backgroundColor": COLORS["background"], "minHeight": "100vh", "padding": "20px"},
    children=[
        # Header
        html.Div(
            style={"textAlign": "center", "marginBottom": "40px"},
            children=[
                html.H1(
                    "🇹🇼 StockAgent",
                    style={
                        "color": COLORS["primary"],
                        "fontSize": "3rem",
                        "fontWeight": "700",
                        "marginBottom": "8px",
                    },
                ),
                html.P(
                    "Taiwan Value Stock Analysis Dashboard",
                    style={"color": COLORS["text_muted"], "fontSize": "1.2rem"},
                ),
            ],
        ),
        # Main content
        html.Div(
            style={"maxWidth": "1400px", "margin": "0 auto"},
            children=[
                # Screening section
                html.Div(
                    style=CARD_STYLE,
                    children=[
                        html.H2("📊 Stock Screener", style=HEADER_STYLE),
                        html.Div(
                            style={"display": "flex", "gap": "16px", "marginBottom": "20px"},
                            children=[
                                html.Div(
                                    style={"flex": "1"},
                                    children=[
                                        html.Label(
                                            "Strategy",
                                            style={"color": COLORS["text"], "marginBottom": "8px"},
                                        ),
                                        dcc.Dropdown(
                                            id="strategy-dropdown",
                                            options=[
                                                {"label": "🔥 Deep Value", "value": "deep_value"},
                                                {"label": "⭐ Quality Value", "value": "quality"},
                                                {"label": "💰 Dividend Champions", "value": "dividend"},
                                                {"label": "📈 Growth at Value (GARP)", "value": "garp"},
                                            ],
                                            value="deep_value",
                                            style={"backgroundColor": COLORS["background"]},
                                        ),
                                    ],
                                ),
                                html.Div(
                                    style={"flex": "1"},
                                    children=[
                                        html.Label(
                                            "Max Results",
                                            style={"color": COLORS["text"], "marginBottom": "8px"},
                                        ),
                                        dcc.Dropdown(
                                            id="limit-dropdown",
                                            options=[
                                                {"label": "10", "value": 10},
                                                {"label": "20", "value": 20},
                                                {"label": "50", "value": 50},
                                            ],
                                            value=20,
                                            style={"backgroundColor": COLORS["background"]},
                                        ),
                                    ],
                                ),
                                html.Div(
                                    style={"display": "flex", "alignItems": "flex-end"},
                                    children=[
                                        html.Button(
                                            "🔍 Screen",
                                            id="screen-button",
                                            style={
                                                "backgroundColor": COLORS["primary"],
                                                "color": COLORS["background"],
                                                "border": "none",
                                                "padding": "12px 24px",
                                                "borderRadius": "8px",
                                                "cursor": "pointer",
                                                "fontWeight": "600",
                                            },
                                        ),
                                    ],
                                ),
                            ],
                        ),
                        # Results table
                        html.Div(id="screening-results"),
                    ],
                ),
                # Stock detail section
                html.Div(
                    style=CARD_STYLE,
                    children=[
                        html.H2("🔎 Stock Analysis", style=HEADER_STYLE),
                        html.Div(
                            style={"display": "flex", "gap": "16px", "marginBottom": "20px"},
                            children=[
                                dcc.Input(
                                    id="stock-code-input",
                                    type="text",
                                    placeholder="Enter stock code (e.g., 2330)",
                                    style={
                                        "backgroundColor": COLORS["background"],
                                        "color": COLORS["text"],
                                        "border": f"1px solid {COLORS['text_muted']}",
                                        "padding": "12px",
                                        "borderRadius": "8px",
                                        "flex": "1",
                                    },
                                ),
                                html.Button(
                                    "📈 Analyze",
                                    id="analyze-button",
                                    style={
                                        "backgroundColor": COLORS["secondary"],
                                        "color": "white",
                                        "border": "none",
                                        "padding": "12px 24px",
                                        "borderRadius": "8px",
                                        "cursor": "pointer",
                                        "fontWeight": "600",
                                    },
                                ),
                            ],
                        ),
                        html.Div(id="stock-detail"),
                    ],
                ),
                # Price chart section
                html.Div(
                    style=CARD_STYLE,
                    id="price-chart-container",
                    children=[
                        html.H2("📉 Price History", style=HEADER_STYLE),
                        dcc.Graph(id="price-chart"),
                    ],
                ),
            ],
        ),
        # Footer
        html.Div(
            style={"textAlign": "center", "marginTop": "40px", "paddingBottom": "20px"},
            children=[
                html.P(
                    "⚠️ For informational purposes only. Not financial advice.",
                    style={"color": COLORS["text_muted"], "fontSize": "0.9rem"},
                ),
            ],
        ),
    ],
)


@callback(
    Output("screening-results", "children"),
    Input("screen-button", "n_clicks"),
    State("strategy-dropdown", "value"),
    State("limit-dropdown", "value"),
    prevent_initial_call=False,
)
def update_screening_results(n_clicks, strategy, limit):
    """Update screening results table."""
    try:
        data = get_screening_results(strategy, limit)

        if not data:
            return html.P(
                "No stocks found matching criteria. Please sync stock data first.",
                style={"color": COLORS["text_muted"], "textAlign": "center", "padding": "40px"},
            )

        df = pd.DataFrame(data)

        return dash_table.DataTable(
            data=df.to_dict("records"),
            columns=[{"name": col, "id": col} for col in df.columns],
            style_header={
                "backgroundColor": COLORS["background"],
                "color": COLORS["primary"],
                "fontWeight": "bold",
                "border": "none",
            },
            style_cell={
                "backgroundColor": COLORS["surface"],
                "color": COLORS["text"],
                "border": "none",
                "padding": "12px",
                "textAlign": "center",
            },
            style_data_conditional=[
                {
                    "if": {"row_index": "odd"},
                    "backgroundColor": COLORS["background"],
                },
                {
                    "if": {"column_id": "價值分數", "filter_query": "{價值分數} >= 60"},
                    "color": COLORS["success"],
                    "fontWeight": "bold",
                },
                {
                    "if": {"column_id": "殖利率%", "filter_query": "{殖利率%} >= 5"},
                    "color": COLORS["success"],
                },
            ],
            page_size=15,
            sort_action="native",
            filter_action="native",
        )
    except Exception as e:
        return html.P(
            f"Error loading data: {str(e)}",
            style={"color": COLORS["danger"], "textAlign": "center", "padding": "40px"},
        )


@callback(
    [Output("stock-detail", "children"), Output("price-chart", "figure")],
    Input("analyze-button", "n_clicks"),
    State("stock-code-input", "value"),
    prevent_initial_call=True,
)
def update_stock_detail(n_clicks, code):
    """Update stock detail view."""
    if not code:
        return (
            html.P("Please enter a stock code.", style={"color": COLORS["text_muted"]}),
            go.Figure(),
        )

    try:
        metrics = get_stock_detail(code.strip())

        if not metrics:
            return (
                html.P(
                    f"Stock {code} not found. Please sync the data first.",
                    style={"color": COLORS["warning"]},
                ),
                go.Figure(),
            )

        # Create metrics cards
        detail_cards = html.Div(
            style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "16px"},
            children=[
                _metric_card("股價", f"${metrics.current_price}" if metrics.current_price else "N/A"),
                _metric_card("本益比", f"{metrics.pe_ratio:.1f}" if metrics.pe_ratio else "N/A"),
                _metric_card("股價淨值比", f"{metrics.pb_ratio:.2f}" if metrics.pb_ratio else "N/A"),
                _metric_card(
                    "殖利率",
                    f"{metrics.dividend_yield*100:.1f}%" if metrics.dividend_yield else "N/A",
                    is_good=metrics.dividend_yield and metrics.dividend_yield > Decimal("0.04"),
                ),
                _metric_card(
                    "ROE",
                    f"{metrics.roe*100:.1f}%" if metrics.roe else "N/A",
                    is_good=metrics.roe and metrics.roe > Decimal("0.15"),
                ),
                _metric_card(
                    "負債比",
                    f"{metrics.debt_to_equity*100:.0f}%" if metrics.debt_to_equity else "N/A",
                    is_good=metrics.debt_to_equity and metrics.debt_to_equity < Decimal("0.5"),
                ),
                _metric_card("流動比率", f"{metrics.current_ratio:.2f}" if metrics.current_ratio else "N/A"),
                _metric_card(
                    "價值分數",
                    f"{metrics.value_score:.0f}/100" if metrics.value_score else "N/A",
                    is_good=metrics.value_score and metrics.value_score > Decimal("50"),
                ),
            ],
        )

        # Create price chart
        df = get_price_history(code.strip())
        if not df.empty:
            fig = go.Figure(
                data=[
                    go.Candlestick(
                        x=df["date"],
                        open=df["open"],
                        high=df["high"],
                        low=df["low"],
                        close=df["close"],
                        name="Price",
                    )
                ]
            )
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor=COLORS["surface"],
                plot_bgcolor=COLORS["surface"],
                title=f"{code} - {metrics.stock_name}",
                xaxis_title="Date",
                yaxis_title="Price (TWD)",
                xaxis_rangeslider_visible=False,
            )
        else:
            fig = go.Figure()
            fig.update_layout(
                template="plotly_dark",
                paper_bgcolor=COLORS["surface"],
                annotations=[{
                    "text": "No price data available",
                    "xref": "paper",
                    "yref": "paper",
                    "x": 0.5,
                    "y": 0.5,
                    "showarrow": False,
                }],
            )

        return detail_cards, fig

    except Exception as e:
        return (
            html.P(f"Error: {str(e)}", style={"color": COLORS["danger"]}),
            go.Figure(),
        )


def _metric_card(title: str, value: str, is_good: bool = None):
    """Create a metric card component."""
    value_color = COLORS["text"]
    if is_good is True:
        value_color = COLORS["success"]
    elif is_good is False:
        value_color = COLORS["danger"]

    return html.Div(
        style={
            "backgroundColor": COLORS["background"],
            "padding": "16px",
            "borderRadius": "8px",
            "textAlign": "center",
        },
        children=[
            html.P(title, style={"color": COLORS["text_muted"], "fontSize": "0.9rem", "margin": "0"}),
            html.P(
                value,
                style={"color": value_color, "fontSize": "1.5rem", "fontWeight": "bold", "margin": "8px 0 0 0"},
            ),
        ],
    )


def run_dashboard(debug: bool = False, port: int = 8050):
    """Run the dashboard server."""
    print(f"\n🚀 Starting StockAgent Dashboard at http://localhost:{port}")
    print("Press Ctrl+C to stop\n")
    app.run(debug=debug, port=port)


if __name__ == "__main__":
    run_dashboard(debug=True)
