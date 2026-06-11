"""
Derivative Pricing Platform - Main Entry Point

A comprehensive, production-grade derivative pricing application
for pricing Forwards/Futures, Swaps, and Options.
"""
import streamlit as st
import numpy as np
import pandas as pd
from datetime import datetime

# Page configuration
st.set_page_config(
    page_title="Derivative Pricing Platform",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
    menu_items={
        'Get Help': None,
        'Report a bug': None,
        'About': "### Derivative Pricing Platform\nA comprehensive tool for pricing derivatives."
    }
)

# Custom CSS for styling
st.markdown("""
<style>
    # /* Main background and text */
    # # .stApp {
    # #     background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    # # }
    
    /* Sidebar styling */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #1a1a2e 0%, #16213e 100%);
        border-right: 1px solid #2d3748;
    }
    
    /* Headers */
    h1, h2, h3 {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }
    
    /* Metric cards */
    [data-testid="metric-container"] {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 10px;
        padding: 15px;
        backdrop-filter: blur(10px);
    }
    
    /* Buttons */
    .stButton > button {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 8px;
        padding: 10px 25px;
        font-weight: 600;
        transition: transform 0.2s, box-shadow 0.2s;
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 5px 20px rgba(102, 126, 234, 0.4);
    }
    
    /* Input fields */
    .stNumberInput > div > div > input,
    .stSelectbox > div > div > div {
        background: rgba(45, 55, 72, 0.5);
        border: 1px solid #4a5568;
        border-radius: 8px;
        color: #edf2f7;
    }
    
    /* Tabs */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        background: rgba(45, 55, 72, 0.3);
        border-radius: 10px;
        padding: 5px;
    }
    
    .stTabs [data-baseweb="tab"] {
        background: transparent;
        border-radius: 8px;
        color: #a0aec0;
        padding: 10px 20px;
    }
    
    .stTabs [aria-selected="true"] {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        color: white;
    }
    
    /* Cards/Containers */
    .element-container {
        border-radius: 10px;
    }
    
    /* Expander */
    .streamlit-expanderHeader {
        background: rgba(45, 55, 72, 0.5);
        border-radius: 8px;
    }
    
    /* Success/Error messages */
    .stSuccess {
        background: rgba(0, 212, 170, 0.2);
        border-left: 4px solid #00d4aa;
    }
    
    .stError {
        background: rgba(255, 107, 107, 0.2);
        border-left: 4px solid #ff6b6b;
    }
    
    /* Footer */
    .footer {
        position: fixed;
        bottom: 0;
        width: 100%;
        text-align: center;
        padding: 10px;
        font-size: 12px;
        color: #718096;
        background: rgba(26, 26, 46, 0.9);
    }
    
    /* Plotly chart background fix */
    .js-plotly-plot .plotly .bg {
        fill: transparent !important;
    }
</style>
""", unsafe_allow_html=True)


def main():
    """Main application entry point."""
    
    # Sidebar
    with st.sidebar:
        st.markdown("## 📈 Navigation")
        st.markdown("---")
        
        # Navigation info
        st.markdown("""
        ### Available Modules
        
        **📊 Forwards & Futures**
        - Cost of carry model
        - Currency forwards
        - Arbitrage detection
        
        **🔄 Interest Rate Swaps**
        - Bond portfolio method
        - FRA pricing approach
        - Par swap rate calculator
        
        **🎯 Options Pricing**
        - Black-Scholes-Merton
        - Binomial Tree (CRR)
        - Greeks analysis
        
        **📐 Option Strategies**
        - Covered calls
        - Spreads & straddles
        - Iron condors
        
        **💼 Portfolio Analysis**
        - Combined positions
        - Aggregate Greeks
        - Risk metrics
        """)
        
        st.markdown("---")
        
        # Quick settings
        st.markdown("### ⚙️ Quick Settings")
        
        # Theme toggle (informational - actual theme is CSS-based)
        theme = st.selectbox(
            "Color Theme",
            ["Dark (Default)", "Light"],
            help="Visual theme for charts"
        )
        
        precision = st.selectbox(
            "Display Precision",
            [2, 3, 4, 5],
            index=1,
            help="Decimal places for results"
        )
        
        st.session_state['precision'] = precision
        st.session_state['theme'] = 'dark' if 'Dark' in theme else 'light'
        
        st.markdown("---")
        st.markdown("""
        <div style='text-align: center; color: #718096; font-size: 12px;'>
            <p>Made with ❤️ for Finance</p>
            <p>v1.0.0</p>
        </div>
        """, unsafe_allow_html=True)
    
    # Main content
    st.markdown("# 📈 Derivative Pricing Platform")
    st.markdown("### Comprehensive pricing tool for Forwards, Swaps, and Options")
    
    st.markdown("---")
    
    # Hero section with key metrics
    col1, col2, col3, col4 = st.columns(4)
    
    with col1:
        st.markdown("""
        <div style='text-align: center; padding: 20px; background: rgba(102, 126, 234, 0.2); border-radius: 15px; border: 1px solid #667eea;'>
            <h1 style='margin: 0; font-size: 48px;'>📊</h1>
            <h3 style='margin: 10px 0 5px 0;'>Forwards</h3>
            <p style='color: #a0aec0; margin: 0;'>Cost of Carry Model</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col2:
        st.markdown("""
        <div style='text-align: center; padding: 20px; background: rgba(240, 147, 251, 0.2); border-radius: 15px; border: 1px solid #f093fb;'>
            <h1 style='margin: 0; font-size: 48px;'>🔄</h1>
            <h3 style='margin: 10px 0 5px 0;'>Swaps</h3>
            <p style='color: #a0aec0; margin: 0;'>Interest Rate Swaps</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col3:
        st.markdown("""
        <div style='text-align: center; padding: 20px; background: rgba(0, 212, 170, 0.2); border-radius: 15px; border: 1px solid #00d4aa;'>
            <h1 style='margin: 0; font-size: 48px;'>🎯</h1>
            <h3 style='margin: 10px 0 5px 0;'>Options</h3>
            <p style='color: #a0aec0; margin: 0;'>BSM & Binomial</p>
        </div>
        """, unsafe_allow_html=True)
    
    with col4:
        st.markdown("""
        <div style='text-align: center; padding: 20px; background: rgba(255, 217, 61, 0.2); border-radius: 15px; border: 1px solid #ffd93d;'>
            <h1 style='margin: 0; font-size: 48px;'>📐</h1>
            <h3 style='margin: 10px 0 5px 0;'>Strategies</h3>
            <p style='color: #a0aec0; margin: 0;'>Multi-leg Analysis</p>
        </div>
        """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    # Quick Start Guide
    st.markdown("## 🚀 Quick Start")
    
    tab1, tab2, tab3 = st.tabs(["📖 Overview", "🔢 Key Formulas", "💡 Getting Started"])
    
    with tab1:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### What is this platform?
            
            This is a **comprehensive derivative pricing tool** that implements 
            industry-standard models for valuing financial derivatives:
            
            - **Forwards & Futures**: Price using the cost-of-carry model
            - **Interest Rate Swaps**: Value using bond portfolio or FRA methods
            - **Options**: Black-Scholes-Merton and Binomial Tree models
            - **Greeks**: Delta, Gamma, Vega, Theta, Rho sensitivities
            
            ### Use Cases
            
            ✅ Educational tool for learning derivatives pricing  
            ✅ Quick valuations and what-if analysis  
            ✅ Greeks sensitivity analysis  
            ✅ Strategy P&L visualization  
            """)
        
        with col2:
            st.markdown("""
            ### Features
            
            🎨 **Interactive Visualizations**
            - Payoff diagrams
            - Greeks charts
            - 3D volatility surfaces
            - Binomial tree displays
            
            📊 **Real-time Calculations**
            - Instant updates
            - Multiple pricing methods
            - Put-call parity checks
            
            🔧 **Comprehensive Inputs**
            - All standard parameters
            - Dividend yields
            - Multiple compounding types
            """)
    
    with tab2:
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("""
            ### Forward Pricing
            
            **Cost of Carry Model:**
            
            $F = S_0 \\times e^{(r - q + u - y) \\times T}$
            
            Where:
            - $S_0$ = Spot price
            - $r$ = Risk-free rate
            - $q$ = Dividend yield
            - $u$ = Storage cost
            - $y$ = Convenience yield
            - $T$ = Time to maturity
            
            ---
            
            ### Swap Valuation
            
            **Par Swap Rate:**
            
            $R = \\frac{1 - DF_n}{\\sum_{i=1}^{n} DF_i \\times \\tau_i}$
            
            **Forward Rate:**
            
            $(1 + r_1)(1 + f_{1,2}) = (1 + r_2)^2$
            """)
        
        with col2:
            st.markdown("""
            ### Black-Scholes-Merton
            
            **Call Option:**
            
            $C = S e^{-qT} N(d_1) - K e^{-rT} N(d_2)$
            
            **Put Option:**
            
            $P = K e^{-rT} N(-d_2) - S e^{-qT} N(-d_1)$
            
            Where:
            
            $d_1 = \\frac{\\ln(S/K) + (r - q + \\sigma^2/2)T}{\\sigma\\sqrt{T}}$
            
            $d_2 = d_1 - \\sigma\\sqrt{T}$
            
            ---
            
            ### Put-Call Parity
            
            $C - P = S e^{-qT} - K e^{-rT}$
            """)
    
    with tab3:
        st.markdown("""
        ### How to Use This Platform
        
        1. **Navigate** using the sidebar menu to select a pricing module
        2. **Enter** your parameters in the input forms
        3. **View** results in real-time with interactive charts
        4. **Analyze** sensitivities and run what-if scenarios
        
        ---
        
        #### Navigation Guide
        
        | Page | Description |
        |------|-------------|
        | 📊 Forwards & Futures | Price forwards using cost-of-carry model |
        | 🔄 Swaps | Interest rate swap valuation |
        | 🎯 Options | BSM and Binomial option pricing |
        | 📐 Strategies | Multi-leg option strategies |
        | 💼 Portfolio | Aggregate portfolio analysis |
        
        ---
        
        ⬅️ **Use the sidebar to navigate to a specific module**
        """)
    
    st.markdown("---")
    
    # Sample calculation showcase
    st.markdown("## 📊 Sample Calculation")
    
    with st.expander("🎯 Try a Quick Option Pricing Example", expanded=True):
        col1, col2, col3 = st.columns([1, 1, 1])
        
        with col1:
            st.markdown("#### Parameters")
            demo_spot = st.number_input("Spot Price ($)", value=100.0, step=1.0, key="demo_spot")
            demo_strike = st.number_input("Strike Price ($)", value=100.0, step=1.0, key="demo_strike")
            demo_time = st.number_input("Time to Maturity (years)", value=1.0, step=0.1, key="demo_time")
        
        with col2:
            st.markdown("#### More Parameters")
            demo_vol = st.slider("Volatility (%)", 5, 100, 20, key="demo_vol") / 100
            demo_rate = st.slider("Risk-Free Rate (%)", 0, 20, 5, key="demo_rate") / 100
            demo_type = st.selectbox("Option Type", ["Call", "Put"], key="demo_type")
        
        with col3:
            st.markdown("#### Results")
            
            # Quick BSM calculation
            from models.options import OptionPricer
            from models.greeks import GreeksCalculator
            
            pricer = OptionPricer()
            greeks_calc = GreeksCalculator()
            
            option_type = demo_type.lower()
            result = pricer.black_scholes(
                demo_spot, demo_strike, demo_time, 
                demo_rate, demo_vol, option_type
            )
            greeks = greeks_calc.calculate_all_greeks(
                demo_spot, demo_strike, demo_time,
                demo_rate, demo_vol, option_type
            )
            
            st.metric("Option Price", f"${result.price:.4f}")
            
            gcol1, gcol2 = st.columns(2)
            with gcol1:
                st.metric("Delta (Δ)", f"{greeks.delta:.4f}")
                st.metric("Gamma (Γ)", f"{greeks.gamma:.4f}")
            with gcol2:
                st.metric("Vega (ν)", f"{greeks.vega:.4f}")
                st.metric("Theta (Θ)", f"{greeks.theta:.4f}")
    
    # Footer
    st.markdown("---")
    st.markdown("""
    <div style='text-align: center; padding: 20px; color: #718096;'>
        <p><strong>Disclaimer:</strong> This application is for educational and analytical purposes only. 
        All pricing models assume idealized market conditions. Real trading decisions should use 
        validated production systems.</p>
        <p>© 2024 Derivative Pricing Platform</p>
    </div>
    """, unsafe_allow_html=True)


if __name__ == "__main__":
    main()

