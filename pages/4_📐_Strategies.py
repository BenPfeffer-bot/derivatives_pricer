"""
Option Strategies Page

Implements common option strategies with P&L analysis.
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.options import OptionPricer
from models.greeks import GreeksCalculator
from visualizations.payoff_diagrams import PayoffDiagram

# Page config
st.set_page_config(
    page_title="Option Strategies | Derivative Pricer",
    page_icon="📐",
    layout="wide"
)

st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    .strategy-card {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


STRATEGIES = {
    "Covered Call": {
        "description": "Long stock + Short call. Income generation with capped upside.",
        "legs": [
            {"type": "stock", "position": "long", "quantity": 100},
            {"type": "call", "position": "short", "strike_offset": 0, "quantity": 1}
        ],
        "outlook": "Neutral to slightly bullish",
        "max_profit": "Premium + (Strike - Stock Price)",
        "max_loss": "Stock Price - Premium (if stock goes to 0)"
    },
    "Protective Put": {
        "description": "Long stock + Long put. Portfolio insurance.",
        "legs": [
            {"type": "stock", "position": "long", "quantity": 100},
            {"type": "put", "position": "long", "strike_offset": 0, "quantity": 1}
        ],
        "outlook": "Bullish with downside protection",
        "max_profit": "Unlimited",
        "max_loss": "(Stock Price - Strike) + Premium"
    },
    "Bull Call Spread": {
        "description": "Long lower strike call + Short higher strike call.",
        "legs": [
            {"type": "call", "position": "long", "strike_offset": -5, "quantity": 1},
            {"type": "call", "position": "short", "strike_offset": 5, "quantity": 1}
        ],
        "outlook": "Moderately bullish",
        "max_profit": "High Strike - Low Strike - Net Premium",
        "max_loss": "Net Premium Paid"
    },
    "Bear Put Spread": {
        "description": "Long higher strike put + Short lower strike put.",
        "legs": [
            {"type": "put", "position": "long", "strike_offset": 5, "quantity": 1},
            {"type": "put", "position": "short", "strike_offset": -5, "quantity": 1}
        ],
        "outlook": "Moderately bearish",
        "max_profit": "High Strike - Low Strike - Net Premium",
        "max_loss": "Net Premium Paid"
    },
    "Long Straddle": {
        "description": "Long call + Long put at same strike. Profit from big moves.",
        "legs": [
            {"type": "call", "position": "long", "strike_offset": 0, "quantity": 1},
            {"type": "put", "position": "long", "strike_offset": 0, "quantity": 1}
        ],
        "outlook": "High volatility expected",
        "max_profit": "Unlimited",
        "max_loss": "Total Premium Paid"
    },
    "Long Strangle": {
        "description": "Long OTM call + Long OTM put. Cheaper than straddle.",
        "legs": [
            {"type": "call", "position": "long", "strike_offset": 5, "quantity": 1},
            {"type": "put", "position": "long", "strike_offset": -5, "quantity": 1}
        ],
        "outlook": "Very high volatility expected",
        "max_profit": "Unlimited",
        "max_loss": "Total Premium Paid"
    },
    "Iron Condor": {
        "description": "Short strangle + Long further OTM strangle. Profit from range.",
        "legs": [
            {"type": "put", "position": "long", "strike_offset": -15, "quantity": 1},
            {"type": "put", "position": "short", "strike_offset": -5, "quantity": 1},
            {"type": "call", "position": "short", "strike_offset": 5, "quantity": 1},
            {"type": "call", "position": "long", "strike_offset": 15, "quantity": 1}
        ],
        "outlook": "Low volatility, range-bound",
        "max_profit": "Net Premium Received",
        "max_loss": "Width of Spread - Net Premium"
    },
    "Butterfly Spread": {
        "description": "Long 1 low strike + Short 2 mid strike + Long 1 high strike.",
        "legs": [
            {"type": "call", "position": "long", "strike_offset": -10, "quantity": 1},
            {"type": "call", "position": "short", "strike_offset": 0, "quantity": 2},
            {"type": "call", "position": "long", "strike_offset": 10, "quantity": 1}
        ],
        "outlook": "Low volatility, price near strike",
        "max_profit": "Mid Strike - Low Strike - Net Premium",
        "max_loss": "Net Premium Paid"
    }
}


def main():
    st.title("📐 Option Strategies")
    st.markdown("### Multi-Leg Strategy Analysis & P&L Visualization")
    
    # Initialize
    theme = st.session_state.get('theme', 'dark')
    pricer = OptionPricer()
    greeks_calc = GreeksCalculator()
    payoff_viz = PayoffDiagram(theme=theme)
    
    # Sidebar inputs
    with st.sidebar:
        st.markdown("### 📥 Base Parameters")
        
        spot = st.number_input("Spot Price", value=100.0, min_value=0.01, step=1.0)
        risk_free = st.slider("Risk-Free Rate (%)", 0.0, 20.0, 5.0, 0.1) / 100
        volatility = st.slider("Volatility (%)", 1, 100, 20) / 100
        time_to_maturity = st.slider("Time to Maturity (months)", 1, 24, 3) / 12
        dividend = st.slider("Dividend Yield (%)", 0.0, 10.0, 0.0, 0.1) / 100
        
        st.markdown("---")
    
    # Main tabs
    tab1, tab2 = st.tabs(["📊 Pre-Built Strategies", "🔧 Custom Strategy Builder"])
    
    with tab1:
        st.markdown("---")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("### Select Strategy")
            
            strategy_name = st.selectbox(
                "Strategy Type",
                list(STRATEGIES.keys())
            )
            
            strategy = STRATEGIES[strategy_name]
            
            # Display strategy info
            st.markdown(f"""
            <div class='strategy-card'>
                <h4>{strategy_name}</h4>
                <p style='color: #a0aec0;'>{strategy['description']}</p>
                <p><strong>Outlook:</strong> {strategy['outlook']}</p>
                <p style='color: #00d4aa;'><strong>Max Profit:</strong> {strategy['max_profit']}</p>
                <p style='color: #ff6b6b;'><strong>Max Loss:</strong> {strategy['max_loss']}</p>
            </div>
            """, unsafe_allow_html=True)
            
            # Strike adjustment
            st.markdown("### Strike Adjustment")
            strike_base = st.number_input("ATM Strike", value=spot, step=1.0)
        
        with col2:
            # Build legs for payoff
            legs = []
            total_premium = 0
            total_delta = 0
            total_gamma = 0
            total_vega = 0
            total_theta = 0
            
            for leg_def in strategy['legs']:
                leg_type = leg_def['type']
                position = leg_def['position']
                quantity = leg_def['quantity']
                
                if leg_type == 'stock':
                    legs.append({
                        'type': 'stock',
                        'position': position,
                        'quantity': quantity,
                        'cost': spot
                    })
                    if position == 'long':
                        total_delta += quantity / 100
                else:
                    strike = strike_base + leg_def.get('strike_offset', 0)
                    result = pricer.black_scholes(spot, strike, time_to_maturity, risk_free, volatility, leg_type, dividend)
                    greeks = greeks_calc.calculate_all_greeks(spot, strike, time_to_maturity, risk_free, volatility, leg_type, dividend)
                    
                    premium = result.price * quantity * 100  # Per contract (100 shares)
                    
                    legs.append({
                        'type': leg_type,
                        'position': position,
                        'strike': strike,
                        'premium': result.price,
                        'quantity': quantity
                    })
                    
                    sign = 1 if position == 'long' else -1
                    total_premium += premium * sign
                    total_delta += greeks.delta * quantity * sign
                    total_gamma += greeks.gamma * quantity * sign
                    total_vega += greeks.vega * quantity * sign
                    total_theta += greeks.theta * quantity * sign
            
            # Display strategy metrics
            st.markdown("### 📊 Strategy Metrics")
            
            mcol1, mcol2, mcol3, mcol4 = st.columns(4)
            
            with mcol1:
                color = "#ff6b6b" if total_premium < 0 else "#00d4aa"
                st.markdown(f"""
                <div class='strategy-card' style='text-align: center;'>
                    <p style='color: #a0aec0;'>Net Premium</p>
                    <p style='color: {color}; font-size: 24px; font-weight: bold;'>
                        {'Credit' if total_premium > 0 else 'Debit'}: ${abs(total_premium):.2f}
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            with mcol2:
                st.metric("Net Delta", f"{total_delta:.4f}")
            
            with mcol3:
                st.metric("Net Gamma", f"{total_gamma:.4f}")
            
            with mcol4:
                st.metric("Net Theta", f"{total_theta:.4f}/day")
            
            # Payoff diagram
            st.markdown("---")
            st.markdown("### 📈 Payoff Diagram")
            
            fig = payoff_viz.create_strategy_payoff(
                legs=legs,
                spot=spot,
                title=f"{strategy_name} Payoff"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Legs breakdown
            st.markdown("---")
            st.markdown("### 📋 Position Details")
            
            legs_data = []
            for i, leg in enumerate(legs):
                if leg['type'] == 'stock':
                    legs_data.append({
                        'Leg': i + 1,
                        'Type': 'Stock',
                        'Position': leg['position'].capitalize(),
                        'Strike': '-',
                        'Premium': f"${leg['cost']:.2f}",
                        'Quantity': leg['quantity']
                    })
                else:
                    legs_data.append({
                        'Leg': i + 1,
                        'Type': leg['type'].capitalize(),
                        'Position': leg['position'].capitalize(),
                        'Strike': f"${leg['strike']:.2f}",
                        'Premium': f"${leg['premium']:.4f}",
                        'Quantity': leg['quantity']
                    })
            
            st.dataframe(pd.DataFrame(legs_data), use_container_width=True, hide_index=True)
    
    with tab2:
        st.markdown("---")
        st.markdown("### 🔧 Build Your Own Strategy")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Add Legs")
            
            num_legs = st.number_input("Number of Legs", min_value=1, max_value=6, value=2)
            
            custom_legs = []
            
            for i in range(num_legs):
                st.markdown(f"**Leg {i+1}**")
                
                lcol1, lcol2 = st.columns(2)
                
                with lcol1:
                    leg_type = st.selectbox(f"Type", ["Call", "Put", "Stock"], key=f"type_{i}")
                    position = st.selectbox(f"Position", ["Long", "Short"], key=f"pos_{i}")
                
                with lcol2:
                    if leg_type != "Stock":
                        strike = st.number_input(f"Strike", value=spot, step=1.0, key=f"strike_{i}")
                        quantity = st.number_input(f"Contracts", min_value=1, max_value=100, value=1, key=f"qty_{i}")
                    else:
                        strike = None
                        quantity = st.number_input(f"Shares", min_value=1, max_value=10000, value=100, key=f"shares_{i}")
                
                if leg_type == "Stock":
                    custom_legs.append({
                        'type': 'stock',
                        'position': position.lower(),
                        'quantity': quantity,
                        'cost': spot
                    })
                else:
                    result = pricer.black_scholes(spot, strike, time_to_maturity, risk_free, volatility, leg_type.lower(), dividend)
                    custom_legs.append({
                        'type': leg_type.lower(),
                        'position': position.lower(),
                        'strike': strike,
                        'premium': result.price,
                        'quantity': quantity
                    })
                
                st.markdown("---")
        
        with col2:
            if custom_legs:
                # Calculate strategy metrics
                custom_premium = 0
                custom_delta = 0
                custom_gamma = 0
                custom_vega = 0
                custom_theta = 0
                
                for leg in custom_legs:
                    if leg['type'] == 'stock':
                        sign = 1 if leg['position'] == 'long' else -1
                        custom_delta += leg['quantity'] / 100 * sign
                    else:
                        greeks = greeks_calc.calculate_all_greeks(
                            spot, leg['strike'], time_to_maturity, 
                            risk_free, volatility, leg['type'], dividend
                        )
                        sign = 1 if leg['position'] == 'long' else -1
                        custom_premium += leg['premium'] * leg['quantity'] * 100 * sign
                        custom_delta += greeks.delta * leg['quantity'] * sign
                        custom_gamma += greeks.gamma * leg['quantity'] * sign
                        custom_vega += greeks.vega * leg['quantity'] * sign
                        custom_theta += greeks.theta * leg['quantity'] * sign
                
                # Display metrics
                st.markdown("### Custom Strategy Metrics")
                
                mcol1, mcol2, mcol3, mcol4 = st.columns(4)
                
                with mcol1:
                    st.metric("Net Premium", f"${custom_premium:.2f}")
                with mcol2:
                    st.metric("Net Delta", f"{custom_delta:.4f}")
                with mcol3:
                    st.metric("Net Gamma", f"{custom_gamma:.4f}")
                with mcol4:
                    st.metric("Net Theta", f"{custom_theta:.4f}/day")
                
                # Payoff diagram
                st.markdown("---")
                fig = payoff_viz.create_strategy_payoff(
                    legs=custom_legs,
                    spot=spot,
                    title="Custom Strategy Payoff"
                )
                st.plotly_chart(fig, use_container_width=True)
                
                # P&L at different prices
                st.markdown("---")
                st.markdown("### 📊 P&L Analysis")
                
                spot_prices = np.linspace(spot * 0.7, spot * 1.3, 7)
                pnl_data = []
                
                for sp in spot_prices:
                    pnl = 0
                    for leg in custom_legs:
                        if leg['type'] == 'stock':
                            sign = 1 if leg['position'] == 'long' else -1
                            pnl += (sp - spot) * leg['quantity'] * sign
                        else:
                            if leg['type'] == 'call':
                                intrinsic = max(sp - leg['strike'], 0)
                            else:
                                intrinsic = max(leg['strike'] - sp, 0)
                            
                            sign = 1 if leg['position'] == 'long' else -1
                            pnl += (intrinsic - leg['premium']) * leg['quantity'] * 100 * sign
                    
                    pnl_data.append({
                        'Spot Price': f"${sp:.2f}",
                        'P&L': f"${pnl:.2f}",
                        'P&L %': f"{pnl/abs(custom_premium)*100:.1f}%" if custom_premium != 0 else "N/A"
                    })
                
                st.dataframe(pd.DataFrame(pnl_data), use_container_width=True, hide_index=True)


if __name__ == "__main__":
    main()

