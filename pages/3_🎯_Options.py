"""
Options Pricing Page

Implements Black-Scholes-Merton, Binomial Tree, and Monte Carlo pricing.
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
from visualizations.greeks_plots import GreeksPlotter
from visualizations.surface_plots import SurfacePlotter
from visualizations.binomial_tree import BinomialTreeVisualizer

# Page config
st.set_page_config(
    page_title="Options Pricing | Derivative Pricer",
    page_icon="🎯",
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
    .greek-card {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 10px;
        padding: 15px;
        text-align: center;
        margin: 5px;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("🎯 Options Pricing")
    st.markdown("### Black-Scholes-Merton, Binomial Tree & Greeks Analysis")
    
    # Initialize
    theme = st.session_state.get('theme', 'dark')
    pricer = OptionPricer()
    greeks_calc = GreeksCalculator()
    payoff_viz = PayoffDiagram(theme=theme)
    greeks_viz = GreeksPlotter(theme=theme)
    surface_viz = SurfacePlotter(theme=theme)
    tree_viz = BinomialTreeVisualizer(theme=theme)
    
    # Sidebar inputs
    with st.sidebar:
        st.markdown("### 📥 Option Parameters")
        
        spot = st.number_input("Spot Price (S)", value=100.0, min_value=0.01, step=1.0)
        strike = st.number_input("Strike Price (K)", value=100.0, min_value=0.01, step=1.0)
        
        time_method = st.selectbox("Time Input", ["Years", "Days"])
        if time_method == "Years":
            time_to_maturity = st.number_input("Time to Maturity (years)", value=1.0, min_value=0.01, max_value=30.0, step=0.1)
        else:
            days = st.number_input("Days to Expiration", value=365, min_value=1, max_value=10950)
            time_to_maturity = days / 365
        
        volatility = st.slider("Volatility (σ %)", min_value=1, max_value=150, value=20) / 100
        risk_free = st.slider("Risk-Free Rate (%)", min_value=0.0, max_value=20.0, value=5.0, step=0.1) / 100
        dividend = st.slider("Dividend Yield (%)", min_value=0.0, max_value=15.0, value=0.0, step=0.1) / 100
        
        option_type = st.selectbox("Option Type", ["Call", "Put"])
        exercise = st.selectbox("Exercise Style", ["European", "American"])
        
        st.markdown("---")
    
    # Main tabs
    tab1, tab2, tab3, tab4, tab5 = st.tabs([
        "🎯 BSM Pricer",
        "📊 Greeks Analysis",
        "🌲 Binomial Tree",
        "📈 Surfaces",
        "⚖️ Put-Call Parity"
    ])
    
    opt_type = option_type.lower()
    is_american = exercise == "American"
    
    with tab1:
        st.markdown("---")
        
        col1, col2 = st.columns([2, 1])
        
        with col1:
            # Calculate BSM price
            bsm_result = pricer.black_scholes(spot, strike, time_to_maturity, risk_free, volatility, opt_type, dividend)
            greeks = greeks_calc.calculate_all_greeks(spot, strike, time_to_maturity, risk_free, volatility, opt_type, dividend)
            
            # Main results
            st.markdown("### 💰 Option Valuation")
            
            rcol1, rcol2, rcol3, rcol4 = st.columns(4)
            
            with rcol1:
                st.markdown(f"""
                <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                            border-radius: 15px; padding: 20px; text-align: center;'>
                    <p style='color: rgba(255,255,255,0.8); margin: 0;'>BSM Price</p>
                    <p style='color: white; font-size: 32px; font-weight: bold; margin: 5px 0;'>
                        ${bsm_result.price:.4f}
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            with rcol2:
                st.metric("Intrinsic Value", f"${bsm_result.intrinsic_value:.4f}")
            
            with rcol3:
                st.metric("Time Value", f"${bsm_result.time_value:.4f}")
            
            with rcol4:
                moneyness_color = "#00d4aa" if bsm_result.moneyness == "ITM" else ("#ff6b6b" if bsm_result.moneyness == "OTM" else "#ffd93d")
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #a0aec0; margin: 0;'>Moneyness</p>
                    <p style='color: {moneyness_color}; font-size: 24px; font-weight: bold;'>{bsm_result.moneyness}</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Greeks summary
            st.markdown("---")
            st.markdown("### 📊 Greeks Summary")
            
            gcol1, gcol2, gcol3, gcol4, gcol5 = st.columns(5)
            
            with gcol1:
                delta_color = "#00d4aa" if greeks.delta > 0 else "#ff6b6b"
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #667eea;'>Delta (Δ)</p>
                    <p style='color: {delta_color}; font-size: 20px; font-weight: bold;'>{greeks.delta:.4f}</p>
                    <p style='color: #718096; font-size: 11px;'>Position sensitivity</p>
                </div>
                """, unsafe_allow_html=True)
            
            with gcol2:
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #f093fb;'>Gamma (Γ)</p>
                    <p style='color: #edf2f7; font-size: 20px; font-weight: bold;'>{greeks.gamma:.4f}</p>
                    <p style='color: #718096; font-size: 11px;'>Delta change rate</p>
                </div>
                """, unsafe_allow_html=True)
            
            with gcol3:
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #00d4aa;'>Vega (ν)</p>
                    <p style='color: #edf2f7; font-size: 20px; font-weight: bold;'>{greeks.vega:.4f}</p>
                    <p style='color: #718096; font-size: 11px;'>Vol sensitivity</p>
                </div>
                """, unsafe_allow_html=True)
            
            with gcol4:
                theta_color = "#ff6b6b" if greeks.theta < 0 else "#00d4aa"
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #ff6b6b;'>Theta (Θ)</p>
                    <p style='color: {theta_color}; font-size: 20px; font-weight: bold;'>{greeks.theta:.4f}</p>
                    <p style='color: #718096; font-size: 11px;'>Daily time decay</p>
                </div>
                """, unsafe_allow_html=True)
            
            with gcol5:
                st.markdown(f"""
                <div class='greek-card'>
                    <p style='color: #ffd93d;'>Rho (ρ)</p>
                    <p style='color: #edf2f7; font-size: 20px; font-weight: bold;'>{greeks.rho:.4f}</p>
                    <p style='color: #718096; font-size: 11px;'>Rate sensitivity</p>
                </div>
                """, unsafe_allow_html=True)
            
            # Payoff diagram
            st.markdown("---")
            st.markdown("### 📈 Payoff Diagram")
            
            # Calculate option values across spot range for current value curve
            spot_range = (spot * 0.7, spot * 1.3)
            spots = np.linspace(spot_range[0], spot_range[1], 100)
            current_values = np.array([pricer.black_scholes(s, strike, time_to_maturity, risk_free, volatility, opt_type, dividend).price for s in spots])
            
            fig = payoff_viz.create_option_payoff(
                spot=spot,
                strike=strike,
                premium=bsm_result.price,
                option_type=opt_type,
                position='long',
                current_value=current_values,
                spot_range=spot_range,
                title=f"Long {option_type} Option Payoff"
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            st.markdown("### 📋 Parameters")
            
            params_df = pd.DataFrame({
                'Parameter': ['Spot (S)', 'Strike (K)', 'Time (T)', 'Vol (σ)', 'Rate (r)', 'Div (q)', 'd₁', 'd₂'],
                'Value': [
                    f"${spot:.2f}",
                    f"${strike:.2f}",
                    f"{time_to_maturity:.4f} yrs",
                    f"{volatility*100:.1f}%",
                    f"{risk_free*100:.2f}%",
                    f"{dividend*100:.2f}%",
                    f"{bsm_result.d1:.4f}" if bsm_result.d1 else "N/A",
                    f"{bsm_result.d2:.4f}" if bsm_result.d2 else "N/A"
                ]
            })
            st.dataframe(params_df, use_container_width=True, hide_index=True)
            
            st.markdown("---")
            st.markdown("### 📊 Probabilities")
            
            if bsm_result.prob_itm:
                st.metric("Prob. of expiring ITM", f"{bsm_result.prob_itm*100:.2f}%")
                
                # Probability gauge
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=bsm_result.prob_itm * 100,
                    number={'suffix': '%'},
                    gauge={
                        'axis': {'range': [0, 100]},
                        'bar': {'color': '#667eea'},
                        'bgcolor': '#2d3748',
                        'steps': [
                            {'range': [0, 50], 'color': 'rgba(255,107,107,0.3)'},
                            {'range': [50, 100], 'color': 'rgba(0,212,170,0.3)'}
                        ]
                    }
                ))
                fig.update_layout(
                    height=200,
                    paper_bgcolor='rgba(0,0,0,0)',
                    font=dict(color='#edf2f7')
                )
                st.plotly_chart(fig, use_container_width=True)
            
            # Compare with Binomial
            st.markdown("---")
            st.markdown("### 🔄 Model Comparison")
            
            bin_result = pricer.binomial_tree(spot, strike, time_to_maturity, risk_free, volatility, 100, opt_type, is_american, dividend)
            
            st.metric("Binomial (100 steps)", f"${bin_result.price:.4f}", 
                     delta=f"{(bin_result.price - bsm_result.price):.4f}")
            
            if is_american:
                euro_result = pricer.binomial_tree(spot, strike, time_to_maturity, risk_free, volatility, 100, opt_type, False, dividend)
                early_ex_premium = bin_result.price - euro_result.price
                st.metric("Early Exercise Premium", f"${early_ex_premium:.4f}")
    
    with tab2:
        st.markdown("---")
        st.markdown("### 📊 Greeks Sensitivity Analysis")
        
        analysis_type = st.selectbox(
            "Sensitivity Analysis",
            ["Greeks vs Spot Price", "Greeks vs Time to Maturity", "Greeks vs Volatility", "Single Greek Deep Dive"]
        )
        
        if analysis_type == "Greeks vs Spot Price":
            fig = greeks_viz.plot_greeks_vs_spot(
                K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                q=dividend, option_type=opt_type, current_spot=spot
            )
            st.plotly_chart(fig, use_container_width=True)
        
        elif analysis_type == "Greeks vs Time to Maturity":
            fig = greeks_viz.plot_greeks_vs_time(
                S=spot, K=strike, r=risk_free, sigma=volatility,
                q=dividend, option_type=opt_type, max_time=max(2, time_to_maturity * 2)
            )
            st.plotly_chart(fig, use_container_width=True)
        
        elif analysis_type == "Greeks vs Volatility":
            fig = greeks_viz.plot_greeks_vs_volatility(
                S=spot, K=strike, T=time_to_maturity, r=risk_free,
                q=dividend, option_type=opt_type
            )
            st.plotly_chart(fig, use_container_width=True)
        
        else:
            greek_choice = st.selectbox("Select Greek", ["delta", "gamma", "vega", "theta", "rho"])
            fig = greeks_viz.plot_single_greek(
                greek_name=greek_choice,
                S=spot, K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                q=dividend, show_both_types=True
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Greeks interpretation
        with st.expander("📚 Greeks Interpretation Guide"):
            st.markdown(f"""
            ### Your Option's Greeks Explained
            
            | Greek | Value | Interpretation |
            |-------|-------|----------------|
            | **Delta (Δ)** | {greeks.delta:.4f} | For a $1 move in the stock, the option moves ~${abs(greeks.delta):.2f}. {"Buy" if greeks.delta > 0 else "Sell"} {abs(int(greeks.delta * 100))} shares to delta-hedge 100 options. |
            | **Gamma (Γ)** | {greeks.gamma:.4f} | Delta changes by {greeks.gamma:.4f} for each $1 move. {"High gamma = frequent rebalancing needed." if greeks.gamma > 0.02 else "Low gamma = less frequent rebalancing."} |
            | **Vega (ν)** | {greeks.vega:.4f} | For 1% change in IV, option price changes by ${greeks.vega:.4f}. {"High vega = sensitive to vol changes." if greeks.vega > 0.3 else ""} |
            | **Theta (Θ)** | {greeks.theta:.4f} | {"Loses" if greeks.theta < 0 else "Gains"} ${abs(greeks.theta):.4f} per day from time decay. |
            | **Rho (ρ)** | {greeks.rho:.4f} | For 1% rate change, price changes by ${greeks.rho:.4f}. Usually small effect for short-dated options. |
            """)
    
    with tab3:
        st.markdown("---")
        st.markdown("### 🌲 Binomial Tree Visualization")
        
        tree_col1, tree_col2 = st.columns([1, 3])
        
        with tree_col1:
            st.markdown("#### Tree Parameters")
            
            tree_steps = st.slider(
                "Number of Steps",
                min_value=2,
                max_value=8,
                value=4,
                help="More steps = more accurate but harder to visualize"
            )
            
            show_values = st.checkbox("Show Option Values", value=True)
            tree_american = st.checkbox("American Style", value=is_american)
        
        with tree_col2:
            fig = tree_viz.create_tree_visualization(
                S=spot, K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                N=tree_steps, option_type=opt_type, american=tree_american,
                show_values=show_values
            )
            st.plotly_chart(fig, use_container_width=True)
        
        # Convergence analysis
        st.markdown("---")
        st.markdown("### 📈 Convergence to Black-Scholes")
        
        conv_col1, conv_col2 = st.columns([2, 1])
        
        with conv_col1:
            fig = tree_viz.create_convergence_plot(
                S=spot, K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                option_type=opt_type, american=tree_american, max_steps=200
            )
            st.plotly_chart(fig, use_container_width=True)
        
        with conv_col2:
            st.markdown("#### Convergence Analysis")
            
            # Calculate prices at different steps
            steps_list = [10, 25, 50, 100, 200]
            prices = []
            for n in steps_list:
                result = pricer.binomial_tree(spot, strike, time_to_maturity, risk_free, volatility, n, opt_type, tree_american, dividend)
                prices.append(result.price)
            
            conv_df = pd.DataFrame({
                'Steps': steps_list,
                'Price': [f"${p:.4f}" for p in prices],
                'Error vs BSM': [f"${abs(p - bsm_result.price):.4f}" for p in prices]
            })
            st.dataframe(conv_df, use_container_width=True, hide_index=True)
        
        # Early exercise analysis for American options
        if tree_american and opt_type == 'put':
            st.markdown("---")
            st.markdown("### 🎯 Early Exercise Analysis")
            
            fig = tree_viz.create_early_exercise_analysis(
                S=spot, K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                q=dividend, option_type=opt_type
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        st.markdown("---")
        st.markdown("### 📈 3D Surface Visualizations")
        
        surface_type = st.selectbox(
            "Surface Type",
            ["P&L Surface", "Greek Surface", "Option Value Surface", "Volatility Surface (Demo)"]
        )
        
        if surface_type == "P&L Surface":
            fig = surface_viz.plot_pnl_surface(
                S=spot, K=strike, T=time_to_maturity, r=risk_free, sigma=volatility,
                option_type=opt_type, position='long', premium=bsm_result.price
            )
            st.plotly_chart(fig, use_container_width=True)
        
        elif surface_type == "Greek Surface":
            greek_for_surface = st.selectbox("Select Greek", ["delta", "gamma", "vega", "theta", "rho"], key="greek_surface")
            fig = surface_viz.plot_greek_surface(
                greek_name=greek_for_surface, K=strike, r=risk_free,
                option_type=opt_type, q=dividend, T=time_to_maturity
            )
            st.plotly_chart(fig, use_container_width=True)
        
        elif surface_type == "Option Value Surface":
            fig = surface_viz.plot_option_value_surface(
                K=strike, r=risk_free, sigma=volatility,
                option_type=opt_type, q=dividend
            )
            st.plotly_chart(fig, use_container_width=True)
        
        else:
            # Demo volatility surface
            strikes, maturities, implied_vols = surface_viz.create_sample_vol_surface(
                spot=spot, base_vol=volatility
            )
            fig = surface_viz.plot_volatility_surface(
                strikes=strikes, maturities=maturities,
                implied_vols=implied_vols, spot=spot
            )
            st.plotly_chart(fig, use_container_width=True)
    
    with tab5:
        st.markdown("---")
        st.markdown("### ⚖️ Put-Call Parity Check")
        st.markdown("**Formula:** $C - P = S e^{-qT} - K e^{-rT}$")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Market Prices")
            
            call_price = pricer.black_scholes(spot, strike, time_to_maturity, risk_free, volatility, 'call', dividend).price
            put_price = pricer.black_scholes(spot, strike, time_to_maturity, risk_free, volatility, 'put', dividend).price
            
            market_call = st.number_input("Call Price", value=call_price, step=0.01, format="%.4f")
            market_put = st.number_input("Put Price", value=put_price, step=0.01, format="%.4f")
        
        with col2:
            # Check parity
            parity_result = pricer.put_call_parity_check(
                call_price=market_call,
                put_price=market_put,
                S=spot, K=strike, T=time_to_maturity, r=risk_free, q=dividend
            )
            
            st.markdown("#### Parity Analysis")
            
            pcol1, pcol2, pcol3 = st.columns(3)
            
            with pcol1:
                st.metric("C - P (LHS)", f"${parity_result['call_minus_put']:.4f}")
            
            with pcol2:
                st.metric("Se^(-qT) - Ke^(-rT) (RHS)", f"${parity_result['forward_minus_pv_strike']:.4f}")
            
            with pcol3:
                st.metric("Difference", f"${parity_result['difference']:.4f}")
            
            if parity_result['parity_holds']:
                st.success("✅ **Put-Call Parity Holds**")
            else:
                if parity_result['arbitrage_exists']:
                    st.error("🚨 **Arbitrage Opportunity Detected!**")
                    st.markdown("**Strategy:**")
                    for step in parity_result['strategy']:
                        st.markdown(f"- {step}")
                else:
                    st.warning("⚠️ **Minor Parity Deviation**")
            
            # Visual comparison
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=['Call - Put', 'Forward - PV(Strike)'],
                y=[parity_result['call_minus_put'], parity_result['forward_minus_pv_strike']],
                marker_color=['#667eea', '#f093fb'],
                text=[f"${parity_result['call_minus_put']:.4f}", 
                      f"${parity_result['forward_minus_pv_strike']:.4f}"],
                textposition='outside'
            ))
            
            fig.update_layout(
                title="Put-Call Parity Components",
                yaxis_title="Value ($)",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748')
            )
            
            st.plotly_chart(fig, use_container_width=True)
        
        # Implied volatility calculator
        st.markdown("---")
        st.markdown("### 🔍 Implied Volatility Calculator")
        
        iv_col1, iv_col2 = st.columns([1, 2])
        
        with iv_col1:
            iv_market_price = st.number_input(
                "Market Option Price",
                value=bsm_result.price * 1.1,
                step=0.1,
                format="%.4f"
            )
            iv_type = st.selectbox("Option Type for IV", ["Call", "Put"], key="iv_type")
        
        with iv_col2:
            try:
                implied_vol = pricer.implied_volatility(
                    market_price=iv_market_price,
                    S=spot, K=strike, T=time_to_maturity, r=risk_free,
                    option_type=iv_type.lower(), q=dividend
                )
                
                if not np.isnan(implied_vol):
                    st.markdown(f"""
                    <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                                border-radius: 15px; padding: 30px; text-align: center;'>
                        <p style='color: rgba(255,255,255,0.8); margin: 0;'>Implied Volatility</p>
                        <p style='color: white; font-size: 48px; font-weight: bold; margin: 10px 0;'>
                            {implied_vol*100:.2f}%
                        </p>
                        <p style='color: rgba(255,255,255,0.6); margin: 0;'>
                            Input Vol: {volatility*100:.1f}% | Diff: {(implied_vol - volatility)*100:+.2f}%
                        </p>
                    </div>
                    """, unsafe_allow_html=True)
                else:
                    st.error("Could not compute implied volatility. Check if market price is reasonable.")
            except Exception as e:
                st.error(f"Error calculating IV: {str(e)}")


if __name__ == "__main__":
    main()

