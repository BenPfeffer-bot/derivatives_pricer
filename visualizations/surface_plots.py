"""
Surface Plot Visualizations.

Creates 3D surface plots for volatility surfaces, P&L surfaces,
and other multi-dimensional visualizations.
"""
import numpy as np
import plotly.graph_objects as go
from typing import Dict, List, Optional, Tuple
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.options import OptionPricer
from models.greeks import GreeksCalculator


class SurfacePlotter:
    """
    Creates 3D surface visualizations for derivatives.
    
    Supports:
    - Volatility surface
    - P&L surface
    - Greeks surfaces
    - Option value surface
    """
    
    def __init__(self, theme: str = 'dark'):
        """
        Initialize the surface plotter.
        
        Args:
            theme: 'dark' or 'light' theme
        """
        self.theme = theme
        self.pricer = OptionPricer()
        self.greeks_calc = GreeksCalculator()
        self._setup_colors()
    
    def _setup_colors(self):
        """Set up color scheme."""
        if self.theme == 'dark':
            self.colors = {
                'background': 'rgba(26, 26, 46, 1)',
                'grid': '#2d3748',
                'text': '#edf2f7',
                'colorscale': 'Viridis'
            }
        else:
            self.colors = {
                'background': 'white',
                'grid': '#e2e8f0',
                'text': '#1a202c',
                'colorscale': 'RdYlGn'
            }
    
    def plot_volatility_surface(
        self,
        strikes: List[float],
        maturities: List[float],
        implied_vols: np.ndarray,
        spot: float = None,
        title: str = "Implied Volatility Surface"
    ) -> go.Figure:
        """
        Plot a volatility surface.
        
        Args:
            strikes: List of strike prices
            maturities: List of time to maturities
            implied_vols: 2D array of implied volatilities [maturity x strike]
            spot: Current spot price (optional, for reference)
            title: Chart title
            
        Returns:
            Plotly Figure with 3D surface
        """
        K, T = np.meshgrid(strikes, maturities)
        
        fig = go.Figure(data=[go.Surface(
            x=K,
            y=T,
            z=implied_vols * 100,  # Convert to percentage
            colorscale=self.colors['colorscale'],
            colorbar=dict(
                title=dict(text='IV (%)', font=dict(color=self.colors['text'])),
                tickfont=dict(color=self.colors['text'])
            )
        )])
        
        # Add spot line if provided
        if spot is not None:
            # Add a vertical line at spot
            z_range = [np.min(implied_vols) * 100, np.max(implied_vols) * 100]
            fig.add_trace(go.Scatter3d(
                x=[spot] * len(maturities),
                y=maturities,
                z=[np.mean(z_range)] * len(maturities),
                mode='lines',
                line=dict(color='white', width=3),
                name='ATM'
            ))
        
        fig.update_layout(
            title=dict(text=title, font=dict(color=self.colors['text'])),
            scene=dict(
                xaxis=dict(
                    title='Strike Price',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                yaxis=dict(
                    title='Time to Maturity (years)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                zaxis=dict(
                    title='Implied Vol (%)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                bgcolor=self.colors['background']
            ),
            paper_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=600
        )
        
        return fig
    
    def plot_pnl_surface(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        position: str = 'long',
        premium: float = None,
        spot_range: Tuple[float, float] = None,
        time_range: Tuple[float, float] = None,
        resolution: int = 50
    ) -> go.Figure:
        """
        Plot P&L surface against spot and time.
        
        Args:
            S: Current spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            position: 'long' or 'short'
            premium: Option premium (calculated if None)
            spot_range: (min, max) for spot prices
            time_range: (min, max) for time to maturity
            resolution: Grid resolution
            
        Returns:
            Plotly Figure with 3D P&L surface
        """
        # Calculate premium if not provided
        if premium is None:
            result = self.pricer.black_scholes(S, K, T, r, sigma, option_type)
            premium = result.price
        
        # Set ranges
        if spot_range is None:
            spot_range = (S * 0.7, S * 1.3)
        if time_range is None:
            time_range = (0.01, T)
        
        spots = np.linspace(spot_range[0], spot_range[1], resolution)
        times = np.linspace(time_range[0], time_range[1], resolution)
        
        SPOTS, TIMES = np.meshgrid(spots, times)
        PNL = np.zeros_like(SPOTS)
        
        for i in range(resolution):
            for j in range(resolution):
                result = self.pricer.black_scholes(
                    SPOTS[i, j], K, TIMES[i, j], r, sigma, option_type
                )
                if position == 'long':
                    PNL[i, j] = result.price - premium
                else:
                    PNL[i, j] = premium - result.price
        
        # Create surface with custom colorscale for profit/loss
        colorscale = [
            [0, 'rgb(255,107,107)'],      # Red for loss
            [0.5, 'rgb(255,255,255)'],    # White at zero
            [1, 'rgb(0,212,170)']         # Green for profit
        ]
        
        # Normalize for colorscale
        max_abs = max(abs(np.min(PNL)), abs(np.max(PNL)))
        
        fig = go.Figure(data=[go.Surface(
            x=SPOTS,
            y=TIMES,
            z=PNL,
            colorscale=colorscale,
            cmin=-max_abs,
            cmax=max_abs,
            colorbar=dict(
                title=dict(text='P&L ($)', font=dict(color=self.colors['text'])),
                tickfont=dict(color=self.colors['text'])
            )
        )])
        
        # Add zero plane
        fig.add_trace(go.Surface(
            x=SPOTS,
            y=TIMES,
            z=np.zeros_like(SPOTS),
            colorscale=[[0, 'rgba(160,174,192,0.3)'], [1, 'rgba(160,174,192,0.3)']],
            showscale=False,
            name='Break-even'
        ))
        
        fig.update_layout(
            title=dict(
                text=f'{position.capitalize()} {option_type.capitalize()} P&L Surface',
                font=dict(color=self.colors['text'])
            ),
            scene=dict(
                xaxis=dict(
                    title='Spot Price ($)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                yaxis=dict(
                    title='Time to Maturity (years)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                zaxis=dict(
                    title='P&L ($)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                bgcolor=self.colors['background']
            ),
            paper_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=600
        )
        
        return fig
    
    def plot_greek_surface(
        self,
        greek_name: str,
        K: float,
        r: float,
        option_type: str = 'call',
        q: float = 0.0,
        spot_range: Tuple[float, float] = None,
        vol_range: Tuple[float, float] = (0.1, 0.6),
        T: float = 0.5,
        resolution: int = 40
    ) -> go.Figure:
        """
        Plot a Greek surface against spot and volatility.
        
        Args:
            greek_name: 'delta', 'gamma', 'vega', 'theta', or 'rho'
            K: Strike price
            r: Risk-free rate
            option_type: 'call' or 'put'
            q: Dividend yield
            spot_range: (min, max) for spot prices
            vol_range: (min, max) for volatility
            T: Time to maturity
            resolution: Grid resolution
            
        Returns:
            Plotly Figure
        """
        if spot_range is None:
            spot_range = (K * 0.6, K * 1.4)
        
        spots = np.linspace(spot_range[0], spot_range[1], resolution)
        vols = np.linspace(vol_range[0], vol_range[1], resolution)
        
        SPOTS, VOLS = np.meshgrid(spots, vols)
        VALUES = np.zeros_like(SPOTS)
        
        for i in range(resolution):
            for j in range(resolution):
                greeks = self.greeks_calc.calculate_all_greeks(
                    SPOTS[i, j], K, T, r, VOLS[i, j], option_type, q
                )
                VALUES[i, j] = getattr(greeks, greek_name)
        
        greek_symbols = {
            'delta': 'Δ', 'gamma': 'Γ', 'vega': 'ν', 
            'theta': 'Θ', 'rho': 'ρ'
        }
        
        fig = go.Figure(data=[go.Surface(
            x=SPOTS,
            y=VOLS * 100,
            z=VALUES,
            colorscale=self.colors['colorscale'],
            colorbar=dict(
                title=dict(text=greek_symbols.get(greek_name, greek_name), font=dict(color=self.colors['text'])),
                tickfont=dict(color=self.colors['text'])
            )
        )])
        
        fig.update_layout(
            title=dict(
                text=f'{greek_name.capitalize()} Surface ({option_type.capitalize()})',
                font=dict(color=self.colors['text'])
            ),
            scene=dict(
                xaxis=dict(
                    title='Spot Price ($)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                yaxis=dict(
                    title='Volatility (%)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                zaxis=dict(
                    title=greek_symbols.get(greek_name, greek_name),
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                bgcolor=self.colors['background']
            ),
            paper_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=600
        )
        
        return fig
    
    def plot_option_value_surface(
        self,
        K: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        spot_range: Tuple[float, float] = None,
        time_range: Tuple[float, float] = (0.01, 2.0),
        resolution: int = 50
    ) -> go.Figure:
        """
        Plot option value surface against spot and time.
        
        Args:
            K: Strike price
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            spot_range: (min, max) for spot prices
            time_range: (min, max) for time to maturity
            resolution: Grid resolution
            
        Returns:
            Plotly Figure
        """
        if spot_range is None:
            spot_range = (K * 0.5, K * 1.5)
        
        spots = np.linspace(spot_range[0], spot_range[1], resolution)
        times = np.linspace(time_range[0], time_range[1], resolution)
        
        SPOTS, TIMES = np.meshgrid(spots, times)
        VALUES = np.zeros_like(SPOTS)
        
        for i in range(resolution):
            for j in range(resolution):
                result = self.pricer.black_scholes(
                    SPOTS[i, j], K, TIMES[i, j], r, sigma, option_type, q
                )
                VALUES[i, j] = result.price
        
        fig = go.Figure(data=[go.Surface(
            x=SPOTS,
            y=TIMES,
            z=VALUES,
            colorscale=self.colors['colorscale'],
            colorbar=dict(
                title=dict(text='Option Value ($)', font=dict(color=self.colors['text'])),
                tickfont=dict(color=self.colors['text'])
            )
        )])
        
        # Add intrinsic value surface for reference
        if option_type == 'call':
            INTRINSIC = np.maximum(SPOTS - K, 0)
        else:
            INTRINSIC = np.maximum(K - SPOTS, 0)
        
        fig.add_trace(go.Surface(
            x=SPOTS,
            y=TIMES,
            z=INTRINSIC,
            colorscale=[[0, 'rgba(255,255,255,0.2)'], [1, 'rgba(255,255,255,0.2)']],
            showscale=False,
            name='Intrinsic Value',
            opacity=0.5
        ))
        
        fig.update_layout(
            title=dict(
                text=f'{option_type.capitalize()} Option Value Surface',
                font=dict(color=self.colors['text'])
            ),
            scene=dict(
                xaxis=dict(
                    title='Spot Price ($)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                yaxis=dict(
                    title='Time to Maturity (years)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                zaxis=dict(
                    title='Option Value ($)',
                    backgroundcolor=self.colors['background'],
                    gridcolor=self.colors['grid'],
                    color=self.colors['text']
                ),
                bgcolor=self.colors['background']
            ),
            paper_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=600
        )
        
        return fig
    
    def create_sample_vol_surface(
        self,
        spot: float = 100,
        base_vol: float = 0.20,
        skew: float = -0.1,
        term_structure: float = 0.02
    ) -> Tuple[List[float], List[float], np.ndarray]:
        """
        Create a sample volatility surface for demonstration.
        
        Args:
            spot: Spot price
            base_vol: Base volatility level
            skew: Volatility skew (negative = put skew)
            term_structure: Term structure slope
            
        Returns:
            Tuple of (strikes, maturities, implied_vols)
        """
        strikes = np.linspace(spot * 0.7, spot * 1.3, 15)
        maturities = np.array([0.083, 0.25, 0.5, 0.75, 1.0, 1.5, 2.0])
        
        implied_vols = np.zeros((len(maturities), len(strikes)))
        
        for i, T in enumerate(maturities):
            for j, K in enumerate(strikes):
                # Moneyness
                m = np.log(K / spot)
                
                # Simple parametric model
                # Vol = base + skew * moneyness + term * sqrt(T)
                vol = base_vol + skew * m + term_structure * np.sqrt(T)
                
                # Add smile effect (convexity)
                vol += 0.05 * m**2
                
                implied_vols[i, j] = max(0.05, vol)
        
        return list(strikes), list(maturities), implied_vols

