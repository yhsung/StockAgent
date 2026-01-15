# StockAgent 🇹🇼📈

Taiwan Stock Value Analysis Agent - An intelligent system for finding undervalued stocks using fundamental analysis, designed for long-term buy-and-hold strategies.

## 🎯 Project Goal

Build an AI-powered agent that helps identify undervalued Taiwan stocks for long-term investment by analyzing:
- Financial fundamentals (P/E, P/B, ROE, dividend yield, etc.)
- Historical performance and trends
- Industry comparisons
- Cash flow and debt metrics
- Growth potential

## 🚀 Quick Start

### Using Dev Container (Recommended)

1. Open this folder in VS Code
2. Install the "Dev Containers" extension
3. Press `Cmd+Shift+P` → "Dev Containers: Reopen in Container"
4. Wait for the container to build

### Manual Setup

```bash
# Create virtual environment
python -m venv .venv
source .venv/bin/activate

# Install dependencies
pip install -e .[dev]
```

## 📊 Features (Planned)

- [ ] Data acquisition from Taiwan Stock Exchange
- [ ] Fundamental analysis calculations
- [ ] Stock screening with customizable criteria
- [ ] AI-powered stock evaluation
- [ ] Interactive dashboard for analysis
- [ ] Automated alerts for value opportunities

## 📁 Project Structure

```
stockagent/
├── src/
│   └── stockagent/
│       ├── __init__.py
│       ├── data/           # Data acquisition & storage
│       ├── analysis/       # Financial analysis modules
│       ├── agent/          # AI agent logic
│       └── dashboard/      # Visualization & UI
├── tests/
├── data/
├── notebooks/              # Jupyter notebooks for exploration
└── .devcontainer/          # Dev container configuration
```

## 📝 License

MIT
