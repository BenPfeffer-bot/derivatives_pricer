"""
Greeks Calculator for Options.

Implements analytical formulas for all major Greeks:
Delta, Gamma, Vega, Theta, Rho, and higher-order Greeks.
"""
import numpy as np
from scipy.stats import norm
from typing import Dict, Optional, Tuple
from dataclasses import dataclass


@dataclass
class GreeksResult:
    """Container for all Greeks."""
    delta: float
    gamma: float
    vega: float
    theta: float
    rho: float
    # Higher-order Greeks
    vanna: float = None  # d(delta)/d(vol) or d(vega)/d(spot)
    volga: float = None  # d(vega)/d(vol), also called vomma
    charm: float = None  # d(delta)/d(time)
    speed: float = None  # d(gamma)/d(spot)


class GreeksCalculator:
    """
    Calculator for option Greeks using Black-Scholes-Merton formulas.
    
    All Greeks are calculated analytically for European options.
    """
    
    def __init__(self):
        """Initialize the Greeks calculator."""
        pass
    
    def calculate_d1_d2(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0
    ) -> Tuple[float, float]:
        """
        Calculate d1 and d2 parameters.
        
        d₁ = [ln(S/K) + (r - q + σ²/2)T] / (σ√T)
        d₂ = d₁ - σ√T
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            
        Returns:
            Tuple of (d1, d2)
        """
        if T <= 0 or sigma <= 0:
            return 0, 0
        
        d1 = (np.log(S / K) + (r - q + 0.5 * sigma**2) * T) / (sigma * np.sqrt(T))
        d2 = d1 - sigma * np.sqrt(T)
        
        return d1, d2
    
    def calculate_all_greeks(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0
    ) -> GreeksResult:
        """
        Calculate all Greeks for an option.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity (years)
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            
        Returns:
            GreeksResult with all Greeks
        """
        d1, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        delta = self.delta(S, K, T, r, sigma, option_type, q, d1)
        gamma = self.gamma(S, K, T, r, sigma, q, d1)
        vega = self.vega(S, K, T, r, sigma, q, d1)
        theta = self.theta(S, K, T, r, sigma, option_type, q, d1, d2)
        rho = self.rho(S, K, T, r, sigma, option_type, q, d2)
        
        # Higher-order Greeks
        vanna = self.vanna(S, K, T, r, sigma, q, d1, d2)
        volga = self.volga(S, K, T, r, sigma, q, d1, d2)
        charm = self.charm(S, K, T, r, sigma, option_type, q, d1, d2)
        speed = self.speed(S, K, T, r, sigma, q, d1)
        
        return GreeksResult(
            delta=delta,
            gamma=gamma,
            vega=vega,
            theta=theta,
            rho=rho,
            vanna=vanna,
            volga=volga,
            charm=charm,
            speed=speed
        )
    
    def delta(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        d1: float = None
    ) -> float:
        """
        Calculate Delta: ∂V/∂S
        
        Delta measures the rate of change of option value
        with respect to changes in the underlying price.
        
        Call Delta: e^(-qT) × N(d₁)
        Put Delta: e^(-qT) × [N(d₁) - 1]
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            
        Returns:
            Delta value
        """
        if T <= 0:
            if option_type == 'call':
                return 1.0 if S > K else 0.0
            else:
                return -1.0 if S < K else 0.0
        
        if d1 is None:
            d1, _ = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        if option_type == 'call':
            return np.exp(-q * T) * norm.cdf(d1)
        else:
            return np.exp(-q * T) * (norm.cdf(d1) - 1)
    
    def gamma(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        d1: float = None
    ) -> float:
        """
        Calculate Gamma: ∂²V/∂S²
        
        Gamma measures the rate of change of delta with respect
        to the underlying price. Same for calls and puts.
        
        Gamma = e^(-qT) × n(d₁) / (S × σ × √T)
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            
        Returns:
            Gamma value
        """
        if T <= 0 or sigma <= 0:
            return 0.0
        
        if d1 is None:
            d1, _ = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        return np.exp(-q * T) * norm.pdf(d1) / (S * sigma * np.sqrt(T))
    
    def vega(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        d1: float = None
    ) -> float:
        """
        Calculate Vega: ∂V/∂σ
        
        Vega measures sensitivity to volatility.
        Same for calls and puts. Returned per 1% change in vol.
        
        Vega = S × e^(-qT) × n(d₁) × √T / 100
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            
        Returns:
            Vega value (per 1% vol change)
        """
        if T <= 0:
            return 0.0
        
        if d1 is None:
            d1, _ = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        return S * np.exp(-q * T) * norm.pdf(d1) * np.sqrt(T) / 100
    
    def theta(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        d1: float = None,
        d2: float = None
    ) -> float:
        """
        Calculate Theta: -∂V/∂T
        
        Theta measures time decay. Returned as daily decay.
        
        Call Theta = -[S×e^(-qT)×n(d₁)×σ/(2√T)] - r×K×e^(-rT)×N(d₂) + q×S×e^(-qT)×N(d₁)
        Put Theta = -[S×e^(-qT)×n(d₁)×σ/(2√T)] + r×K×e^(-rT)×N(-d₂) - q×S×e^(-qT)×N(-d₁)
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            d2: Pre-calculated d2 (optional)
            
        Returns:
            Theta value (daily)
        """
        if T <= 0:
            return 0.0
        
        if d1 is None or d2 is None:
            d1, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        # Common term
        term1 = -S * np.exp(-q * T) * norm.pdf(d1) * sigma / (2 * np.sqrt(T))
        
        if option_type == 'call':
            theta = (term1 
                    - r * K * np.exp(-r * T) * norm.cdf(d2) 
                    + q * S * np.exp(-q * T) * norm.cdf(d1))
        else:
            theta = (term1 
                    + r * K * np.exp(-r * T) * norm.cdf(-d2) 
                    - q * S * np.exp(-q * T) * norm.cdf(-d1))
        
        # Convert to daily theta
        return theta / 365
    
    def rho(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        d2: float = None
    ) -> float:
        """
        Calculate Rho: ∂V/∂r
        
        Rho measures sensitivity to interest rates.
        Returned per 1% rate change.
        
        Call Rho = K × T × e^(-rT) × N(d₂) / 100
        Put Rho = -K × T × e^(-rT) × N(-d₂) / 100
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            d2: Pre-calculated d2 (optional)
            
        Returns:
            Rho value (per 1% rate change)
        """
        if T <= 0:
            return 0.0
        
        if d2 is None:
            _, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        if option_type == 'call':
            return K * T * np.exp(-r * T) * norm.cdf(d2) / 100
        else:
            return -K * T * np.exp(-r * T) * norm.cdf(-d2) / 100
    
    def vanna(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        d1: float = None,
        d2: float = None
    ) -> float:
        """
        Calculate Vanna: ∂Delta/∂σ = ∂Vega/∂S
        
        Vanna = e^(-qT) × n(d₁) × d₂ / σ
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            d2: Pre-calculated d2 (optional)
            
        Returns:
            Vanna value
        """
        if T <= 0 or sigma <= 0:
            return 0.0
        
        if d1 is None or d2 is None:
            d1, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        return -np.exp(-q * T) * norm.pdf(d1) * d2 / sigma
    
    def volga(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        d1: float = None,
        d2: float = None
    ) -> float:
        """
        Calculate Volga (Vomma): ∂²V/∂σ² = ∂Vega/∂σ
        
        Volga = Vega × d₁ × d₂ / σ
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            d2: Pre-calculated d2 (optional)
            
        Returns:
            Volga value
        """
        if T <= 0 or sigma <= 0:
            return 0.0
        
        if d1 is None or d2 is None:
            d1, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        vega_val = self.vega(S, K, T, r, sigma, q, d1) * 100  # Undo per-percent scaling
        return vega_val * d1 * d2 / sigma
    
    def charm(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0,
        d1: float = None,
        d2: float = None
    ) -> float:
        """
        Calculate Charm: -∂Delta/∂T
        
        Charm measures the rate of change of delta over time.
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            d2: Pre-calculated d2 (optional)
            
        Returns:
            Charm value (daily)
        """
        if T <= 0 or sigma <= 0:
            return 0.0
        
        if d1 is None or d2 is None:
            d1, d2 = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        term1 = q * np.exp(-q * T) * norm.cdf(d1)
        term2 = np.exp(-q * T) * norm.pdf(d1) * (2 * (r - q) * T - d2 * sigma * np.sqrt(T)) / (2 * T * sigma * np.sqrt(T))
        
        if option_type == 'call':
            charm = term1 - term2
        else:
            charm = term1 - term2 + q * np.exp(-q * T)
        
        # Convert to daily
        return charm / 365
    
    def speed(
        self,
        S: float,
        K: float,
        T: float,
        r: float,
        sigma: float,
        q: float = 0.0,
        d1: float = None
    ) -> float:
        """
        Calculate Speed: ∂Gamma/∂S
        
        Speed = -Gamma × (1 + d₁/(σ√T)) / S
        
        Args:
            S: Spot price
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            q: Dividend yield
            d1: Pre-calculated d1 (optional)
            
        Returns:
            Speed value
        """
        if T <= 0 or sigma <= 0:
            return 0.0
        
        if d1 is None:
            d1, _ = self.calculate_d1_d2(S, K, T, r, sigma, q)
        
        gamma_val = self.gamma(S, K, T, r, sigma, q, d1)
        
        return -gamma_val * (1 + d1 / (sigma * np.sqrt(T))) / S
    
    def greeks_sensitivity(
        self,
        S_range: np.ndarray,
        K: float,
        T: float,
        r: float,
        sigma: float,
        option_type: str = 'call',
        q: float = 0.0
    ) -> Dict[str, np.ndarray]:
        """
        Calculate Greeks across a range of spot prices.
        
        Args:
            S_range: Array of spot prices
            K: Strike price
            T: Time to maturity
            r: Risk-free rate
            sigma: Volatility
            option_type: 'call' or 'put'
            q: Dividend yield
            
        Returns:
            Dictionary with Greek arrays
        """
        deltas = []
        gammas = []
        vegas = []
        thetas = []
        rhos = []
        
        for S in S_range:
            greeks = self.calculate_all_greeks(S, K, T, r, sigma, option_type, q)
            deltas.append(greeks.delta)
            gammas.append(greeks.gamma)
            vegas.append(greeks.vega)
            thetas.append(greeks.theta)
            rhos.append(greeks.rho)
        
        return {
            'spot': S_range,
            'delta': np.array(deltas),
            'gamma': np.array(gammas),
            'vega': np.array(vegas),
            'theta': np.array(thetas),
            'rho': np.array(rhos)
        }

