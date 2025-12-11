"""
Forward and Futures Pricing Engine.

Implements the cost-of-carry model for pricing forwards and futures
on various underlying assets.
"""
import numpy as np
from typing import Dict, Optional, Tuple, List
from dataclasses import dataclass
from enum import Enum


class AssetType(Enum):
    """Types of underlying assets for forward contracts."""
    STOCK = "stock"
    INDEX = "index"
    CURRENCY = "currency"
    COMMODITY = "commodity"
    BOND = "bond"


@dataclass
class ForwardResult:
    """Result container for forward pricing calculations."""
    forward_price: float
    spot_price: float
    cost_of_carry: float
    time_to_maturity: float
    present_value: float
    basis: float  # F - S


class ForwardPricer:
    """
    Forward and Futures pricing engine using the cost-of-carry model.
    
    The no-arbitrage forward price is:
    - Continuous compounding: F = S₀ × e^(c × T)
    - Discrete compounding: F = S₀ × (1 + c)^T
    
    Where c = r + storage_cost - dividend_yield - convenience_yield
    """
    
    def __init__(self, compounding: str = 'continuous'):
        """
        Initialize the forward pricer.
        
        Args:
            compounding: 'continuous' or 'discrete'
        """
        self.compounding = compounding
    
    def calculate_forward_price(
        self,
        spot_price: float,
        risk_free_rate: float,
        time_to_maturity: float,
        dividend_yield: float = 0.0,
        storage_cost: float = 0.0,
        convenience_yield: float = 0.0,
        asset_type: AssetType = AssetType.STOCK
    ) -> ForwardResult:
        """
        Calculate the forward price using the cost-of-carry model.
        
        Args:
            spot_price: Current spot price (S₀)
            risk_free_rate: Annualized risk-free rate (r)
            time_to_maturity: Time to maturity in years (T)
            dividend_yield: Continuous dividend yield (q)
            storage_cost: Storage cost as annual rate (u)
            convenience_yield: Convenience yield (y)
            asset_type: Type of underlying asset
            
        Returns:
            ForwardResult with forward price and other metrics
        """
        # Calculate cost of carry
        cost_of_carry = risk_free_rate + storage_cost - dividend_yield - convenience_yield
        
        # Calculate forward price
        if self.compounding == 'continuous':
            forward_price = spot_price * np.exp(cost_of_carry * time_to_maturity)
        else:
            forward_price = spot_price * (1 + cost_of_carry) ** time_to_maturity
        
        # Calculate present value (for new contract, this equals forward price discounted)
        if self.compounding == 'continuous':
            present_value = forward_price * np.exp(-risk_free_rate * time_to_maturity)
        else:
            present_value = forward_price / (1 + risk_free_rate) ** time_to_maturity
        
        basis = forward_price - spot_price
        
        return ForwardResult(
            forward_price=forward_price,
            spot_price=spot_price,
            cost_of_carry=cost_of_carry,
            time_to_maturity=time_to_maturity,
            present_value=present_value,
            basis=basis
        )
    
    def calculate_currency_forward(
        self,
        spot_rate: float,
        domestic_rate: float,
        foreign_rate: float,
        time_to_maturity: float
    ) -> ForwardResult:
        """
        Calculate forward exchange rate using interest rate parity.
        
        F = S₀ × e^((r_d - r_f) × T)
        
        Args:
            spot_rate: Current exchange rate (domestic per foreign)
            domestic_rate: Domestic interest rate
            foreign_rate: Foreign interest rate
            time_to_maturity: Time to maturity in years
            
        Returns:
            ForwardResult with forward exchange rate
        """
        rate_differential = domestic_rate - foreign_rate
        
        if self.compounding == 'continuous':
            forward_rate = spot_rate * np.exp(rate_differential * time_to_maturity)
        else:
            forward_rate = spot_rate * ((1 + domestic_rate) / (1 + foreign_rate)) ** time_to_maturity
        
        if self.compounding == 'continuous':
            present_value = forward_rate * np.exp(-domestic_rate * time_to_maturity)
        else:
            present_value = forward_rate / (1 + domestic_rate) ** time_to_maturity
        
        return ForwardResult(
            forward_price=forward_rate,
            spot_price=spot_rate,
            cost_of_carry=rate_differential,
            time_to_maturity=time_to_maturity,
            present_value=present_value,
            basis=forward_rate - spot_rate
        )
    
    def value_forward_position(
        self,
        current_forward_price: float,
        delivery_price: float,
        risk_free_rate: float,
        time_to_maturity: float,
        position: str = 'long'
    ) -> float:
        """
        Calculate the value of an existing forward position.
        
        V_t = (F_t - K) × e^(-r × (T - t)) for long position
        V_t = (K - F_t) × e^(-r × (T - t)) for short position
        
        Args:
            current_forward_price: Current forward price (F_t)
            delivery_price: Original delivery price (K)
            risk_free_rate: Risk-free rate
            time_to_maturity: Remaining time to maturity
            position: 'long' or 'short'
            
        Returns:
            Value of the forward position
        """
        if self.compounding == 'continuous':
            discount_factor = np.exp(-risk_free_rate * time_to_maturity)
        else:
            discount_factor = 1 / (1 + risk_free_rate) ** time_to_maturity
        
        if position == 'long':
            value = (current_forward_price - delivery_price) * discount_factor
        else:
            value = (delivery_price - current_forward_price) * discount_factor
        
        return value
    
    def check_arbitrage(
        self,
        spot_price: float,
        forward_price: float,
        risk_free_rate: float,
        time_to_maturity: float,
        dividend_yield: float = 0.0,
        storage_cost: float = 0.0,
        convenience_yield: float = 0.0,
        transaction_cost: float = 0.0
    ) -> Dict:
        """
        Check for arbitrage opportunities between spot and forward prices.
        
        Args:
            spot_price: Current spot price
            forward_price: Observed market forward price
            risk_free_rate: Risk-free rate
            time_to_maturity: Time to maturity
            dividend_yield: Dividend yield
            storage_cost: Storage cost rate
            convenience_yield: Convenience yield
            transaction_cost: Transaction cost as percentage
            
        Returns:
            Dictionary with arbitrage analysis
        """
        # Calculate theoretical forward price
        theoretical = self.calculate_forward_price(
            spot_price, risk_free_rate, time_to_maturity,
            dividend_yield, storage_cost, convenience_yield
        )
        
        theoretical_price = theoretical.forward_price
        mispricing = forward_price - theoretical_price
        mispricing_pct = (mispricing / theoretical_price) * 100
        
        # Account for transaction costs
        threshold = spot_price * transaction_cost
        
        result = {
            'theoretical_price': theoretical_price,
            'market_price': forward_price,
            'mispricing': mispricing,
            'mispricing_pct': mispricing_pct,
            'arbitrage_exists': False,
            'arbitrage_type': None,
            'arbitrage_profit': 0.0,
            'strategy': None
        }
        
        if mispricing > threshold:
            # Forward is overpriced: Cash and Carry arbitrage
            result['arbitrage_exists'] = True
            result['arbitrage_type'] = 'Cash and Carry'
            result['arbitrage_profit'] = mispricing - threshold
            result['strategy'] = [
                "1. Borrow cash at risk-free rate",
                "2. Buy the underlying asset at spot price",
                "3. Short the forward contract at market price",
                "4. At maturity: deliver asset, receive forward price, repay loan"
            ]
        elif mispricing < -threshold:
            # Forward is underpriced: Reverse Cash and Carry arbitrage
            result['arbitrage_exists'] = True
            result['arbitrage_type'] = 'Reverse Cash and Carry'
            result['arbitrage_profit'] = -mispricing - threshold
            result['strategy'] = [
                "1. Short sell the underlying asset",
                "2. Invest proceeds at risk-free rate",
                "3. Long the forward contract at market price",
                "4. At maturity: receive asset via forward, close short position"
            ]
        
        return result
    
    def generate_forward_curve(
        self,
        spot_price: float,
        risk_free_rate: float,
        maturities: List[float],
        dividend_yield: float = 0.0,
        storage_cost: float = 0.0,
        convenience_yield: float = 0.0
    ) -> Tuple[List[float], List[float]]:
        """
        Generate forward prices across multiple maturities.
        
        Args:
            spot_price: Current spot price
            risk_free_rate: Risk-free rate
            maturities: List of maturities in years
            dividend_yield: Dividend yield
            storage_cost: Storage cost
            convenience_yield: Convenience yield
            
        Returns:
            Tuple of (maturities, forward_prices)
        """
        forward_prices = []
        for T in maturities:
            result = self.calculate_forward_price(
                spot_price, risk_free_rate, T,
                dividend_yield, storage_cost, convenience_yield
            )
            forward_prices.append(result.forward_price)
        
        return maturities, forward_prices
    
    def calculate_payoff(
        self,
        spot_at_maturity: np.ndarray,
        delivery_price: float,
        position: str = 'long'
    ) -> np.ndarray:
        """
        Calculate the payoff of a forward position at maturity.
        
        Args:
            spot_at_maturity: Array of possible spot prices at maturity
            delivery_price: Forward delivery price
            position: 'long' or 'short'
            
        Returns:
            Array of payoffs
        """
        if position == 'long':
            return spot_at_maturity - delivery_price
        else:
            return delivery_price - spot_at_maturity

