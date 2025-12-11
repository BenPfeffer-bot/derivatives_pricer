"""
Option Pricing Engine.

Implements Black-Scholes-Merton (BSM) analytical pricing,
Binomial Tree (CRR) model, and Monte Carlo simulation.
"""
import numpy as np
from scipy.stats import norm
from scipy.optimize import brentq, newton
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class OptionType(Enum):
    """Option types."""
    CALL = "call"
    PUT = "put"


class ExerciseStyle(Enum):
    """Option exercise styles."""
    EUROPEAN = "european"
    AMERICAN = "american"


@dataclass
class OptionResult:
    """Result container for option pricing calculations."""
    price: float
    intrinsic_value: float
    time_value: float
    moneyness: str
    d1: float = None
    d2: float = None
    prob_itm: float = None


@dataclass
class BinomialTreeResult:
    """Result container for binomial tree pricing."""
    price: float
    delta: float
    gamma: float
    tree_prices: np.ndarray
    tree_values: np.ndarray


class OptionPricer:
    """
    Option pricing engine supporting multiple models.
    
    Models implemented:
    - Black-Scholes-Merton (analytical, European only)
    - Binomial Tree (Cox-Ross-Rubinstein, European and American)
    - Monte Carlo simulation (European)
    """
    
    def __init__(self):
        """Initialize the option pricer."""
        pass
    
    def black_scholes(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0
    ) -> OptionResult:
        """
        Calculate option price using Black-Scholes-Merton formula.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity (years)
            r: Risk-free rate (continuous)
            sigma: Volatility (annualized)
            option_type: 'call' or 'put'
            q: Dividend yield (continuous)
            
        Returns:
            OptionResult with price and related metrics
        """
        if T <= 0:
            # At expiration
            if option_type == 'call':
                intrinsic = max(S - K, 0)
            else:
                intrinsic = max(K - S, 0)
            return OptionResult(
                price=intrinsic,
                intrinsic_value=intrinsic,
                time_value=0,
                moneyness=self._get_moneyness(S, K, option_type)
            )
        
        # Calculate d1 and d2
        d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        # Calculate option price
        if option_type == 'call':
            price = S * np.exp(-q * T) * norm.cdf(d1) - K * np.exp(-r * T) * norm.cdf(d2)
            intrinsic = max(S - K, 0)
            prob_itm = norm.cdf(d2)  # Risk-neutral probability
        else:
            price = K * np.exp(-r * T) * norm.cdf(-d2) - S * np.exp(-q * T) * norm.cdf(-d1)
            intrinsic = max(K - S, 0)
            prob_itm = norm.cdf(-d2)
        
        time_value = price - intrinsic
        moneyness = self._get_moneyness(S, K, option_type)
        
        return OptionResult(
            price=price,
            intrinsic_value=intrinsic,
            time_value=time_value,
            moneyness=moneyness,
            d1=d1,
            d2=d2,
            prob_itm=prob_itm
        )
    
    def binomial_tree(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        N: int = 100,
        option_type: str = 'call',
        american: bool = False,
        q: float = 0.0,
        return_tree: bool = False
    ) -> BinomialTreeResult:
        """
        Calculate option price using Cox-Ross-Rubinstein binomial tree.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity (years)
            r: Risk-free rate
            sigma: Volatility
            N: Number of time steps
            option_type: 'call' or 'put'
            american: True for American style
            q: Dividend yield
            return_tree: Whether to return full price/value trees
            
        Returns:
            BinomialTreeResult with price, Greeks, and optionally trees
        """
        dt = T / N
        u = np.exp(sigma * np.sqrt(dt))  # Up factor
        d = 1 / u  # Down factor
        p = (np.exp((r - q) * dt) - d) / (u - d)  # Risk-neutral probability
        discount = np.exp(-r * dt)
        
        # Initialize asset price tree (only need to store final prices for efficiency)
        # For tree visualization, we build the full tree
        if return_tree:
            price_tree = np.zeros((N + 1, N + 1))
            value_tree = np.zeros((N + 1, N + 1))
            
            # Build price tree
            for i in range(N + 1):
                for j in range(i + 1):
                    price_tree[j, i] = S * (u ** (i - j)) * (d ** j)
        
        # Calculate terminal payoffs
        asset_prices = S * (u ** np.arange(N, -1, -1)) * (d ** np.arange(0, N + 1))
        
        if option_type == 'call':
            option_values = np.maximum(asset_prices - K, 0)
        else:
            option_values = np.maximum(K - asset_prices, 0)
        
        if return_tree:
            value_tree[:, N] = option_values
        
        # Backward induction
        for i in range(N - 1, -1, -1):
            # Asset prices at this step
            asset_prices = S * (u ** np.arange(i, -1, -1)) * (d ** np.arange(0, i + 1))
            
            # Option values from expected value
            option_values = discount * (p * option_values[:-1] + (1 - p) * option_values[1:])
            
            # Check for early exercise if American
            if american:
                if option_type == 'call':
                    exercise_values = np.maximum(asset_prices - K, 0)
                else:
                    exercise_values = np.maximum(K - asset_prices, 0)
                option_values = np.maximum(option_values, exercise_values)
            
            if return_tree:
                value_tree[:i+1, i] = option_values
        
        price = option_values[0]
        
        # Calculate Delta and Gamma from tree
        if N >= 2:
            # Delta: (V_u - V_d) / (S_u - S_d)
            S_u = S * u
            S_d = S * d
            
            # We need to recalculate values at step 1
            if return_tree:
                V_u = value_tree[0, 1]
                V_d = value_tree[1, 1]
            else:
                # Quick recalculation
                dt_temp = T / N
                option_values_temp = np.maximum(
                    S * (u ** np.arange(N, -1, -1)) * (d ** np.arange(0, N + 1)) - K, 0
                ) if option_type == 'call' else np.maximum(
                    K - S * (u ** np.arange(N, -1, -1)) * (d ** np.arange(0, N + 1)), 0
                )
                for j in range(N - 1, 0, -1):
                    option_values_temp = discount * (p * option_values_temp[:-1] + (1 - p) * option_values_temp[1:])
                V_u, V_d = option_values_temp[0], option_values_temp[1]
            
            delta = (V_u - V_d) / (S_u - S_d)
            
            # Gamma: ((V_uu - V_ud)/(S_uu - S_ud) - (V_ud - V_dd)/(S_ud - S_dd)) / (0.5*(S_uu - S_dd))
            # Simplified approximation
            gamma = 2 * (V_u + V_d - 2 * price) / ((S_u - S_d) ** 2)
        else:
            delta = 0
            gamma = 0
        
        if return_tree:
            return BinomialTreeResult(
                price=price,
                delta=delta,
                gamma=gamma,
                tree_prices=price_tree,
                tree_values=value_tree
            )
        else:
            return BinomialTreeResult(
                price=price,
                delta=delta,
                gamma=gamma,
                tree_prices=None,
                tree_values=None
            )
    
    def monte_carlo(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        n_simulations: int = 100000,
        seed: int = None
    ) -> Tuple[float, float]:
        """
        Price option using Monte Carlo simulation.
        
        Uses geometric Brownian motion:
        S_T = S_0 * exp((r - q - 0.5*σ²)*T + σ*√T*Z)
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            n_simulations: Number of simulations
            seed: Random seed for reproducibility
            
        Returns:
            Tuple of (price, standard_error)
        """
        if seed is not None:
            np.random.seed(seed)
        
        # Generate random paths
        Z = np.random.standard_normal(n_simulations)
        
        # Terminal stock prices
        ST = S * np.exp((r - q - 0.5 * sigma**2) * T + sigma * np.sqrt(T) * Z)
        
        # Calculate payoffs
        if option_type == 'call':
            payoffs = np.maximum(ST - K, 0)
        else:
            payoffs = np.maximum(K - ST, 0)
        
        # Discounted expected payoff
        price = np.exp(-r * T) * np.mean(payoffs)
        
        # Standard error
        std_error = np.exp(-r * T) * np.std(payoffs) / np.sqrt(n_simulations)
        
        return price, std_error
    
    def implied_volatility(
        self,
        market_price: float,
        S: float,
        K: float,
        T: float,
        r: float,
        option_type: str = 'call',
        q: float = 0.0,
        initial_guess: float = 0.2
    ) -> float:
        """
        Calculate implied volatility using Newton-Raphson method.
        
        Args:
            market_price: Observed market price
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            option_type: 'call' or 'put'
            q: Dividend yield
            initial_guess: Starting volatility guess
            
        Returns:
            Implied volatility
        """
        def objective(sigma):
            if sigma <= 0:
                return float('inf')
            result = self.black_scholes(S, K, T, r, sigma, option_type, q)
            return result.price - market_price
        
        def vega(sigma):
            if sigma <= 0:
                return 0.0001
            d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
            return S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T)
        
        try:
            # Try Newton-Raphson first
            iv = newton(objective, initial_guess, fprime=vega, maxiter=100, tol=1e-8)
            if iv > 0 and iv < 5:  # Sanity check
                return iv
        except:
            pass
        
        try:
            # Fall back to Brent's method
            iv = brentq(objective, 0.001, 5.0)
            return iv
        except:
            return np.nan
    
    def put_call_parity_check(
        self,
        call_price: float,
        put_price: float,
        S: float,
        K: float,
        T: float,
        r: float,
        q: float = 0.0
    ) -> Dict:
        """
        Check put-call parity and identify arbitrage opportunities.
        
        Put-Call Parity: C - P = S*e^(-qT) - K*e^(-rT)
        
        Args:
            call_price: Call option price
            put_price: Put option price
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            q: Dividend yield
            
        Returns:
            Dictionary with parity check results
        """
        lhs = call_price - put_price
        rhs = S * np.exp(-q * T) - K * np.exp(-r * T)
        
        difference = lhs - rhs
        
        result = {
            'call_minus_put': lhs,
            'forward_minus_pv_strike': rhs,
            'difference': difference,
            'parity_holds': abs(difference) < 0.01,
            'arbitrage_exists': False,
            'strategy': None
        }
        
        if difference > 0.01:
            # LHS > RHS: Call overpriced or Put underpriced
            result['arbitrage_exists'] = True
            result['strategy'] = [
                "Call is overpriced relative to put (or put is underpriced)",
                "1. Sell the call",
                "2. Buy the put",
                "3. Buy the stock",
                "4. Borrow K*e^(-rT)",
                f"Arbitrage profit: {difference:.4f}"
            ]
        elif difference < -0.01:
            # LHS < RHS: Put overpriced or Call underpriced
            result['arbitrage_exists'] = True
            result['strategy'] = [
                "Put is overpriced relative to call (or call is underpriced)",
                "1. Buy the call",
                "2. Sell the put",
                "3. Short the stock",
                "4. Lend K*e^(-rT)",
                f"Arbitrage profit: {-difference:.4f}"
            ]
        
        return result
    
    def calculate_payoff(
        self,
        spot_prices: np.ndarray,
        K: float,
        option_type: str = 'call',
        premium: float = 0.0,
        position: str = 'long'
    ) -> np.ndarray:
        """
        Calculate option payoff at expiration.
        
        Args:
            spot_prices: Array of possible spot prices
            K: Strike price
            option_type: 'call' or 'put'
            premium: Option premium paid/received
            position: 'long' or 'short'
            
        Returns:
            Array of payoffs
        """
        if option_type == 'call':
            intrinsic = np.maximum(spot_prices - K, 0)
        else:
            intrinsic = np.maximum(K - spot_prices, 0)
        
        if position == 'long':
            return intrinsic - premium
        else:
            return premium - intrinsic
    
    def _get_moneyness(self, S: float, K: float, option_type: str) -> str:
        """Determine option moneyness."""
        if option_type == 'call':
            if S > K * 1.02:
                return "ITM"
            elif S < K * 0.98:
                return "OTM"
            else:
                return "ATM"
        else:
            if S < K * 0.98:
                return "ITM"
            elif S > K * 1.02:
                return "OTM"
            else:
                return "ATM"

