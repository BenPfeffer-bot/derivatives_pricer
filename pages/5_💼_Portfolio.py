"""
Portfolio Analytics Page

Aggregate portfolio analysis with risk metrics.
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
from models.forwards import ForwardPricer

# Page config
st.set_page_config(
    page_title="Portfolio Analytics | Derivative Pricer",
    page_icon="💼",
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
    .portfolio-card {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 10px;
        padding: 20px;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("💼 Portfolio Analytics")
    st.markdown("### Aggregate Analysis & Risk Management")
    
    # Initialize
    pricer = OptionPricer()
    greeks_calc = GreeksCalculator()
    forward_pricer = ForwardPricer()
    
    # Initialize session state for portfolio
    if 'portfolio' not in st.session_state:
        st.session_state.portfolio = []
    
    # Tabs
    tab1, tab2, tab3 = st.tabs([
        "📦 Portfolio Builder",
        "📊 Risk Analytics",
        "🎭 Scenario Analysis"
    ])
    
    with tab1:
        st.markdown("---")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("### Add Position")
            
            position_type = st.selectbox(
                "Position Type",
                ["Stock", "Option", "Forward"]
            )
            
            if position_type == "Stock":
                st.markdown("#### Stock Position")
                symbol = st.text_input("Symbol", value="AAPL")
                stock_price = st.number_input("Price", value=100.0, step=1.0)
                shares = st.number_input("Shares", value=100, min_value=1)
                direction = st.radio("Direction", ["Long", "Short"], horizontal=True, key="stock_dir")
                
                if st.button("Add Stock", type="primary"):
                    position = {
                        'type': 'stock',
                        'symbol': symbol,
                        'price': stock_price,
                        'quantity': shares,
                        'direction': direction.lower(),
                        'value': stock_price * shares * (1 if direction == "Long" else -1)
                    }
                    st.session_state.portfolio.append(position)
                    st.success(f"Added {direction} {shares} {symbol} @ ${stock_price}")
            
            elif position_type == "Option":
                st.markdown("#### Option Position")
                opt_symbol = st.text_input("Underlying", value="AAPL", key="opt_sym")
                opt_spot = st.number_input("Spot Price", value=100.0, step=1.0, key="opt_spot")
                opt_strike = st.number_input("Strike", value=100.0, step=1.0, key="opt_strike")
                opt_type = st.selectbox("Type", ["Call", "Put"])
                opt_time = st.number_input("Time to Expiry (months)", value=3, min_value=1)
                opt_vol = st.slider("Volatility (%)", 1, 100, 20, key="opt_vol")
                opt_rate = st.slider("Risk-Free Rate (%)", 0.0, 20.0, 5.0, key="opt_rate")
                opt_contracts = st.number_input("Contracts", value=1, min_value=1)
                opt_direction = st.radio("Direction", ["Long", "Short"], horizontal=True, key="opt_dir")
                
                if st.button("Add Option", type="primary"):
                    result = pricer.black_scholes(
                        opt_spot, opt_strike, opt_time/12, 
                        opt_rate/100, opt_vol/100, opt_type.lower()
                    )
                    greeks = greeks_calc.calculate_all_greeks(
                        opt_spot, opt_strike, opt_time/12,
                        opt_rate/100, opt_vol/100, opt_type.lower()
                    )
                    
                    sign = 1 if opt_direction == "Long" else -1
                    
                    position = {
                        'type': 'option',
                        'symbol': opt_symbol,
                        'option_type': opt_type.lower(),
                        'spot': opt_spot,
                        'strike': opt_strike,
                        'time': opt_time/12,
                        'vol': opt_vol/100,
                        'rate': opt_rate/100,
                        'price': result.price,
                        'quantity': opt_contracts,
                        'direction': opt_direction.lower(),
                        'value': result.price * opt_contracts * 100 * sign,
                        'delta': greeks.delta * opt_contracts * sign,
                        'gamma': greeks.gamma * opt_contracts * sign,
                        'vega': greeks.vega * opt_contracts * sign,
                        'theta': greeks.theta * opt_contracts * sign
                    }
                    st.session_state.portfolio.append(position)
                    st.success(f"Added {opt_direction} {opt_contracts} {opt_type} @ ${result.price:.4f}")
            
            else:
                st.markdown("#### Forward Position")
                fwd_symbol = st.text_input("Underlying", value="OIL", key="fwd_sym")
                fwd_spot = st.number_input("Spot Price", value=80.0, step=1.0, key="fwd_spot")
                fwd_rate = st.slider("Risk-Free Rate (%)", 0.0, 20.0, 5.0, key="fwd_rate")
                fwd_time = st.number_input("Time to Maturity (months)", value=6, min_value=1)
                fwd_contracts = st.number_input("Contracts", value=1, min_value=1)
                fwd_direction = st.radio("Direction", ["Long", "Short"], horizontal=True, key="fwd_dir")
                
                if st.button("Add Forward", type="primary"):
                    result = forward_pricer.calculate_forward_price(
                        fwd_spot, fwd_rate/100, fwd_time/12
                    )
                    
                    sign = 1 if fwd_direction == "Long" else -1
                    
                    position = {
                        'type': 'forward',
                        'symbol': fwd_symbol,
                        'spot': fwd_spot,
                        'forward_price': result.forward_price,
                        'time': fwd_time/12,
                        'rate': fwd_rate/100,
                        'quantity': fwd_contracts,
                        'direction': fwd_direction.lower(),
                        'value': 0,  # Forward value at inception is 0
                        'delta': fwd_contracts * sign  # Forward delta = 1
                    }
                    st.session_state.portfolio.append(position)
                    st.success(f"Added {fwd_direction} {fwd_contracts} Forward @ ${result.forward_price:.2f}")
            
            st.markdown("---")
            
            if st.button("Clear Portfolio", type="secondary"):
                st.session_state.portfolio = []
                st.rerun()
        
        with col2:
            st.markdown("### 📋 Current Portfolio")
            
            if st.session_state.portfolio:
                # Build portfolio table
                portfolio_data = []
                
                for i, pos in enumerate(st.session_state.portfolio):
                    if pos['type'] == 'stock':
                        portfolio_data.append({
                            '#': i + 1,
                            'Type': 'Stock',
                            'Symbol': pos['symbol'],
                            'Details': f"{pos['direction'].capitalize()} {pos['quantity']} shares",
                            'Price': f"${pos['price']:.2f}",
                            'Value': f"${pos['value']:,.2f}",
                            'Delta': pos['quantity'] / 100 if pos['direction'] == 'long' else -pos['quantity'] / 100
                        })
                    elif pos['type'] == 'option':
                        portfolio_data.append({
                            '#': i + 1,
                            'Type': f"{pos['option_type'].capitalize()} Option",
                            'Symbol': pos['symbol'],
                            'Details': f"{pos['direction'].capitalize()} {pos['quantity']} K=${pos['strike']:.0f}",
                            'Price': f"${pos['price']:.4f}",
                            'Value': f"${pos['value']:,.2f}",
                            'Delta': f"{pos['delta']:.4f}"
                        })
                    else:
                        portfolio_data.append({
                            '#': i + 1,
                            'Type': 'Forward',
                            'Symbol': pos['symbol'],
                            'Details': f"{pos['direction'].capitalize()} {pos['quantity']} @ ${pos['forward_price']:.2f}",
                            'Price': f"${pos['forward_price']:.2f}",
                            'Value': f"${pos['value']:,.2f}",
                            'Delta': f"{pos.get('delta', 0):.4f}"
                        })
                
                df = pd.DataFrame(portfolio_data)
                st.dataframe(df, use_container_width=True, hide_index=True)
                
                # Portfolio summary
                st.markdown("---")
                st.markdown("### 📊 Portfolio Summary")
                
                total_value = sum(p['value'] for p in st.session_state.portfolio)
                total_delta = sum(p.get('delta', 0) for p in st.session_state.portfolio)
                total_gamma = sum(p.get('gamma', 0) for p in st.session_state.portfolio)
                total_vega = sum(p.get('vega', 0) for p in st.session_state.portfolio)
                total_theta = sum(p.get('theta', 0) for p in st.session_state.portfolio)
                
                scol1, scol2, scol3, scol4, scol5 = st.columns(5)
                
                with scol1:
                    color = "#00d4aa" if total_value >= 0 else "#ff6b6b"
                    st.markdown(f"""
                    <div class='portfolio-card' style='text-align: center;'>
                        <p style='color: #a0aec0;'>Total Value</p>
                        <p style='color: {color}; font-size: 20px; font-weight: bold;'>${total_value:,.2f}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                with scol2:
                    st.metric("Net Delta", f"{total_delta:.4f}")
                
                with scol3:
                    st.metric("Net Gamma", f"{total_gamma:.4f}")
                
                with scol4:
                    st.metric("Net Vega", f"{total_vega:.4f}")
                
                with scol5:
                    st.metric("Net Theta", f"{total_theta:.4f}/day")
                
                # Portfolio composition chart
                st.markdown("---")
                
                types = [p['type'] for p in st.session_state.portfolio]
                type_counts = pd.Series(types).value_counts()
                
                fig = go.Figure(data=[go.Pie(
                    labels=type_counts.index,
                    values=type_counts.values,
                    hole=0.4,
                    marker_colors=['#667eea', '#f093fb', '#00d4aa']
                )])
                
                fig.update_layout(
                    title="Portfolio Composition",
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#edf2f7')
                )
                
                st.plotly_chart(fig, use_container_width=True)
            else:
                st.info("No positions in portfolio. Add positions using the form on the left.")
    
    with tab2:
        st.markdown("---")
        
        if not st.session_state.portfolio:
            st.warning("Add positions to analyze risk metrics.")
        else:
            st.markdown("### 📊 Risk Analytics")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("#### Greeks Exposure")
                
                total_delta = sum(p.get('delta', 0) for p in st.session_state.portfolio)
                total_gamma = sum(p.get('gamma', 0) for p in st.session_state.portfolio)
                total_vega = sum(p.get('vega', 0) for p in st.session_state.portfolio)
                total_theta = sum(p.get('theta', 0) for p in st.session_state.portfolio)
                
                greeks_data = {
                    'Greek': ['Delta', 'Gamma', 'Vega', 'Theta'],
                    'Value': [total_delta, total_gamma, total_vega, total_theta],
                    'Exposure': [
                        f"${total_delta * 100:.2f} per $1 move",
                        f"${total_gamma * 100:.2f} delta change per $1 move",
                        f"${total_vega * 100:.2f} per 1% vol change",
                        f"${total_theta:.2f} per day"
                    ]
                }
                
                st.dataframe(pd.DataFrame(greeks_data), use_container_width=True, hide_index=True)
                
                # Greeks bar chart
                fig = go.Figure(data=[go.Bar(
                    x=['Delta', 'Gamma', 'Vega', 'Theta'],
                    y=[total_delta, total_gamma * 10, total_vega, total_theta * 10],
                    marker_color=['#667eea', '#f093fb', '#00d4aa', '#ff6b6b']
                )])
                
                fig.update_layout(
                    title="Greeks Profile (scaled)",
                    paper_bgcolor='rgba(0,0,0,0)',
                    plot_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#edf2f7'),
                    xaxis=dict(gridcolor='#2d3748'),
                    yaxis=dict(gridcolor='#2d3748')
                )
                
                st.plotly_chart(fig, use_container_width=True)
            
            with col2:
                st.markdown("#### Value at Risk (VaR)")
                
                # Simple parametric VaR calculation
                portfolio_value = abs(sum(p['value'] for p in st.session_state.portfolio))
                
                if portfolio_value > 0:
                    # Assume a portfolio vol of 20%
                    portfolio_vol = 0.20
                    
                    confidence = st.slider("Confidence Level (%)", 90, 99, 95)
                    holding_period = st.selectbox("Holding Period", ["1 Day", "10 Days", "30 Days"])
                    
                    days_map = {"1 Day": 1, "10 Days": 10, "30 Days": 30}
                    days = days_map[holding_period]
                    
                    # Z-scores
                    z_scores = {90: 1.28, 95: 1.65, 99: 2.33}
                    z = z_scores.get(confidence, 1.65)
                    
                    # VaR calculation
                    daily_var = portfolio_value * portfolio_vol * z / np.sqrt(252)
                    period_var = daily_var * np.sqrt(days)
                    
                    st.markdown(f"""
                    <div class='portfolio-card'>
                        <h4 style='color: #ff6b6b;'>Value at Risk ({confidence}%)</h4>
                        <p style='font-size: 32px; font-weight: bold; color: #ff6b6b;'>
                            ${period_var:,.2f}
                        </p>
                        <p style='color: #a0aec0;'>
                            {holding_period} holding period
                        </p>
                        <p style='color: #718096; font-size: 12px;'>
                            {confidence}% confident losses won't exceed this amount
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    # VaR distribution
                    returns = np.random.normal(0, portfolio_vol/np.sqrt(252), 10000) * np.sqrt(days)
                    pnl = portfolio_value * returns
                    
                    var_threshold = np.percentile(pnl, 100 - confidence)
                    
                    fig = go.Figure()
                    
                    fig.add_trace(go.Histogram(
                        x=pnl,
                        nbinsx=50,
                        name='P&L Distribution',
                        marker_color='#667eea'
                    ))
                    
                    fig.add_vline(
                        x=var_threshold,
                        line_dash="dash",
                        line_color="#ff6b6b",
                        annotation_text=f"VaR: ${var_threshold:,.0f}"
                    )
                    
                    fig.update_layout(
                        title="P&L Distribution (Monte Carlo)",
                        xaxis_title="P&L ($)",
                        yaxis_title="Frequency",
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font=dict(color='#edf2f7'),
                        xaxis=dict(gridcolor='#2d3748'),
                        yaxis=dict(gridcolor='#2d3748')
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.markdown("---")
        
        if not st.session_state.portfolio:
            st.warning("Add positions to run scenario analysis.")
        else:
            st.markdown("### 🎭 Scenario Analysis")
            
            col1, col2 = st.columns([1, 2])
            
            with col1:
                st.markdown("#### Define Scenario")
                
                spot_change = st.slider("Spot Price Change (%)", -30, 30, 0)
                vol_change = st.slider("Volatility Change (%)", -50, 100, 0)
                rate_change = st.slider("Rate Change (bps)", -200, 200, 0)
                time_decay = st.slider("Days Passing", 0, 90, 0)
            
            with col2:
                st.markdown("#### Scenario Impact")
                
                # Calculate impact
                option_positions = [p for p in st.session_state.portfolio if p['type'] == 'option']
                
                if option_positions:
                    total_delta = sum(p.get('delta', 0) for p in st.session_state.portfolio)
                    total_gamma = sum(p.get('gamma', 0) for p in st.session_state.portfolio)
                    total_vega = sum(p.get('vega', 0) for p in st.session_state.portfolio)
                    total_theta = sum(p.get('theta', 0) for p in st.session_state.portfolio)
                    
                    # Approximate P&L using Greeks
                    base_spot = option_positions[0]['spot']
                    spot_impact = total_delta * (base_spot * spot_change / 100) * 100
                    gamma_impact = 0.5 * total_gamma * (base_spot * spot_change / 100) ** 2 * 10000
                    vega_impact = total_vega * vol_change
                    theta_impact = total_theta * time_decay
                    rate_impact = sum(p.get('rho', 0) for p in option_positions) * (rate_change / 100)
                    
                    total_impact = spot_impact + gamma_impact + vega_impact + theta_impact + rate_impact
                    
                    # Display impacts
                    impacts = {
                        'Factor': ['Spot Move (Delta)', 'Convexity (Gamma)', 'Volatility (Vega)', 
                                  'Time Decay (Theta)', 'Rates (Rho)', 'TOTAL'],
                        'Impact': [
                            f"${spot_impact:,.2f}",
                            f"${gamma_impact:,.2f}",
                            f"${vega_impact:,.2f}",
                            f"${theta_impact:,.2f}",
                            f"${rate_impact:,.2f}",
                            f"${total_impact:,.2f}"
                        ]
                    }
                    
                    st.dataframe(pd.DataFrame(impacts), use_container_width=True, hide_index=True)
                    
                    # Impact visualization
                    fig = go.Figure(data=[go.Waterfall(
                        x=['Delta', 'Gamma', 'Vega', 'Theta', 'Rho', 'Total'],
                        y=[spot_impact, gamma_impact, vega_impact, theta_impact, rate_impact, total_impact],
                        measure=['relative', 'relative', 'relative', 'relative', 'relative', 'total'],
                        connector={"line": {"color": "#4a5568"}},
                        increasing={"marker": {"color": "#00d4aa"}},
                        decreasing={"marker": {"color": "#ff6b6b"}},
                        totals={"marker": {"color": "#667eea"}}
                    )])
                    
                    fig.update_layout(
                        title="Scenario P&L Breakdown",
                        yaxis_title="P&L Impact ($)",
                        paper_bgcolor='rgba(0,0,0,0)',
                        plot_bgcolor='rgba(0,0,0,0)',
                        font=dict(color='#edf2f7'),
                        xaxis=dict(gridcolor='#2d3748'),
                        yaxis=dict(gridcolor='#2d3748')
                    )
                    
                    st.plotly_chart(fig, use_container_width=True)
                    
                    # Summary card
                    color = "#00d4aa" if total_impact >= 0 else "#ff6b6b"
                    st.markdown(f"""
                    <div class='portfolio-card' style='text-align: center;'>
                        <h4>Scenario Result</h4>
                        <p style='font-size: 48px; font-weight: bold; color: {color};'>
                            {"+" if total_impact >= 0 else ""}{total_impact:,.2f}
                        </p>
                        <p style='color: #a0aec0;'>
                            Estimated P&L from scenario
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.info("Add option positions for detailed scenario analysis.")


if __name__ == "__main__":
    main()

