"""
Global configuration settings for the derivative pricing application.
"""
from typing import Dict, List
from dataclasses import dataclass
from enum import Enum


class AssetType(Enum):
    """Types of underlying assets."""
    STOCK = "Stock"
    INDEX = "Stock Index"
    CURRENCY = "Currency"
    COMMODITY = "Commodity"
    BOND = "Bond"


class OptionType(Enum):
    """Option types."""
    CALL = "call"
    PUT = "put"


class ExerciseStyle(Enum):
    """Option exercise styles."""
    EUROPEAN = "European"
    AMERICAN = "American"


class DayCountConvention(Enum):
    """Day count conventions for swaps."""
    ACT_360 = "ACT/360"
    ACT_365 = "ACT/365"
    THIRTY_360 = "30/360"


class PaymentFrequency(Enum):
    """Payment frequency for swaps."""
    MONTHLY = 12
    QUARTERLY = 4
    SEMI_ANNUAL = 2
    ANNUAL = 1


class CompoundingType(Enum):
    """Compounding types."""
    CONTINUOUS = "Continuous"
    DISCRETE = "Discrete"


@dataclass
class AppConfig:
    """Application configuration."""
    APP_NAME: str = "Derivative Pricing Platform"
    APP_ICON: str = "📈"
    VERSION: str = "1.0.0"
    
    # Default values
    DEFAULT_RISK_FREE_RATE: float = 0.05
    DEFAULT_VOLATILITY: float = 0.20
    DEFAULT_SPOT_PRICE: float = 100.0
    DEFAULT_STRIKE_PRICE: float = 100.0
    DEFAULT_TIME_TO_MATURITY: float = 1.0
    DEFAULT_DIVIDEND_YIELD: float = 0.0
    DEFAULT_NOTIONAL: float = 1_000_000.0
    
    # Numerical settings
    BINOMIAL_STEPS_DEFAULT: int = 100
    BINOMIAL_STEPS_MAX: int = 500
    MONTE_CARLO_SIMULATIONS: int = 100_000
    
    # Visualization settings
    CHART_HEIGHT: int = 500
    SURFACE_RESOLUTION: int = 50
    
    # Color scheme
    COLORS: Dict[str, str] = None
    
    def __post_init__(self):
        if self.COLORS is None:
            self.COLORS = {
                'primary': '#667eea',
                'secondary': '#764ba2',
                'call': '#00d4aa',
                'put': '#ff6b6b',
                'profit': '#00d4aa',
                'loss': '#ff6b6b',
                'neutral': '#a0aec0',
                'background': '#1a1a2e',
                'surface': '#16213e',
                'text': '#edf2f7',
                'grid': '#2d3748',
            }


# Default configuration instance
config = AppConfig()


# Plotly theme settings
PLOTLY_TEMPLATE = {
    'layout': {
        'paper_bgcolor': 'rgba(0,0,0,0)',
        'plot_bgcolor': 'rgba(0,0,0,0)',
        'font': {'color': '#edf2f7', 'family': 'Inter, sans-serif'},
        'title': {'font': {'size': 20}},
        'xaxis': {
            'gridcolor': '#2d3748',
            'linecolor': '#4a5568',
            'zerolinecolor': '#4a5568',
        },
        'yaxis': {
            'gridcolor': '#2d3748',
            'linecolor': '#4a5568',
            'zerolinecolor': '#4a5568',
        },
        'colorway': ['#667eea', '#00d4aa', '#ff6b6b', '#ffd93d', '#6bcb77', '#c56cf0'],
    }
}


# Greek display names and descriptions
GREEKS_INFO: Dict[str, Dict[str, str]] = {
    'delta': {
        'symbol': 'Δ',
        'name': 'Delta',
        'description': 'Rate of change of option price with respect to underlying price',
        'interpretation': 'Number of shares needed to hedge 1 option'
    },
    'gamma': {
        'symbol': 'Γ',
        'name': 'Gamma',
        'description': 'Rate of change of delta with respect to underlying price',
        'interpretation': 'Measures convexity/curvature of option value'
    },
    'vega': {
        'symbol': 'ν',
        'name': 'Vega',
        'description': 'Rate of change of option price with respect to volatility',
        'interpretation': 'Dollar change per 1% change in volatility'
    },
    'theta': {
        'symbol': 'Θ',
        'name': 'Theta',
        'description': 'Rate of change of option price with respect to time',
        'interpretation': 'Daily time decay in dollar terms'
    },
    'rho': {
        'symbol': 'ρ',
        'name': 'Rho',
        'description': 'Rate of change of option price with respect to interest rate',
        'interpretation': 'Dollar change per 1% change in interest rate'
    }
}


# Strategy definitions
STRATEGY_DEFINITIONS: Dict[str, Dict] = {
    'covered_call': {
        'name': 'Covered Call',
        'legs': [('stock', 1), ('call', -1)],
        'description': 'Long stock + Short call. Income strategy with limited upside.'
    },
    'protective_put': {
        'name': 'Protective Put',
        'legs': [('stock', 1), ('put', 1)],
        'description': 'Long stock + Long put. Portfolio insurance strategy.'
    },
    'bull_call_spread': {
        'name': 'Bull Call Spread',
        'legs': [('call_low', 1), ('call_high', -1)],
        'description': 'Long lower strike call + Short higher strike call. Bullish with limited risk.'
    },
    'bear_put_spread': {
        'name': 'Bear Put Spread',
        'legs': [('put_high', 1), ('put_low', -1)],
        'description': 'Long higher strike put + Short lower strike put. Bearish with limited risk.'
    },
    'straddle': {
        'name': 'Straddle',
        'legs': [('call', 1), ('put', 1)],
        'description': 'Long call + Long put (same strike). Profit from large moves either direction.'
    },
    'strangle': {
        'name': 'Strangle',
        'legs': [('call_otm', 1), ('put_otm', 1)],
        'description': 'Long OTM call + Long OTM put. Cheaper than straddle, needs larger moves.'
    },
    'butterfly': {
        'name': 'Butterfly Spread',
        'legs': [('call_low', 1), ('call_mid', -2), ('call_high', 1)],
        'description': 'Long 1 low strike + Short 2 mid strike + Long 1 high strike. Profit from low volatility.'
    },
    'iron_condor': {
        'name': 'Iron Condor',
        'legs': [('put_low', 1), ('put_mid_low', -1), ('call_mid_high', -1), ('call_high', 1)],
        'description': 'Short strangle + Long further OTM strangle. Profit from range-bound market.'
    }
}

