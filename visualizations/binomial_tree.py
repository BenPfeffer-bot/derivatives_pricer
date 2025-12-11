"""
Binomial Tree Visualization.

Creates interactive visualizations of binomial option pricing trees.
"""
import numpy as np
import plotly.graph_objects as go
from typing import Dict, List, Optional, Tuple
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from models.options import OptionPricer


class BinomialTreeVisualizer:
    """
    Creates visualizations of binomial pricing trees.
    
    Shows:
    - Asset price evolution
    - Option values at each node
    - Optimal exercise decisions (for American options)
    """
    
    def __init__(self, theme: str = 'dark'):
        """
        Initialize the binomial tree visualizer.
        
        Args:
            theme: 'dark' or 'light' theme
        """
        self.theme = theme
        self.pricer = OptionPricer()
        self._setup_colors()
    
    def _setup_colors(self):
        """Set up color scheme."""
        if self.theme == 'dark':
            self.colors = {
                'background': 'rgba(0,0,0,0)',
                'node': '#667eea',
                'node_itm': '#00d4aa',
                'node_otm': '#ff6b6b',
                'edge': '#4a5568',
                'text': '#edf2f7',
                'exercise': '#ffd93d'
            }
        else:
            self.colors = {
                'background': 'white',
                'node': '#3182ce',
                'node_itm': '#38a169',
                'node_otm': '#e53e3e',
                'edge': '#a0aec0',
                'text': '#1a202c',
                'exercise': '#d69e2e'
            }
    
    def create_tree_visualization(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        N: int = 5,
        option_type: str = 'call',
        american: bool = False,
        show_values: bool = True
    ) -> go.Figure:
        """
        Create a visual representation of the binomial tree.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            N: Number of steps (recommended <= 8 for visibility)
            option_type: 'call' or 'put'
            american: Whether American style
            show_values: Whether to show option values
            
        Returns:
            Plotly Figure with tree visualization
        """
        # Limit N for visualization
        N = min(N, 10)
        
        # Calculate tree parameters
        dt = T / N
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        p = (np.exp(r * dt) - d) / (u - d)
        discount = np.exp(-r * dt)
        
        # Build price tree
        price_tree = np.zeros((N + 1, N + 1))
        for i in range(N + 1):
            for j in range(i + 1):
                price_tree[j, i] = S * (u ** (i - j)) * (d ** j)
        
        # Build option value tree
        value_tree = np.zeros((N + 1, N + 1))
        exercise_tree = np.zeros((N + 1, N + 1), dtype=bool)
        
        # Terminal values
        for j in range(N + 1):
            if option_type == 'call':
                value_tree[j, N] = max(price_tree[j, N] - K, 0)
            else:
                value_tree[j, N] = max(K - price_tree[j, N], 0)
        
        # Backward induction
        for i in range(N - 1, -1, -1):
            for j in range(i + 1):
                hold_value = discount * (p * value_tree[j, i + 1] + (1 - p) * value_tree[j + 1, i + 1])
                
                if american:
                    if option_type == 'call':
                        exercise_value = max(price_tree[j, i] - K, 0)
                    else:
                        exercise_value = max(K - price_tree[j, i], 0)
                    
                    if exercise_value > hold_value:
                        value_tree[j, i] = exercise_value
                        exercise_tree[j, i] = True
                    else:
                        value_tree[j, i] = hold_value
                else:
                    value_tree[j, i] = hold_value
        
        # Create figure
        fig = go.Figure()
        
        # Calculate node positions
        # x = time step, y = price level
        max_width = N + 1
        
        # Draw edges first (so they appear behind nodes)
        for i in range(N):
            for j in range(i + 1):
                x0 = i
                y0 = i - 2 * j  # Center the tree
                
                # Up edge
                x1 = i + 1
                y1_up = (i + 1) - 2 * j
                y1_down = (i + 1) - 2 * (j + 1)
                
                # Up edge
                fig.add_trace(go.Scatter(
                    x=[x0, x1],
                    y=[y0, y1_up],
                    mode='lines',
                    line=dict(color=self.colors['edge'], width=1),
                    showlegend=False,
                    hoverinfo='skip'
                ))
                
                # Down edge
                fig.add_trace(go.Scatter(
                    x=[x0, x1],
                    y=[y0, y1_down],
                    mode='lines',
                    line=dict(color=self.colors['edge'], width=1),
                    showlegend=False,
                    hoverinfo='skip'
                ))
        
        # Draw nodes
        for i in range(N + 1):
            for j in range(i + 1):
                x = i
                y = i - 2 * j
                
                price = price_tree[j, i]
                value = value_tree[j, i]
                
                # Determine node color based on moneyness
                if option_type == 'call':
                    itm = price > K
                else:
                    itm = price < K
                
                if exercise_tree[j, i]:
                    color = self.colors['exercise']
                    symbol = 'star'
                elif itm:
                    color = self.colors['node_itm']
                    symbol = 'circle'
                else:
                    color = self.colors['node_otm']
                    symbol = 'circle'
                
                # Create hover text
                hover_text = f"Step: {i}<br>"
                hover_text += f"Price: ${price:.2f}<br>"
                if show_values:
                    hover_text += f"Option Value: ${value:.2f}<br>"
                hover_text += f"{'ITM' if itm else 'OTM'}"
                if exercise_tree[j, i]:
                    hover_text += "<br><b>Early Exercise Optimal</b>"
                
                # Node marker
                fig.add_trace(go.Scatter(
                    x=[x],
                    y=[y],
                    mode='markers+text' if show_values else 'markers',
                    marker=dict(
                        size=30 - N,  # Smaller nodes for larger trees
                        color=color,
                        symbol=symbol,
                        line=dict(color='white', width=1)
                    ),
                    text=f"${price:.1f}<br>${value:.2f}" if show_values and N <= 6 else "",
                    textposition='top center',
                    textfont=dict(size=8, color=self.colors['text']),
                    hovertext=hover_text,
                    hoverinfo='text',
                    showlegend=False
                ))
        
        # Add legend items
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=10, color=self.colors['node_itm']),
            name='In-the-Money'
        ))
        fig.add_trace(go.Scatter(
            x=[None], y=[None],
            mode='markers',
            marker=dict(size=10, color=self.colors['node_otm']),
            name='Out-of-the-Money'
        ))
        if american:
            fig.add_trace(go.Scatter(
                x=[None], y=[None],
                mode='markers',
                marker=dict(size=10, color=self.colors['exercise'], symbol='star'),
                name='Early Exercise Optimal'
            ))
        
        # Add strike line annotation
        fig.add_annotation(
            x=N/2, y=N + 1,
            text=f"Strike: ${K:.2f} | Option Price: ${value_tree[0, 0]:.2f}",
            showarrow=False,
            font=dict(size=14, color=self.colors['text'])
        )
        
        # Update layout
        style = 'American' if american else 'European'
        fig.update_layout(
            title=dict(
                text=f'{style} {option_type.capitalize()} - Binomial Tree ({N} steps)',
                font=dict(size=18, color=self.colors['text'])
            ),
            xaxis=dict(
                title='Time Step',
                showgrid=False,
                zeroline=False,
                color=self.colors['text'],
                dtick=1
            ),
            yaxis=dict(
                title='Price Level',
                showgrid=False,
                zeroline=False,
                color=self.colors['text'],
                showticklabels=False
            ),
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            showlegend=True,
            legend=dict(
                bgcolor='rgba(0,0,0,0.3)',
                bordercolor=self.colors['edge']
            ),
            height=500 + N * 30,
            hovermode='closest'
        )
        
        return fig
    
    def create_convergence_plot(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        american: bool = False,
        max_steps: int = 200
    ) -> go.Figure:
        """
        Show how binomial tree price converges to BSM price.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            american: Whether American style
            max_steps: Maximum number of steps to compute
            
        Returns:
            Plotly Figure showing convergence
        """
        steps = list(range(5, max_steps + 1, 5))
        binomial_prices = []
        
        for N in steps:
            result = self.pricer.binomial_tree(
                S, K, T, r, sigma, N, option_type, american
            )
            binomial_prices.append(result.price)
        
        # Calculate BSM price for reference (European only)
        bsm_result = self.pricer.black_scholes(S, K, T, r, sigma, option_type)
        bsm_price = bsm_result.price
        
        fig = go.Figure()
        
        # Binomial prices
        fig.add_trace(go.Scatter(
            x=steps,
            y=binomial_prices,
            mode='lines+markers',
            name='Binomial Tree Price',
            line=dict(color=self.colors['node'], width=2),
            marker=dict(size=4)
        ))
        
        # BSM reference line
        fig.add_hline(
            y=bsm_price,
            line_dash="dash",
            line_color=self.colors['node_itm'],
            annotation_text=f"BSM Price: ${bsm_price:.4f}",
            annotation_position="right"
        )
        
        # Add error band
        final_price = binomial_prices[-1]
        error = abs(final_price - bsm_price)
        
        fig.add_annotation(
            x=max_steps * 0.7,
            y=bsm_price + (max(binomial_prices) - min(binomial_prices)) * 0.3,
            text=f"Final Error: ${error:.4f} ({error/bsm_price*100:.3f}%)",
            showarrow=False,
            font=dict(color=self.colors['text'])
        )
        
        style = 'American' if american else 'European'
        fig.update_layout(
            title=dict(
                text=f'Binomial Tree Convergence ({style} {option_type.capitalize()})',
                font=dict(color=self.colors['text'])
            ),
            xaxis_title='Number of Steps',
            yaxis_title='Option Price ($)',
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(gridcolor=self.colors['edge']),
            yaxis=dict(gridcolor=self.colors['edge']),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            height=400
        )
        
        return fig
    
    def create_early_exercise_analysis(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        option_type: str = 'put',
        N: int = 50
    ) -> go.Figure:
        """
        Analyze early exercise boundary for American options.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            option_type: 'call' or 'put'
            N: Number of time steps
            
        Returns:
            Plotly Figure showing early exercise boundary
        """
        dt = T / N
        u = np.exp(sigma * np.sqrt(dt))
        d = 1 / u
        p = (np.exp((r - q) * dt) - d) / (u - d)
        discount = np.exp(-r * dt)
        
        # Build trees
        price_tree = np.zeros((N + 1, N + 1))
        american_tree = np.zeros((N + 1, N + 1))
        european_tree = np.zeros((N + 1, N + 1))
        
        for i in range(N + 1):
            for j in range(i + 1):
                price_tree[j, i] = S * (u ** (i - j)) * (d ** j)
        
        # Terminal values
        for j in range(N + 1):
            if option_type == 'call':
                payoff = max(price_tree[j, N] - K, 0)
            else:
                payoff = max(K - price_tree[j, N], 0)
            american_tree[j, N] = payoff
            european_tree[j, N] = payoff
        
        # Track exercise boundary
        exercise_boundary = []
        
        # Backward induction
        for i in range(N - 1, -1, -1):
            exercise_prices = []
            for j in range(i + 1):
                hold_value = discount * (p * american_tree[j, i + 1] + (1 - p) * american_tree[j + 1, i + 1])
                european_tree[j, i] = discount * (p * european_tree[j, i + 1] + (1 - p) * european_tree[j + 1, i + 1])
                
                if option_type == 'call':
                    exercise_value = max(price_tree[j, i] - K, 0)
                else:
                    exercise_value = max(K - price_tree[j, i], 0)
                
                if exercise_value > hold_value:
                    american_tree[j, i] = exercise_value
                    exercise_prices.append(price_tree[j, i])
                else:
                    american_tree[j, i] = hold_value
            
            # Record critical price for this time step
            if exercise_prices:
                if option_type == 'put':
                    exercise_boundary.append((i * dt, max(exercise_prices)))
                else:
                    exercise_boundary.append((i * dt, min(exercise_prices)))
            else:
                exercise_boundary.append((i * dt, None))
        
        fig = go.Figure()
        
        # Plot exercise boundary
        times = [eb[0] for eb in exercise_boundary if eb[1] is not None]
        boundaries = [eb[1] for eb in exercise_boundary if eb[1] is not None]
        
        if boundaries:
            fig.add_trace(go.Scatter(
                x=times,
                y=boundaries,
                mode='lines+markers',
                name='Early Exercise Boundary',
                line=dict(color=self.colors['exercise'], width=3),
                fill='tozeroy' if option_type == 'put' else None,
                fillcolor=f"rgba({self._hex_to_rgb(self.colors['exercise'])}, 0.2)"
            ))
        
        # Add strike line
        fig.add_hline(
            y=K,
            line_dash="dash",
            line_color=self.colors['edge'],
            annotation_text=f"Strike: ${K:.2f}"
        )
        
        # Add current spot
        fig.add_hline(
            y=S,
            line_dash="dot",
            line_color=self.colors['node'],
            annotation_text=f"Spot: ${S:.2f}"
        )
        
        # Add early exercise premium info
        american_price = american_tree[0, 0]
        european_price = european_tree[0, 0]
        premium = american_price - european_price
        
        fig.add_annotation(
            x=T * 0.5,
            y=K * 1.1 if option_type == 'put' else K * 0.9,
            text=f"American Price: ${american_price:.4f}<br>" +
                 f"European Price: ${european_price:.4f}<br>" +
                 f"Early Exercise Premium: ${premium:.4f}",
            showarrow=False,
            font=dict(color=self.colors['text']),
            bgcolor='rgba(0,0,0,0.5)',
            bordercolor=self.colors['edge']
        )
        
        fig.update_layout(
            title=dict(
                text=f'American {option_type.capitalize()} Early Exercise Boundary',
                font=dict(color=self.colors['text'])
            ),
            xaxis_title='Time to Maturity (years)',
            yaxis_title='Critical Stock Price ($)',
            paper_bgcolor=self.colors['background'],
            plot_bgcolor=self.colors['background'],
            font=dict(color=self.colors['text']),
            xaxis=dict(gridcolor=self.colors['edge'], autorange='reversed'),
            yaxis=dict(gridcolor=self.colors['edge']),
            legend=dict(bgcolor='rgba(0,0,0,0.3)'),
            height=450
        )
        
        return fig
    
    def _hex_to_rgb(self, hex_color: str) -> str:
        """Convert hex color to RGB string."""
        hex_color = hex_color.lstrip('#')
        return ','.join(str(int(hex_color[i:i+2], 16)) for i in (0, 2, 4))

