"""
Greeks Visualization Components.

Creates interactive charts for option Greeks sensitivity analysis.
"""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.greeks import GreeksCalculator


class GreeksPlotter:
    """
    Creates visualizations for option Greeks.
    
    Supports:
    - Greeks vs Spot price
    - Greeks vs Time to maturity
    - Greeks vs Volatility
    - Multi-Greek dashboard
    """
    
    def __init__(self, theme: str = 'dark'):
        """
        Initialize the Greeks plotter.
        
        Args:
            theme: 'dark' or 'light' theme
        """
        self.theme = theme
        self.calculator = GreeksCalculator()
        self._setup_colors()
    
    def _setup_colors(self):
        """Set up color scheme."""
        if self.theme == 'dark':
            self.colors = {
                'background': 'rgba(0,0,0,0)',
                'grid': '#2d3748',
                'text': '#edf2f7',
                'delta': '#667eea',
                'gamma': '#f093fb',
                'vega': '#00d4aa',
                'theta': '#ff6b6b',
                'rho': '#ffd93d',
                'call': '#667eea',
                'put': '#f093fb',
            }
        else:
            self.colors = {
                'background': 'white',
                'grid': '#e2e8f0',
                'text': '#1a202c',
                'delta': '#3182ce',
                'gamma': '#d53f8c',
                'vega': '#38a169',
                'theta': '#e53e3e',
                'rho': '#d69e2e',
                'call': '#3182ce',
                'put': '#d53f8c',
            }
    
    def plot_greeks_vs_spot(
        self,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        option_type: str = 'call',
        spot_range: Optional[Tuple[float, float]] = None,
        current_spot: float = None
    ) -> go.Figure:
        """
        Plot all Greeks against spot price.
        
        Args:
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            option_type: 'call' or 'put'
            spot_range: (min, max) for spot prices
            current_spot: Current spot price to highlight
            
        Returns:
            Plotly Figure with Greeks subplots
        """
        if spot_range is None:
            spot_range = (K * 0.6, K * 1.4)
        
        spots = np.linspace(spot_range[0], spot_range[1], 100)
        
        # Calculate Greeks for each spot
        deltas, gammas, vegas, thetas, rhos = [], [], [], [], []
        
        for S in spots:
            greeks = self.calculator.calculate_all_greeks(S, K, T, r, sigma, option_type, q)
            deltas.append(greeks.delta)
            gammas.append(greeks.gamma)
            vegas.append(greeks.vega)
            thetas.append(greeks.theta)
            rhos.append(greeks.rho)
        
        # Create subplots
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=['Delta (Δ)', 'Gamma (Γ)', 'Vega (ν)', 
                          'Theta (Θ)', 'Rho (ρ)', ''],
            vertical_spacing=0.12,
            horizontal_spacing=0.1
        )
        
        # Delta
        fig.add_trace(go.Scatter(
            x=spots, y=deltas, name='Delta',
            line=dict(color=self.colors['delta'], width=2)
        ), row=1, col=1)
        
        # Gamma
        fig.add_trace(go.Scatter(
            x=spots, y=gammas, name='Gamma',
            line=dict(color=self.colors['gamma'], width=2)
        ), row=1, col=2)
        
        # Vega
        fig.add_trace(go.Scatter(
            x=spots, y=vegas, name='Vega',
            line=dict(color=self.colors['vega'], width=2)
        ), row=2, col=1)
        
        # Theta
        fig.add_trace(go.Scatter(
            x=spots, y=thetas, name='Theta',
            line=dict(color=self.colors['theta'], width=2)
        ), row=2, col=2)
        
        # Rho
        fig.add_trace(go.Scatter(
            x=spots, y=rhos, name='Rho',
            line=dict(color=self.colors['rho'], width=2)
        ), row=3, col=1)
        
        # Add strike line to all subplots
        for row in range(1, 4):
            for col in range(1, 3):
                if row == 3 and col == 2:
                    continue
                fig.add_vline(x=K, line_dash="dot", line_color=self.colors['grid'],
                            row=row, col=col)
        
        # Add current spot line if provided
        if current_spot is not None:
            for row in range(1, 4):
                for col in range(1, 3):
                    if row == 3 and col == 2:
                        continue
                    fig.add_vline(x=current_spot, line_dash="dash", 
                                line_color=self.colors['text'], opacity=0.5,
                                row=row, col=col)
        
        fig.update_layout(
            title=f'{option_type.capitalize()} Option Greeks vs Spot Price',
            showlegend=False,
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=700
        )
        
        # Update all axes
        fig.update_xaxes(gridcolor=self.colors['grid'], title_text='Spot Price')
        fig.update_yaxes(gridcolor=self.colors['grid'])
        
        return fig
    
    def plot_greeks_vs_time(
        self,
        S: float,
        K: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        option_type: str = 'call',
        max_time: float = 1.0
    ) -> go.Figure:
        """
        Plot Greeks against time to maturity.
        
        Args:
            S: Spot price
            K: Strike price
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            option_type: 'call' or 'put'
            max_time: Maximum time to maturity
            
        Returns:
            Plotly Figure
        """
        times = np.linspace(0.01, max_time, 100)
        
        deltas, gammas, vegas, thetas, rhos = [], [], [], [], []
        
        for T in times:
            greeks = self.calculator.calculate_all_greeks(S, K, T, r, sigma, option_type, q)
            deltas.append(greeks.delta)
            gammas.append(greeks.gamma)
            vegas.append(greeks.vega)
            thetas.append(greeks.theta)
            rhos.append(greeks.rho)
        
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=['Delta (Δ)', 'Gamma (Γ)', 'Vega (ν)', 
                          'Theta (Θ)', 'Rho (ρ)', ''],
            vertical_spacing=0.12
        )
        
        fig.add_trace(go.Scatter(x=times, y=deltas, name='Delta',
            line=dict(color=self.colors['delta'], width=2)), row=1, col=1)
        fig.add_trace(go.Scatter(x=times, y=gammas, name='Gamma',
            line=dict(color=self.colors['gamma'], width=2)), row=1, col=2)
        fig.add_trace(go.Scatter(x=times, y=vegas, name='Vega',
            line=dict(color=self.colors['vega'], width=2)), row=2, col=1)
        fig.add_trace(go.Scatter(x=times, y=thetas, name='Theta',
            line=dict(color=self.colors['theta'], width=2)), row=2, col=2)
        fig.add_trace(go.Scatter(x=times, y=rhos, name='Rho',
            line=dict(color=self.colors['rho'], width=2)), row=3, col=1)
        
        fig.update_layout(
            title=f'{option_type.capitalize()} Option Greeks vs Time to Maturity',
            showlegend=False,
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=700
        )
        
        fig.update_xaxes(gridcolor=self.colors['grid'], title_text='Time to Maturity (years)')
        fig.update_yaxes(gridcolor=self.colors['grid'])
        
        return fig
    
    def plot_greeks_vs_volatility(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        q: float = 0.0,
        option_type: str = 'call',
        vol_range: Tuple[float, float] = (0.05, 0.80)
    ) -> go.Figure:
        """
        Plot Greeks against volatility.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            q: Dividend yield
            option_type: 'call' or 'put'
            vol_range: (min, max) volatility range
            
        Returns:
            Plotly Figure
        """
        vols = np.linspace(vol_range[0], vol_range[1], 100)
        
        deltas, gammas, vegas, thetas, rhos = [], [], [], [], []
        
        for sigma in vols:
            greeks = self.calculator.calculate_all_greeks(S, K, T, r, sigma, option_type, q)
            deltas.append(greeks.delta)
            gammas.append(greeks.gamma)
            vegas.append(greeks.vega)
            thetas.append(greeks.theta)
            rhos.append(greeks.rho)
        
        fig = make_subplots(
            rows=3, cols=2,
            subplot_titles=['Delta (Δ)', 'Gamma (Γ)', 'Vega (ν)', 
                          'Theta (Θ)', 'Rho (ρ)', ''],
            vertical_spacing=0.12
        )
        
        fig.add_trace(go.Scatter(x=vols*100, y=deltas, name='Delta',
            line=dict(color=self.colors['delta'], width=2)), row=1, col=1)
        fig.add_trace(go.Scatter(x=vols*100, y=gammas, name='Gamma',
            line=dict(color=self.colors['gamma'], width=2)), row=1, col=2)
        fig.add_trace(go.Scatter(x=vols*100, y=vegas, name='Vega',
            line=dict(color=self.colors['vega'], width=2)), row=2, col=1)
        fig.add_trace(go.Scatter(x=vols*100, y=thetas, name='Theta',
            line=dict(color=self.colors['theta'], width=2)), row=2, col=2)
        fig.add_trace(go.Scatter(x=vols*100, y=rhos, name='Rho',
            line=dict(color=self.colors['rho'], width=2)), row=3, col=1)
        
        fig.update_layout(
            title=f'{option_type.capitalize()} Option Greeks vs Volatility',
            showlegend=False,
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=700
        )
        
        fig.update_xaxes(gridcolor=self.colors['grid'], title_text='Volatility (%)')
        fig.update_yaxes(gridcolor=self.colors['grid'])
        
        return fig
    
    def plot_single_greek(
        self,
        greek_name: str,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        spot_range: Optional[Tuple[float, float]] = None,
        show_both_types: bool = True
    ) -> go.Figure:
        """
        Plot a single Greek for call and/or put.
        
        Args:
            greek_name: 'delta', 'gamma', 'vega', 'theta', or 'rho'
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            spot_range: (min, max) for spot prices
            show_both_types: If True, show both call and put
            
        Returns:
            Plotly Figure
        """
        if spot_range is None:
            spot_range = (K * 0.6, K * 1.4)
        
        spots = np.linspace(spot_range[0], spot_range[1], 100)
        
        fig = go.Figure()
        
        for option_type in (['call', 'put'] if show_both_types else ['call']):
            values = []
            for spot in spots:
                greeks = self.calculator.calculate_all_greeks(
                    spot, K, T, r, sigma, option_type, q
                )
                values.append(getattr(greeks, greek_name))
            
            color = self.colors['call'] if option_type == 'call' else self.colors['put']
            
            fig.add_trace(go.Scatter(
                x=spots, y=values,
                name=f'{option_type.capitalize()} {greek_name.capitalize()}',
                line=dict(color=color, width=2)
            ))
        
        # Add strike line
        fig.add_vline(x=K, line_dash="dot", line_color=self.colors['grid'],
                     annotation_text=f"Strike: ${K:.2f}")
        
        # Add current spot
        fig.add_vline(x=S, line_dash="dash", line_color=self.colors['text'],
                     opacity=0.5, annotation_text=f"Spot: ${S:.2f}")
        
        greek_symbols = {
            'delta': 'Δ', 'gamma': 'Γ', 'vega': 'ν', 
            'theta': 'Θ', 'rho': 'ρ'
        }
        
        fig.update_layout(
            title=f'{greek_name.capitalize()} ({greek_symbols.get(greek_name, "")}) vs Spot Price',
            xaxis_title='Spot Price ($)',
            yaxis_title=greek_name.capitalize(),
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(gridcolor=self.colors['grid']),
            yaxis=dict(gridcolor=self.colors['grid']),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            hovermode='x unified'
        )
        
        return fig
    
    def create_greeks_dashboard(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        option_type: str = 'call'
    ) -> go.Figure:
        """
        Create a comprehensive Greeks dashboard.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            option_type: 'call' or 'put'
            
        Returns:
            Plotly Figure with dashboard layout
        """
        # Calculate current Greeks
        greeks = self.calculator.calculate_all_greeks(S, K, T, r, sigma, option_type, q)
        
        # Create figure with indicator plots
        fig = make_subplots(
            rows=2, cols=3,
            specs=[
                [{"type": "indicator"}, {"type": "indicator"}, {"type": "indicator"}],
                [{"type": "indicator"}, {"type": "indicator"}, {"type": "scatter"}]
            ],
            subplot_titles=['Delta (Δ)', 'Gamma (Γ)', 'Vega (ν)', 
                          'Theta (Θ)', 'Rho (ρ)', 'Greeks Summary']
        )
        
        # Delta gauge
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=greeks.delta,
            gauge={
                'axis': {'range': [-1, 1]},
                'bar': {'color': self.colors['delta']},
                'bgcolor': self.colors['grid'],
                'steps': [
                    {'range': [-1, 0], 'color': 'rgba(255,107,107,0.3)'},
                    {'range': [0, 1], 'color': 'rgba(0,212,170,0.3)'}
                ]
            },
            number={'font': {'color': self.colors['text']}}
        ), row=1, col=1)
        
        # Gamma gauge
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=greeks.gamma,
            gauge={
                'axis': {'range': [0, 0.1]},
                'bar': {'color': self.colors['gamma']},
                'bgcolor': self.colors['grid']
            },
            number={'font': {'color': self.colors['text']}}
        ), row=1, col=2)
        
        # Vega gauge
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=greeks.vega,
            gauge={
                'axis': {'range': [0, 1]},
                'bar': {'color': self.colors['vega']},
                'bgcolor': self.colors['grid']
            },
            number={'font': {'color': self.colors['text']}}
        ), row=1, col=3)
        
        # Theta gauge
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=greeks.theta,
            gauge={
                'axis': {'range': [-0.2, 0.2]},
                'bar': {'color': self.colors['theta']},
                'bgcolor': self.colors['grid']
            },
            number={'font': {'color': self.colors['text']}}
        ), row=2, col=1)
        
        # Rho gauge
        fig.add_trace(go.Indicator(
            mode="gauge+number",
            value=greeks.rho,
            gauge={
                'axis': {'range': [-1, 1]},
                'bar': {'color': self.colors['rho']},
                'bgcolor': self.colors['grid']
            },
            number={'font': {'color': self.colors['text']}}
        ), row=2, col=2)
        
        # Summary bar chart
        greek_names = ['Delta', 'Gamma', 'Vega', 'Theta', 'Rho']
        greek_values = [greeks.delta, greeks.gamma * 100, greeks.vega, 
                       greeks.theta * 100, greeks.rho]
        greek_colors = [self.colors['delta'], self.colors['gamma'], 
                       self.colors['vega'], self.colors['theta'], self.colors['rho']]
        
        fig.add_trace(go.Bar(
            x=greek_names,
            y=greek_values,
            marker_color=greek_colors,
            showlegend=False
        ), row=2, col=3)
        
        fig.update_layout(
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            height=600,
            title=f'{option_type.capitalize()} Option Greeks Dashboard'
        )
        
        return fig

