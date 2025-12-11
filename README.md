# 📈 Derivative Pricing Platform

A comprehensive, production-grade **Derivative Pricing Application** built with **Streamlit** that dynamically prices all major derivative products: **Forwards/Futures**, **Swaps**, and **Options**.

![Python](https://img.shields.io/badge/Python-3.10+-blue.svg)
![Streamlit](https://img.shields.io/badge/Streamlit-1.28+-red.svg)
![License](https://img.shields.io/badge/License-MIT-green.svg)

## 🚀 Features

### Forwards & Futures
- **Cost of Carry Model** pricing for stocks, indices, commodities, and currencies
- **Currency Forwards** using interest rate parity
- **Forward Curve** generation across maturities
- **Arbitrage Detection** with Cash & Carry / Reverse Cash & Carry strategies

### Interest Rate Swaps
- **Bond Portfolio Method** valuation
- **FRA (Forward Rate Agreement)** approach
- **Yield Curve Builder** with bootstrapping
- **Par Swap Rate** calculator
- **Comparative Advantage** analysis
- **DV01 Risk Metrics**

### Options Pricing
- **Black-Scholes-Merton** analytical pricing
- **Binomial Tree (CRR)** model for European and American options
- **Monte Carlo** simulation
- **Implied Volatility** calculator (Newton-Raphson)
- **Put-Call Parity** checker

### Greeks Analysis
- **Delta (Δ)** - Position sensitivity
- **Gamma (Γ)** - Convexity/curvature
- **Vega (ν)** - Volatility exposure
- **Theta (Θ)** - Time decay
- **Rho (ρ)** - Interest rate sensitivity
- **Higher-order Greeks** - Vanna, Volga, Charm, Speed

### Option Strategies
- Covered Call, Protective Put
- Bull/Bear Spreads
- Straddles & Strangles
- Butterfly Spread
- Iron Condor
- Custom strategy builder

### Portfolio Analytics
- Multi-asset portfolio construction
- Aggregate Greeks
- Value at Risk (VaR)
- Scenario Analysis

## 📁 Project Structure

```
derivatives_pricer/
├── app.py                      # Main Streamlit entry point
├── requirements.txt            # Dependencies
├── README.md                   # This file
├── config/
│   └── settings.py             # Global configurations
├── models/
│   ├── forwards.py             # Forward/Future pricing engine
│   ├── swaps.py                # Interest Rate Swap pricing engine
│   ├── options.py              # Option pricing (BSM + Binomial)
│   └── greeks.py               # Greeks calculator
├── utils/
│   ├── market_data.py          # Market data fetching
│   ├── yield_curve.py          # Yield curve construction
│   └── validators.py           # Input validation
├── visualizations/
│   ├── payoff_diagrams.py      # Payoff charts
│   ├── greeks_plots.py         # Greeks sensitivity charts
│   ├── surface_plots.py        # 3D volatility/P&L surfaces
│   └── binomial_tree.py        # Binomial tree visualization
└── pages/
    ├── 1_📊_Forwards_Futures.py # Forwards & Futures page
    ├── 2_🔄_Swaps.py            # Interest Rate Swaps page
    ├── 3_🎯_Options.py          # Options pricing page
    ├── 4_📐_Strategies.py       # Combined strategies page
    └── 5_💼_Portfolio.py        # Portfolio analytics page
```

## 🛠️ Installation

1. **Clone or download the repository:**
```bash
cd derivatives_pricer
```

2. **Create a virtual environment (recommended):**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies:**
```bash
pip install -r requirements.txt
```

## 🚀 Running the Application

```bash
streamlit run app.py
```

Or specify a custom port:
```bash
streamlit run app.py --server.port 8080
```

The application will open in your default web browser at `http://localhost:8501`.

## 📐 Key Mathematical Formulas

### Forward Pricing (Cost of Carry)
```
F = S₀ × e^((r - q + u - y) × T)
```
Where:
- S₀ = Spot price
- r = Risk-free rate
- q = Dividend yield
- u = Storage cost
- y = Convenience yield
- T = Time to maturity

### Black-Scholes-Merton
```
Call: C = S × e^(-qT) × N(d₁) - K × e^(-rT) × N(d₂)
Put:  P = K × e^(-rT) × N(-d₂) - S × e^(-qT) × N(-d₁)

d₁ = [ln(S/K) + (r - q + σ²/2)T] / (σ√T)
d₂ = d₁ - σ√T
```

### Par Swap Rate
```
R = (1 - DF_n) / Σ(DF_i × τ_i)
```

### Put-Call Parity
```
C - P = S × e^(-qT) - K × e^(-rT)
```

## 📊 Screenshots

### Main Dashboard
The home page provides an overview of all available modules and quick calculations.

### Options Pricing
Full BSM pricing with Greeks analysis, payoff diagrams, and binomial tree visualization.

### Greeks Analysis
Comprehensive sensitivity analysis with interactive charts showing Greeks vs Spot, Time, and Volatility.

### 3D Surfaces
Interactive 3D visualizations for volatility surfaces, P&L surfaces, and Greek surfaces.

## ⚠️ Disclaimer

This application is for **educational and analytical purposes only**. All pricing models assume idealized market conditions:
- Continuous trading
- No transaction costs
- Perfect liquidity
- Constant volatility

Real trading decisions should incorporate market frictions and use validated production systems.

## 📝 License

MIT License - feel free to use and modify for your own projects.

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📧 Contact

For questions or feedback, please open an issue on the repository.

---

Made with ❤️ for Finance Education

