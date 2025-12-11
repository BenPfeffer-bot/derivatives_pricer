"""
Forwards & Futures Pricing Page

Implements forward pricing using the cost-of-carry model
for various underlying assets.
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.forwards import ForwardPricer, AssetType
from visualizations.payoff_diagrams import PayoffDiagram

# Page config
st.set_page_config(
    page_title="Forwards & Futures | Derivative Pricer",
    page_icon="📊",
    layout="wide"
)

# Custom styling
st.markdown("""
<style>
    .stApp {
        background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    }
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
    }
    .metric-card {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 10px;
        padding: 20px;
        text-align: center;
    }
    .result-positive {
        color: #00d4aa;
        font-size: 24px;
        font-weight: bold;
    }
    .result-negative {
        color: #ff6b6b;
        font-size: 24px;
        font-weight: bold;
    }
</style>
""", unsafe_allow_html=True)


def main():
    st.title("📊 Forwards & Futures Pricing")
    st.markdown("### Cost of Carry Model for Forward Contract Valuation")
    
    # Initialize pricer
    theme = st.session_state.get('theme', 'dark')
    pricer = ForwardPricer(compounding='continuous')
    payoff_viz = PayoffDiagram(theme=theme)
    
    # Main tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "🎯 Forward Pricer", 
        "💱 Currency Forwards",
        "📈 Forward Curve",
        "⚖️ Arbitrage Checker"
    ])
    
    with tab1:
        st.markdown("---")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("### 📥 Input Parameters")
            
            # Asset type selection
            asset_type = st.selectbox(
                "Underlying Asset Type",
                ["Stock", "Stock Index", "Commodity", "Bond"],
                help="Select the type of underlying asset"
            )
            
            # Spot price
            spot = st.number_input(
                "Spot Price (S₀)",
                min_value=0.01,
                value=100.0,
                step=1.0,
                help="Current market price of the underlying asset"
            )
            
            # Risk-free rate
            risk_free = st.slider(
                "Risk-Free Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.1,
                help="Annualized risk-free interest rate"
            ) / 100
            
            # Time to maturity
            time_input = st.selectbox(
                "Time Input Method",
                ["Years", "Months", "Days"]
            )
            
            if time_input == "Years":
                time_to_maturity = st.number_input(
                    "Time to Maturity (years)",
                    min_value=0.01,
                    max_value=30.0,
                    value=1.0,
                    step=0.25
                )
            elif time_input == "Months":
                months = st.number_input(
                    "Time to Maturity (months)",
                    min_value=1,
                    max_value=360,
                    value=12
                )
                time_to_maturity = months / 12
            else:
                days = st.number_input(
                    "Time to Maturity (days)",
                    min_value=1,
                    max_value=10950,
                    value=365
                )
                time_to_maturity = days / 365
            
            # Dividend yield
            dividend_yield = st.slider(
                "Dividend Yield (%)",
                min_value=0.0,
                max_value=15.0,
                value=0.0,
                step=0.1,
                help="Continuous dividend yield (for stocks/indices)"
            ) / 100
            
            # Additional costs (for commodities)
            if asset_type == "Commodity":
                storage_cost = st.slider(
                    "Storage Cost (%)",
                    min_value=0.0,
                    max_value=10.0,
                    value=2.0,
                    step=0.1,
                    help="Annual storage cost as percentage of spot"
                ) / 100
                
                convenience_yield = st.slider(
                    "Convenience Yield (%)",
                    min_value=0.0,
                    max_value=15.0,
                    value=0.0,
                    step=0.1,
                    help="Benefit from holding physical commodity"
                ) / 100
            else:
                storage_cost = 0.0
                convenience_yield = 0.0
            
            # Position valuation
            st.markdown("---")
            st.markdown("### 📋 Position Valuation")
            
            has_position = st.checkbox("Value Existing Position")
            
            if has_position:
                delivery_price = st.number_input(
                    "Delivery Price (K)",
                    min_value=0.01,
                    value=spot,
                    step=1.0,
                    help="Original agreed delivery price"
                )
                position = st.radio(
                    "Position",
                    ["Long", "Short"],
                    horizontal=True
                )
        
        with col2:
            st.markdown("### 📊 Results")
            
            # Calculate forward price
            result = pricer.calculate_forward_price(
                spot_price=spot,
                risk_free_rate=risk_free,
                time_to_maturity=time_to_maturity,
                dividend_yield=dividend_yield,
                storage_cost=storage_cost,
                convenience_yield=convenience_yield
            )
            
            # Display results
            rcol1, rcol2, rcol3 = st.columns(3)
            
            with rcol1:
                st.metric(
                    "Forward Price",
                    f"${result.forward_price:.4f}",
                    delta=f"{result.basis:.2f} (Basis)",
                    help="Theoretical no-arbitrage forward price"
                )
            
            with rcol2:
                st.metric(
                    "Cost of Carry",
                    f"{result.cost_of_carry*100:.2f}%",
                    help="Net cost of carrying the asset"
                )
            
            with rcol3:
                st.metric(
                    "Basis (F - S)",
                    f"${result.basis:.4f}",
                    delta="Contango" if result.basis > 0 else "Backwardation",
                    delta_color="normal" if result.basis > 0 else "inverse"
                )
            
            # Position value if applicable
            if has_position:
                st.markdown("---")
                st.markdown("#### Position Value")
                
                position_value = pricer.value_forward_position(
                    current_forward_price=result.forward_price,
                    delivery_price=delivery_price,
                    risk_free_rate=risk_free,
                    time_to_maturity=time_to_maturity,
                    position=position.lower()
                )
                
                pv_col1, pv_col2 = st.columns(2)
                
                with pv_col1:
                    color = "result-positive" if position_value >= 0 else "result-negative"
                    st.markdown(f"""
                    <div class='metric-card'>
                        <p style='color: #a0aec0;'>Position Value</p>
                        <p class='{color}'>${position_value:,.4f}</p>
                    </div>
                    """, unsafe_allow_html=True)
                
                with pv_col2:
                    st.markdown(f"""
                    <div class='metric-card'>
                        <p style='color: #a0aec0;'>P&L vs Entry</p>
                        <p class='{color}'>{'+' if position_value >= 0 else ''}{position_value/spot*100:.2f}%</p>
                    </div>
                    """, unsafe_allow_html=True)
            
            # Payoff diagram
            st.markdown("---")
            st.markdown("#### Payoff at Maturity")
            
            fig = payoff_viz.create_forward_payoff(
                spot=spot,
                delivery_price=result.forward_price,
                position='long',
                title="Forward Contract Payoff"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Formula explanation
            with st.expander("📚 Formula Details"):
                st.markdown(f"""
                ### Forward Pricing Formula
                
                **Continuous Compounding:**
                
                $F = S_0 \\times e^{{(r - q + u - y) \\times T}}$
                
                **Your Calculation:**
                
                | Parameter | Symbol | Value |
                |-----------|--------|-------|
                | Spot Price | $S_0$ | ${spot:.4f} |
                | Risk-Free Rate | $r$ | {risk_free*100:.2f}% |
                | Dividend Yield | $q$ | {dividend_yield*100:.2f}% |
                | Storage Cost | $u$ | {storage_cost*100:.2f}% |
                | Convenience Yield | $y$ | {convenience_yield*100:.2f}% |
                | Time to Maturity | $T$ | {time_to_maturity:.4f} years |
                
                **Cost of Carry:** $c = r - q + u - y = {result.cost_of_carry*100:.4f}\\%$
                
                **Forward Price:** $F = {spot:.4f} \\times e^{{{result.cost_of_carry:.4f} \\times {time_to_maturity:.4f}}} = {result.forward_price:.4f}$
                """)
    
    with tab2:
        st.markdown("---")
        st.markdown("### 💱 Currency Forward Calculator")
        st.markdown("Using Interest Rate Parity: $F = S_0 \\times e^{(r_d - r_f) \\times T}$")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Input Parameters")
            
            fx_spot = st.number_input(
                "Spot Exchange Rate",
                min_value=0.0001,
                value=1.10,
                step=0.0001,
                format="%.4f",
                help="Current exchange rate (domestic per foreign)"
            )
            
            domestic_rate = st.slider(
                "Domestic Interest Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.1
            ) / 100
            
            foreign_rate = st.slider(
                "Foreign Interest Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=3.0,
                step=0.1
            ) / 100
            
            fx_time = st.number_input(
                "Time to Maturity (years)",
                min_value=0.01,
                max_value=10.0,
                value=1.0,
                step=0.25
            )
        
        with col2:
            # Calculate
            fx_result = pricer.calculate_currency_forward(
                spot_rate=fx_spot,
                domestic_rate=domestic_rate,
                foreign_rate=foreign_rate,
                time_to_maturity=fx_time
            )
            
            st.markdown("#### Results")
            
            rcol1, rcol2, rcol3 = st.columns(3)
            
            with rcol1:
                st.metric(
                    "Forward Rate",
                    f"{fx_result.forward_price:.6f}",
                    delta=f"{fx_result.basis:.6f}"
                )
            
            with rcol2:
                rate_diff = domestic_rate - foreign_rate
                st.metric(
                    "Rate Differential",
                    f"{rate_diff*100:.2f}%",
                    help="Domestic rate - Foreign rate"
                )
            
            with rcol3:
                forward_premium = (fx_result.forward_price - fx_spot) / fx_spot * 100
                st.metric(
                    "Forward Premium",
                    f"{forward_premium:.2f}%",
                    delta="Premium" if forward_premium > 0 else "Discount"
                )
            
            # Forward curve
            st.markdown("---")
            st.markdown("#### Forward Curve")
            
            maturities = np.array([0.25, 0.5, 0.75, 1, 1.5, 2, 3, 5])
            forward_rates = []
            
            for T in maturities:
                res = pricer.calculate_currency_forward(fx_spot, domestic_rate, foreign_rate, T)
                forward_rates.append(res.forward_price)
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=maturities,
                y=forward_rates,
                mode='lines+markers',
                name='Forward Rate',
                line=dict(color='#667eea', width=3),
                marker=dict(size=8)
            ))
            
            fig.add_hline(
                y=fx_spot,
                line_dash="dash",
                line_color="#ffd93d",
                annotation_text=f"Spot: {fx_spot:.4f}"
            )
            
            fig.update_layout(
                title="Currency Forward Curve",
                xaxis_title="Time to Maturity (years)",
                yaxis_title="Forward Rate",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748')
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab3:
        st.markdown("---")
        st.markdown("### 📈 Forward Curve Generator")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Parameters")
            
            curve_spot = st.number_input(
                "Spot Price",
                min_value=0.01,
                value=100.0,
                step=1.0,
                key="curve_spot"
            )
            
            curve_rate = st.slider(
                "Risk-Free Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                key="curve_rate"
            ) / 100
            
            curve_div = st.slider(
                "Dividend Yield (%)",
                min_value=0.0,
                max_value=15.0,
                value=2.0,
                key="curve_div"
            ) / 100
            
            curve_storage = st.slider(
                "Storage Cost (%)",
                min_value=0.0,
                max_value=10.0,
                value=0.0,
                key="curve_storage"
            ) / 100
            
            curve_conv = st.slider(
                "Convenience Yield (%)",
                min_value=0.0,
                max_value=15.0,
                value=0.0,
                key="curve_conv"
            ) / 100
            
            max_maturity = st.slider(
                "Maximum Maturity (years)",
                min_value=1,
                max_value=10,
                value=5
            )
        
        with col2:
            # Generate forward curve
            maturities = np.linspace(0.1, max_maturity, 50)
            _, forward_prices = pricer.generate_forward_curve(
                spot_price=curve_spot,
                risk_free_rate=curve_rate,
                maturities=list(maturities),
                dividend_yield=curve_div,
                storage_cost=curve_storage,
                convenience_yield=curve_conv
            )
            
            # Calculate basis
            basis = np.array(forward_prices) - curve_spot
            
            # Create subplot
            fig = make_subplots(
                rows=2, cols=1,
                subplot_titles=["Forward Curve", "Basis (F - S)"],
                vertical_spacing=0.15
            )
            
            # Forward curve
            fig.add_trace(go.Scatter(
                x=maturities,
                y=forward_prices,
                mode='lines',
                name='Forward Price',
                line=dict(color='#667eea', width=3)
            ), row=1, col=1)
            
            fig.add_hline(
                y=curve_spot,
                line_dash="dash",
                line_color="#ffd93d",
                row=1, col=1
            )
            
            # Basis
            fig.add_trace(go.Scatter(
                x=maturities,
                y=basis,
                mode='lines',
                name='Basis',
                fill='tozeroy',
                fillcolor='rgba(102, 126, 234, 0.3)',
                line=dict(color='#667eea', width=2)
            ), row=2, col=1)
            
            fig.add_hline(y=0, line_dash="dash", line_color="#4a5568", row=2, col=1)
            
            fig.update_layout(
                height=600,
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                showlegend=False
            )
            
            fig.update_xaxes(gridcolor='#2d3748', title_text='Time to Maturity (years)')
            fig.update_yaxes(gridcolor='#2d3748')
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Market structure interpretation
            cost_of_carry = curve_rate + curve_storage - curve_div - curve_conv
            
            if cost_of_carry > 0:
                st.success("📈 **Contango Market**: Forward prices increase with maturity")
            elif cost_of_carry < 0:
                st.warning("📉 **Backwardation**: Forward prices decrease with maturity")
            else:
                st.info("➡️ **Flat Curve**: Forward prices roughly equal spot")
    
    with tab4:
        st.markdown("---")
        st.markdown("### ⚖️ Arbitrage Opportunity Checker")
        st.markdown("Compare market forward price with theoretical price to identify arbitrage")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Market Data")
            
            arb_spot = st.number_input(
                "Spot Price",
                min_value=0.01,
                value=100.0,
                step=1.0,
                key="arb_spot"
            )
            
            arb_market_forward = st.number_input(
                "Market Forward Price",
                min_value=0.01,
                value=105.0,
                step=0.5,
                help="Observed forward price in the market"
            )
            
            arb_rate = st.slider(
                "Risk-Free Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                key="arb_rate"
            ) / 100
            
            arb_time = st.number_input(
                "Time to Maturity (years)",
                min_value=0.01,
                max_value=10.0,
                value=1.0,
                key="arb_time"
            )
            
            arb_div = st.slider(
                "Dividend Yield (%)",
                min_value=0.0,
                max_value=15.0,
                value=0.0,
                key="arb_div"
            ) / 100
            
            arb_transaction = st.slider(
                "Transaction Cost (%)",
                min_value=0.0,
                max_value=2.0,
                value=0.1,
                step=0.05,
                help="Round-trip transaction costs"
            ) / 100
        
        with col2:
            # Check for arbitrage
            arb_result = pricer.check_arbitrage(
                spot_price=arb_spot,
                forward_price=arb_market_forward,
                risk_free_rate=arb_rate,
                time_to_maturity=arb_time,
                dividend_yield=arb_div,
                transaction_cost=arb_transaction
            )
            
            st.markdown("#### Analysis Results")
            
            rcol1, rcol2, rcol3 = st.columns(3)
            
            with rcol1:
                st.metric(
                    "Theoretical Price",
                    f"${arb_result['theoretical_price']:.4f}"
                )
            
            with rcol2:
                st.metric(
                    "Market Price",
                    f"${arb_result['market_price']:.4f}"
                )
            
            with rcol3:
                st.metric(
                    "Mispricing",
                    f"${arb_result['mispricing']:.4f}",
                    delta=f"{arb_result['mispricing_pct']:.2f}%"
                )
            
            st.markdown("---")
            
            if arb_result['arbitrage_exists']:
                st.error(f"🚨 **Arbitrage Opportunity Detected!**")
                st.markdown(f"""
                **Type:** {arb_result['arbitrage_type']}
                
                **Estimated Profit:** ${arb_result['arbitrage_profit']:.4f} per unit
                
                **Strategy:**
                """)
                
                for step in arb_result['strategy']:
                    st.markdown(f"- {step}")
            else:
                st.success("✅ **No Arbitrage Opportunity**")
                st.markdown("""
                The market forward price is within the no-arbitrage bounds 
                after accounting for transaction costs.
                """)
            
            # Visual comparison
            fig = go.Figure()
            
            # Theoretical
            fig.add_trace(go.Bar(
                x=['Theoretical', 'Market'],
                y=[arb_result['theoretical_price'], arb_result['market_price']],
                marker_color=['#667eea', '#f093fb'],
                text=[f"${arb_result['theoretical_price']:.2f}", 
                      f"${arb_result['market_price']:.2f}"],
                textposition='outside'
            ))
            
            # Add no-arb bounds
            threshold = arb_spot * arb_transaction
            fig.add_hline(
                y=arb_result['theoretical_price'] + threshold,
                line_dash="dash",
                line_color="#00d4aa",
                annotation_text="Upper Bound"
            )
            fig.add_hline(
                y=arb_result['theoretical_price'] - threshold,
                line_dash="dash",
                line_color="#ff6b6b",
                annotation_text="Lower Bound"
            )
            
            fig.update_layout(
                title="Forward Price Comparison",
                yaxis_title="Price ($)",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748'),
                showlegend=False
            )
            
            st.plotly_chart(fig, use_container_width=True)


if __name__ == "__main__":
    main()

