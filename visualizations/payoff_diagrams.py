"""
Payoff Diagram Visualizations.

Creates interactive payoff diagrams for options and strategies.
"""
import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from typing import Dict, List, Optional, Tuple


class PayoffDiagram:
    """
    Creates payoff diagrams for derivatives.
    
    Supports:
    - Single options (calls, puts)
    - Forwards/Futures
    - Multi-leg strategies
    - Combined P&L with current value
    """
    
    def __init__(self, theme: str = 'dark'):
        """
        Initialize the payoff diagram generator.
        
        Args:
            theme: 'dark' or 'light' theme
        """
        self.theme = theme
        self._setup_colors()
    
    def _setup_colors(self):
        """Set up color scheme based on theme."""
        if self.theme == 'dark':
            self.colors = {
                'background': 'rgba(0,0,0,0)',
                'grid': '#2d3748',
                'text': '#edf2f7',
                'profit': '#00d4aa',
                'loss': '#ff6b6b',
                'call': '#667eea',
                'put': '#f093fb',
                'stock': '#ffd93d',
                'zero_line': '#4a5568',
                'strike': '#a0aec0',
            }
        else:
            self.colors = {
                'background': 'white',
                'grid': '#e2e8f0',
                'text': '#1a202c',
                'profit': '#38a169',
                'loss': '#e53e3e',
                'call': '#3182ce',
                'put': '#d53f8c',
                'stock': '#d69e2e',
                'zero_line': '#a0aec0',
                'strike': '#718096',
            }
    
    def create_option_payoff(
        self,
        spot: float,
        strike: float,
        premium: float,
        option_type: str = 'call',
        position: str = 'long',
        current_value: Optional[np.ndarray] = None,
        spot_range: Optional[Tuple[float, float]] = None,
        title: str = None
    ) -> go.Figure:
        """
        Create a payoff diagram for a single option.
        
        Args:
            spot: Current spot price
            strike: Strike price
            premium: Option premium
            option_type: 'call' or 'put'
            position: 'long' or 'short'
            current_value: Array of current option values (optional)
            spot_range: (min, max) for x-axis (optional)
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        # Set spot range
        if spot_range is None:
            margin = max(spot * 0.3, strike * 0.3)
            spot_min = max(0, min(spot, strike) - margin)
            spot_max = max(spot, strike) + margin
        else:
            spot_min, spot_max = spot_range
        
        spots = np.linspace(spot_min, spot_max, 200)
        
        # Calculate payoff at expiration
        if option_type == 'call':
            intrinsic = np.maximum(spots - strike, 0)
        else:
            intrinsic = np.maximum(strike - spots, 0)
        
        if position == 'long':
            payoff = intrinsic - premium
        else:
            payoff = premium - intrinsic
        
        # Create figure
        fig = go.Figure()
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color=self.colors['zero_line'], line_width=1)
        
        # Add strike line
        fig.add_vline(x=strike, line_dash="dot", line_color=self.colors['strike'], 
                     annotation_text=f"Strike: ${strike:.2f}", annotation_position="top")
        
        # Add current spot line
        fig.add_vline(x=spot, line_dash="dash", line_color=self.colors['stock'],
                     annotation_text=f"Spot: ${spot:.2f}", annotation_position="bottom")
        
        # Fill profit/loss areas
        profit_mask = payoff >= 0
        loss_mask = payoff < 0
        
        fig.add_trace(go.Scatter(
            x=spots[profit_mask],
            y=payoff[profit_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['profit'])}, 0.3)",
            line=dict(color=self.colors['profit'], width=0),
            name='Profit',
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=spots[loss_mask],
            y=payoff[loss_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['loss'])}, 0.3)",
            line=dict(color=self.colors['loss'], width=0),
            name='Loss',
            showlegend=False
        ))
        
        # Add payoff line
        color = self.colors['call'] if option_type == 'call' else self.colors['put']
        fig.add_trace(go.Scatter(
            x=spots,
            y=payoff,
            mode='lines',
            name=f'{position.capitalize()} {option_type.capitalize()} Payoff',
            line=dict(color=color, width=3)
        ))
        
        # Add current value curve if provided
        if current_value is not None:
            if position == 'short':
                current_value = -current_value
            fig.add_trace(go.Scatter(
                x=spots,
                y=current_value - premium,
                mode='lines',
                name='Current P&L',
                line=dict(color=self.colors['stock'], width=2, dash='dot')
            ))
        
        # Calculate breakeven
        if option_type == 'call':
            breakeven = strike + premium if position == 'long' else strike + premium
        else:
            breakeven = strike - premium if position == 'long' else strike - premium
        
        # Add breakeven point
        if spot_min < breakeven < spot_max:
            fig.add_trace(go.Scatter(
                x=[breakeven],
                y=[0],
                mode='markers+text',
                name='Breakeven',
                marker=dict(color=self.colors['text'], size=12, symbol='diamond'),
                text=[f'BE: ${breakeven:.2f}'],
                textposition='top center',
                textfont=dict(color=self.colors['text'])
            ))
        
        # Update layout
        if title is None:
            title = f"{position.capitalize()} {option_type.capitalize()} Option Payoff"
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=20, color=self.colors['text'])),
            xaxis_title="Spot Price at Expiration ($)",
            yaxis_title="Profit/Loss ($)",
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(
                gridcolor=self.colors['grid'],
                zerolinecolor=self.colors['zero_line']
            ),
            yaxis=dict(
                gridcolor=self.colors['grid'],
                zerolinecolor=self.colors['zero_line']
            ),
            legend=dict(
                bgcolor='rgba(0,0,0,0.5)',
                bordercolor=self.colors['grid']
            ),
            hovermode='x unified'
        )
        
        return fig
    
    def create_forward_payoff(
        self,
        spot: float,
        delivery_price: float,
        position: str = 'long',
        spot_range: Optional[Tuple[float, float]] = None,
        title: str = None
    ) -> go.Figure:
        """
        Create a payoff diagram for a forward/future.
        
        Args:
            spot: Current spot price
            delivery_price: Forward delivery price
            position: 'long' or 'short'
            spot_range: (min, max) for x-axis
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        if spot_range is None:
            margin = max(spot * 0.3, delivery_price * 0.3)
            spot_min = max(0, min(spot, delivery_price) - margin)
            spot_max = max(spot, delivery_price) + margin
        else:
            spot_min, spot_max = spot_range
        
        spots = np.linspace(spot_min, spot_max, 200)
        
        # Calculate payoff
        if position == 'long':
            payoff = spots - delivery_price
        else:
            payoff = delivery_price - spots
        
        fig = go.Figure()
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color=self.colors['zero_line'])
        
        # Add delivery price line
        fig.add_vline(x=delivery_price, line_dash="dot", line_color=self.colors['strike'],
                     annotation_text=f"K: ${delivery_price:.2f}")
        
        # Fill areas
        profit_mask = payoff >= 0
        loss_mask = payoff < 0
        
        fig.add_trace(go.Scatter(
            x=spots[profit_mask], y=payoff[profit_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['profit'])}, 0.3)",
            line=dict(width=0),
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=spots[loss_mask], y=payoff[loss_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['loss'])}, 0.3)",
            line=dict(width=0),
            showlegend=False
        ))
        
        # Add payoff line
        fig.add_trace(go.Scatter(
            x=spots, y=payoff,
            mode='lines',
            name=f'{position.capitalize()} Forward',
            line=dict(color=self.colors['stock'], width=3)
        ))
        
        if title is None:
            title = f"{position.capitalize()} Forward Payoff"
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=20, color=self.colors['text'])),
            xaxis_title="Spot Price at Maturity ($)",
            yaxis_title="Profit/Loss ($)",
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(gridcolor=self.colors['grid']),
            yaxis=dict(gridcolor=self.colors['grid']),
            hovermode='x unified'
        )
        
        return fig
    
    def create_strategy_payoff(
        self,
        legs: List[Dict],
        spot: float,
        spot_range: Optional[Tuple[float, float]] = None,
        title: str = "Strategy Payoff"
    ) -> go.Figure:
        """
        Create a payoff diagram for a multi-leg strategy.
        
        Args:
            legs: List of leg dictionaries with keys:
                - type: 'call', 'put', 'stock'
                - strike: Strike price (for options)
                - premium: Premium (for options)
                - position: 'long' or 'short'
                - quantity: Number of contracts
            spot: Current spot price
            spot_range: (min, max) for x-axis
            title: Chart title
            
        Returns:
            Plotly Figure object
        """
        # Determine spot range
        strikes = [leg.get('strike', spot) for leg in legs if leg['type'] in ['call', 'put']]
        if spot_range is None:
            all_prices = strikes + [spot]
            min_price = min(all_prices)
            max_price = max(all_prices)
            margin = max(30, (max_price - min_price) * 0.5)
            spot_min = max(0, min_price - margin)
            spot_max = max_price + margin
        else:
            spot_min, spot_max = spot_range
        
        spots = np.linspace(spot_min, spot_max, 200)
        
        # Calculate combined payoff
        total_payoff = np.zeros_like(spots)
        
        fig = go.Figure()
        
        # Add individual leg payoffs
        for i, leg in enumerate(legs):
            leg_type = leg['type']
            position = leg.get('position', 'long')
            quantity = leg.get('quantity', 1)
            
            if leg_type == 'call':
                strike = leg['strike']
                premium = leg.get('premium', 0)
                intrinsic = np.maximum(spots - strike, 0)
                if position == 'long':
                    payoff = (intrinsic - premium) * quantity
                else:
                    payoff = (premium - intrinsic) * quantity
                color = self.colors['call']
                name = f"{'Long' if position == 'long' else 'Short'} Call K={strike}"
                
            elif leg_type == 'put':
                strike = leg['strike']
                premium = leg.get('premium', 0)
                intrinsic = np.maximum(strike - spots, 0)
                if position == 'long':
                    payoff = (intrinsic - premium) * quantity
                else:
                    payoff = (premium - intrinsic) * quantity
                color = self.colors['put']
                name = f"{'Long' if position == 'long' else 'Short'} Put K={strike}"
                
            elif leg_type == 'stock':
                cost = leg.get('cost', spot)
                if position == 'long':
                    payoff = (spots - cost) * quantity
                else:
                    payoff = (cost - spots) * quantity
                color = self.colors['stock']
                name = f"{'Long' if position == 'long' else 'Short'} Stock"
            
            else:
                continue
            
            total_payoff += payoff
            
            # Add leg trace (semi-transparent)
            fig.add_trace(go.Scatter(
                x=spots, y=payoff,
                mode='lines',
                name=name,
                line=dict(color=color, width=1, dash='dot'),
                opacity=0.5
            ))
        
        # Add zero line
        fig.add_hline(y=0, line_dash="dash", line_color=self.colors['zero_line'])
        
        # Add spot line
        fig.add_vline(x=spot, line_dash="dash", line_color=self.colors['stock'],
                     opacity=0.5, annotation_text=f"Spot: ${spot:.2f}")
        
        # Fill profit/loss areas for total
        profit_mask = total_payoff >= 0
        loss_mask = total_payoff < 0
        
        fig.add_trace(go.Scatter(
            x=spots[profit_mask], y=total_payoff[profit_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['profit'])}, 0.2)",
            line=dict(width=0),
            showlegend=False
        ))
        
        fig.add_trace(go.Scatter(
            x=spots[loss_mask], y=total_payoff[loss_mask],
            fill='tozeroy',
            fillcolor=f"rgba({self._hex_to_rgb(self.colors['loss'])}, 0.2)",
            line=dict(width=0),
            showlegend=False
        ))
        
        # Add total payoff line
        fig.add_trace(go.Scatter(
            x=spots, y=total_payoff,
            mode='lines',
            name='Total Strategy',
            line=dict(color='white' if self.theme == 'dark' else 'black', width=3)
        ))
        
        # Find and mark breakeven points
        breakevens = self._find_breakevens(spots, total_payoff)
        if breakevens:
            fig.add_trace(go.Scatter(
                x=breakevens,
                y=[0] * len(breakevens),
                mode='markers+text',
                name='Breakeven',
                marker=dict(color=self.colors['text'], size=10, symbol='diamond'),
                text=[f'${be:.2f}' for be in breakevens],
                textposition='top center',
                textfont=dict(color=self.colors['text'], size=10)
            ))
        
        fig.update_layout(
            title=dict(text=title, font=dict(size=20, color=self.colors['text'])),
            xaxis_title="Spot Price at Expiration ($)",
            yaxis_title="Profit/Loss ($)",
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(gridcolor=self.colors['grid']),
            yaxis=dict(gridcolor=self.colors['grid']),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            hovermode='x unified'
        )
        
        return fig
    
    def _find_breakevens(
        self,
        spots: np.ndarray,
        payoff: np.ndarray
    ) -> List[float]:
        """Find breakeven points where payoff crosses zero."""
        breakevens = []
        for i in range(len(payoff) - 1):
            if payoff[i] * payoff[i + 1] < 0:  # Sign change
                # Linear interpolation
                x = spots[i] - payoff[i] * (spots[i + 1] - spots[i]) / (payoff[i + 1] - payoff[i])
                breakevens.append(x)
        return breakevens
    
    def _hex_to_rgb(self, hex_color: str) -> str:
        """Convert hex color to RGB string."""
        hex_color = hex_color.lstrip('#')
        return ','.join(str(int(hex_color[i:i+2], 16)) for i in (0, 2, 4))

