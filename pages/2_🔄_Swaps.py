"""
Interest Rate Swaps Pricing Page

Implements swap valuation using bond portfolio and FRA methods.
"""
import streamlit as st
import numpy as np
import pandas as pd
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from models.swaps import SwapPricer, PaymentFrequency, DayCountConvention
from utils.yield_curve import YieldCurveBuilder, InterpolationMethod

# Page config
st.set_page_config(
    page_title="Interest Rate Swaps | Derivative Pricer",
    page_icon="🔄",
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
</style>
""", unsafe_allow_html=True)


def main():
    st.title("🔄 Interest Rate Swaps")
    st.markdown("### Swap Valuation using Bond Portfolio & FRA Methods")
    
    # Initialize
    pricer = SwapPricer()
    curve_builder = YieldCurveBuilder()
    
    # Tabs
    tab1, tab2, tab3, tab4 = st.tabs([
        "📊 Swap Pricer",
        "📈 Yield Curve",
        "🧮 Par Rate Calculator",
        "🤝 Comparative Advantage"
    ])
    
    with tab1:
        st.markdown("---")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("### 📥 Swap Parameters")
            
            # Notional
            notional = st.number_input(
                "Notional Principal ($)",
                min_value=1000.0,
                value=10_000_000.0,
                step=100000.0,
                format="%.0f",
                help="The notional amount of the swap"
            )
            
            # Fixed rate
            fixed_rate = st.slider(
                "Fixed Swap Rate (%)",
                min_value=0.0,
                max_value=15.0,
                value=5.0,
                step=0.05
            ) / 100
            
            # Swap direction
            direction = st.radio(
                "Swap Direction",
                ["Payer (Pay Fixed)", "Receiver (Receive Fixed)"],
                help="Payer pays fixed, receives floating. Receiver does opposite."
            )
            is_payer = "Payer" in direction
            
            # Frequency
            freq_option = st.selectbox(
                "Payment Frequency",
                ["Semi-Annual", "Quarterly", "Annual"],
                index=0
            )
            
            freq_map = {
                "Semi-Annual": PaymentFrequency.SEMI_ANNUAL,
                "Quarterly": PaymentFrequency.QUARTERLY,
                "Annual": PaymentFrequency.ANNUAL
            }
            pricer.payment_frequency = freq_map[freq_option]
            
            # Day count
            day_count = st.selectbox(
                "Day Count Convention",
                ["ACT/360", "ACT/365", "30/360"],
                index=0
            )
            
            # Swap tenor
            tenor = st.slider(
                "Swap Tenor (years)",
                min_value=1,
                max_value=30,
                value=5
            )
            
            st.markdown("---")
            st.markdown("### 📉 Yield Curve Input")
            
            curve_type = st.selectbox(
                "Curve Shape",
                ["Normal (Upward)", "Flat", "Inverted", "Humped", "Custom"]
            )
            
            if curve_type == "Custom":
                st.markdown("#### Enter Zero Rates (%)")
                custom_rates = []
                periods = int(tenor * pricer.payment_frequency.value)
                
                cols = st.columns(min(periods, 5))
                for i in range(periods):
                    with cols[i % 5]:
                        rate = st.number_input(
                            f"T={((i+1)/pricer.payment_frequency.value):.2f}y",
                            min_value=0.0,
                            max_value=20.0,
                            value=4.0 + i * 0.1,
                            step=0.1,
                            key=f"rate_{i}"
                        )
                        custom_rates.append(rate / 100)
                
                zero_rates = custom_rates
            else:
                # Generate sample curve
                curve_map = {
                    "Normal (Upward)": "normal",
                    "Flat": "flat",
                    "Inverted": "inverted",
                    "Humped": "humped"
                }
                sample_curve = curve_builder.generate_sample_curve(curve_map[curve_type])
                
                # Interpolate for our specific maturities
                periods = int(tenor * pricer.payment_frequency.value)
                maturities = [(i + 1) / pricer.payment_frequency.value for i in range(periods)]
                
                zero_rates = []
                for t in maturities:
                    rate = curve_builder.interpolate_rate(sample_curve, t, 'zero')
                    zero_rates.append(rate)
        
        with col2:
            st.markdown("### 📊 Valuation Results")
            
            # Calculate maturities
            periods = int(tenor * pricer.payment_frequency.value)
            maturities = [(i + 1) / pricer.payment_frequency.value for i in range(periods)]
            
            # Price the swap
            result = pricer.price_swap_bond_method(
                notional=notional,
                fixed_rate=fixed_rate,
                zero_rates=zero_rates,
                maturities=maturities,
                is_payer=is_payer
            )
            
            # Display key metrics
            rcol1, rcol2, rcol3, rcol4 = st.columns(4)
            
            with rcol1:
                color = "#00d4aa" if result.swap_value >= 0 else "#ff6b6b"
                st.markdown(f"""
                <div style='background: rgba(45, 55, 72, 0.5); border-radius: 10px; padding: 15px; text-align: center;'>
                    <p style='color: #a0aec0; margin: 0;'>Swap Value</p>
                    <p style='color: {color}; font-size: 24px; font-weight: bold; margin: 5px 0;'>
                        ${result.swap_value:,.2f}
                    </p>
                </div>
                """, unsafe_allow_html=True)
            
            with rcol2:
                st.metric(
                    "Par Swap Rate",
                    f"{result.par_swap_rate*100:.4f}%",
                    delta=f"{(fixed_rate - result.par_swap_rate)*100:.2f} bps vs Par"
                )
            
            with rcol3:
                st.metric(
                    "Fixed Leg PV",
                    f"${result.fixed_leg_value:,.2f}"
                )
            
            with rcol4:
                st.metric(
                    "Floating Leg PV",
                    f"${result.floating_leg_value:,.2f}"
                )
            
            # DV01
            st.markdown("---")
            st.markdown("#### Risk Metrics")
            
            mcol1, mcol2 = st.columns(2)
            
            with mcol1:
                st.metric(
                    "DV01 (Per 1bp)",
                    f"${result.dv01:,.2f}",
                    help="Dollar change for 1 basis point parallel shift in rates"
                )
            
            with mcol2:
                duration_approx = abs(result.dv01) / (result.swap_value if result.swap_value != 0 else 1) * 10000
                st.metric(
                    "Approx. Duration",
                    f"{min(duration_approx, tenor):.2f} years"
                )
            
            # Cash flow schedule
            st.markdown("---")
            st.markdown("#### Cash Flow Schedule")
            
            cf_df = pd.DataFrame({
                'Period': range(1, periods + 1),
                'Maturity (years)': maturities,
                'Fixed CF ($)': [f"{cf:,.2f}" for cf in result.cash_flows_fixed],
                'Floating CF ($)': [f"{cf:,.2f}" for cf in result.cash_flows_floating],
                'Net CF (Payer)': [f"{(fl - fx):,.2f}" for fl, fx in zip(result.cash_flows_floating, result.cash_flows_fixed)]
            })
            
            st.dataframe(cf_df, use_container_width=True, hide_index=True)
            
            # Cash flow visualization
            st.markdown("---")
            st.markdown("#### Cash Flow Diagram")
            
            fig = go.Figure()
            
            # Fixed leg (down for payer)
            fixed_direction = -1 if is_payer else 1
            floating_direction = 1 if is_payer else -1
            
            fig.add_trace(go.Bar(
                x=maturities,
                y=[cf * fixed_direction / 1000 for cf in result.cash_flows_fixed[:-1]] + [result.cash_flows_fixed[-1] * fixed_direction / 1000],
                name='Fixed Leg',
                marker_color='#ff6b6b' if is_payer else '#00d4aa'
            ))
            
            fig.add_trace(go.Bar(
                x=maturities,
                y=[cf * floating_direction / 1000 for cf in result.cash_flows_floating[:-1]] + [result.cash_flows_floating[-1] * floating_direction / 1000],
                name='Floating Leg',
                marker_color='#00d4aa' if is_payer else '#ff6b6b'
            ))
            
            fig.update_layout(
                title="Swap Cash Flows (thousands)",
                xaxis_title="Time (years)",
                yaxis_title="Cash Flow ($000s)",
                barmode='relative',
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748'),
                legend=dict(bgcolor='rgba(0,0,0,0.3)')
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab2:
        st.markdown("---")
        st.markdown("### 📈 Yield Curve Construction")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Curve Builder")
            
            build_method = st.selectbox(
                "Build Method",
                ["From Zero Rates", "Bootstrap from Par Rates"]
            )
            
            st.markdown("#### Input Rates")
            
            input_maturities = [0.25, 0.5, 1, 2, 3, 5, 7, 10]
            input_rates = []
            
            for mat in input_maturities:
                rate = st.number_input(
                    f"{mat}Y Rate (%)",
                    min_value=0.0,
                    max_value=20.0,
                    value=4.0 + mat * 0.15,
                    step=0.05,
                    key=f"yc_rate_{mat}"
                )
                input_rates.append(rate / 100)
        
        with col2:
            # Build curve
            if build_method == "From Zero Rates":
                curve = curve_builder.build_from_zero_rates(input_maturities, input_rates)
            else:
                curve = curve_builder.build_from_par_rates(input_maturities, input_rates)
            
            st.markdown("#### Yield Curve Plot")
            
            fig = make_subplots(
                rows=2, cols=2,
                subplot_titles=["Zero Rates", "Forward Rates", "Discount Factors", "Par Rates"],
                vertical_spacing=0.15,
                horizontal_spacing=0.1
            )
            
            # Zero rates
            fig.add_trace(go.Scatter(
                x=curve.maturities, y=curve.zero_rates * 100,
                mode='lines+markers', name='Zero',
                line=dict(color='#667eea', width=2)
            ), row=1, col=1)
            
            # Forward rates
            fig.add_trace(go.Scatter(
                x=curve.maturities, y=curve.forward_rates * 100,
                mode='lines+markers', name='Forward',
                line=dict(color='#f093fb', width=2)
            ), row=1, col=2)
            
            # Discount factors
            fig.add_trace(go.Scatter(
                x=curve.maturities, y=curve.discount_factors,
                mode='lines+markers', name='DF',
                line=dict(color='#00d4aa', width=2)
            ), row=2, col=1)
            
            # Par rates
            fig.add_trace(go.Scatter(
                x=curve.maturities, y=curve.par_rates * 100,
                mode='lines+markers', name='Par',
                line=dict(color='#ffd93d', width=2)
            ), row=2, col=2)
            
            fig.update_layout(
                height=600,
                showlegend=False,
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7')
            )
            
            fig.update_xaxes(gridcolor='#2d3748', title_text='Maturity (years)')
            fig.update_yaxes(gridcolor='#2d3748')
            fig.update_yaxes(title_text='Rate (%)', row=1, col=1)
            fig.update_yaxes(title_text='Rate (%)', row=1, col=2)
            fig.update_yaxes(title_text='Discount Factor', row=2, col=1)
            fig.update_yaxes(title_text='Rate (%)', row=2, col=2)
            
            st.plotly_chart(fig, use_container_width=True)
            
            # Curve data table
            st.markdown("#### Curve Data")
            
            curve_df = pd.DataFrame({
                'Maturity': curve.maturities,
                'Zero Rate (%)': [f"{r*100:.4f}" for r in curve.zero_rates],
                'Forward Rate (%)': [f"{r*100:.4f}" for r in curve.forward_rates],
                'Discount Factor': [f"{df:.6f}" for df in curve.discount_factors],
                'Par Rate (%)': [f"{r*100:.4f}" for r in curve.par_rates]
            })
            
            st.dataframe(curve_df, use_container_width=True, hide_index=True)
    
    with tab3:
        st.markdown("---")
        st.markdown("### 🧮 Par Swap Rate Calculator")
        st.markdown("Calculate the fixed rate that makes the swap value equal to zero")
        
        col1, col2 = st.columns([1, 2])
        
        with col1:
            st.markdown("#### Parameters")
            
            par_tenor = st.slider(
                "Swap Tenor (years)",
                min_value=1,
                max_value=30,
                value=5,
                key="par_tenor"
            )
            
            par_freq = st.selectbox(
                "Payment Frequency",
                ["Semi-Annual", "Quarterly", "Annual"],
                key="par_freq"
            )
            
            par_freq_map = {
                "Semi-Annual": 2,
                "Quarterly": 4,
                "Annual": 1
            }
            freq_val = par_freq_map[par_freq]
            
            st.markdown("#### Curve Shape")
            
            base_rate = st.slider(
                "Base Rate (%)",
                min_value=0.0,
                max_value=10.0,
                value=4.0,
                step=0.1
            ) / 100
            
            slope = st.slider(
                "Curve Slope (bps/year)",
                min_value=-50,
                max_value=50,
                value=15
            ) / 10000
        
        with col2:
            # Generate curve and calculate par rates
            periods = int(par_tenor * freq_val)
            maturities = [(i + 1) / freq_val for i in range(periods)]
            
            # Simple linear zero curve
            zero_rates = [base_rate + slope * t for t in maturities]
            discount_factors = [np.exp(-r * t) for r, t in zip(zero_rates, maturities)]
            
            # Calculate par rate
            temp_pricer = SwapPricer()
            temp_pricer.payment_frequency = PaymentFrequency(freq_val)
            
            par_rate = temp_pricer.calculate_par_swap_rate(discount_factors, maturities)
            
            # Display result
            st.markdown("#### Par Swap Rate")
            
            st.markdown(f"""
            <div style='background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); 
                        border-radius: 15px; padding: 30px; text-align: center;'>
                <p style='color: rgba(255,255,255,0.8); font-size: 18px; margin: 0;'>{par_tenor}-Year Par Swap Rate</p>
                <p style='color: white; font-size: 48px; font-weight: bold; margin: 10px 0;'>
                    {par_rate*100:.4f}%
                </p>
                <p style='color: rgba(255,255,255,0.6); margin: 0;'>
                    Payment: {par_freq} | Day Count: ACT/360
                </p>
            </div>
            """, unsafe_allow_html=True)
            
            # Show par rates across tenors
            st.markdown("---")
            st.markdown("#### Par Rate Term Structure")
            
            tenors = [1, 2, 3, 5, 7, 10, 15, 20, 30]
            par_rates_curve = []
            
            for tenor in tenors:
                periods = int(tenor * freq_val)
                mats = [(i + 1) / freq_val for i in range(periods)]
                zrs = [base_rate + slope * t for t in mats]
                dfs = [np.exp(-r * t) for r, t in zip(zrs, mats)]
                pr = temp_pricer.calculate_par_swap_rate(dfs, mats)
                par_rates_curve.append(pr * 100)
            
            fig = go.Figure()
            
            fig.add_trace(go.Scatter(
                x=tenors,
                y=par_rates_curve,
                mode='lines+markers',
                name='Par Rate',
                line=dict(color='#667eea', width=3),
                marker=dict(size=10)
            ))
            
            fig.update_layout(
                title="Par Swap Rate Curve",
                xaxis_title="Tenor (years)",
                yaxis_title="Par Rate (%)",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748')
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    with tab4:
        st.markdown("---")
        st.markdown("### 🤝 Comparative Advantage Analysis")
        st.markdown("Calculate the total gain from a swap arrangement between two parties")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            st.markdown("#### Company A Borrowing Rates")
            
            a_fixed = st.number_input(
                "Fixed Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=5.0,
                step=0.1,
                key="a_fixed"
            )
            
            a_floating = st.number_input(
                "Floating Spread over SOFR (bps)",
                min_value=0,
                max_value=500,
                value=50,
                key="a_float"
            )
        
        with col2:
            st.markdown("#### Company B Borrowing Rates")
            
            b_fixed = st.number_input(
                "Fixed Rate (%)",
                min_value=0.0,
                max_value=20.0,
                value=6.5,
                step=0.1,
                key="b_fixed"
            )
            
            b_floating = st.number_input(
                "Floating Spread over SOFR (bps)",
                min_value=0,
                max_value=500,
                value=100,
                key="b_float"
            )
        
        # Calculate comparative advantage
        result = pricer.calculate_comparative_advantage(
            company_a_fixed=a_fixed / 100,
            company_a_floating_spread=a_floating / 10000,
            company_b_fixed=b_fixed / 100,
            company_b_floating_spread=b_floating / 10000
        )
        
        st.markdown("---")
        st.markdown("### Analysis Results")
        
        # Summary table
        summary_df = pd.DataFrame({
            'Metric': ['Fixed Rate', 'Floating Spread', 'Absolute Advantage'],
            'Company A': [f"{a_fixed:.2f}%", f"SOFR + {a_floating}bps", "Fixed" if a_fixed < b_fixed else "Floating"],
            'Company B': [f"{b_fixed:.2f}%", f"SOFR + {b_floating}bps", "Fixed" if b_fixed < a_fixed else "Floating"],
            'Difference': [f"{abs(a_fixed - b_fixed):.2f}%", f"{abs(a_floating - b_floating)}bps", ""]
        })
        
        st.dataframe(summary_df, use_container_width=True, hide_index=True)
        
        if result['swap_beneficial']:
            st.success(f"""
            ✅ **Swap is beneficial!**
            
            **Total Gain:** {result['total_gain']*100:.2f}% or {result['total_gain']*10000:.0f} basis points
            
            **Recommended Structure:**
            - Company {result['fixed_borrower']} should borrow at **fixed rate**
            - Company {result['floating_borrower']} should borrow at **floating rate**
            - Both can gain **{result['gain_per_party']*100:.2f}%** each (if split equally)
            """)
            
            # Visual representation
            fig = go.Figure()
            
            fig.add_trace(go.Bar(
                x=['Fixed Rate Diff', 'Floating Rate Diff', 'Total Gain'],
                y=[result['fixed_rate_diff']*100, result['floating_rate_diff']*100, result['total_gain']*100],
                marker_color=['#667eea', '#f093fb', '#00d4aa'],
                text=[f"{result['fixed_rate_diff']*100:.2f}%", 
                      f"{result['floating_rate_diff']*100:.2f}%",
                      f"{result['total_gain']*100:.2f}%"],
                textposition='outside'
            ))
            
            fig.update_layout(
                title="Comparative Advantage Analysis",
                yaxis_title="Rate Difference (%)",
                paper_bgcolor='rgba(0,0,0,0)',
                plot_bgcolor='rgba(0,0,0,0)',
                font=dict(color='#edf2f7'),
                xaxis=dict(gridcolor='#2d3748'),
                yaxis=dict(gridcolor='#2d3748')
            )
            
            st.plotly_chart(fig, use_container_width=True)
            
        else:
            st.warning("""
            ⚠️ **No comparative advantage exists**
            
            Both companies have the same relative advantage in both markets.
            A swap would not create value for either party.
            """)


if __name__ == "__main__":
    main()

