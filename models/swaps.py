"""
Interest Rate Swap Pricing Engine.

Implements swap valuation using both bond portfolio and FRA approaches.
"""
import numpy as np
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class DayCountConvention(Enum):
    """Day count conventions."""
    ACT_360 = "ACT/360"
    ACT_365 = "ACT/365"
    THIRTY_360 = "30/360"


class PaymentFrequency(Enum):
    """Payment frequency."""
    MONTHLY = 12
    QUARTERLY = 4
    SEMI_ANNUAL = 2
    ANNUAL = 1


@dataclass
class SwapResult:
    """Result container for swap pricing calculations."""
    swap_value: float
    fixed_leg_value: float
    floating_leg_value: float
    par_swap_rate: float
    dv01: float
    cash_flows_fixed: List[float]
    cash_flows_floating: List[float]
    payment_dates: List[float]


class SwapPricer:
    """
    Interest Rate Swap pricing engine.
    
    Implements two valuation methods:
    1. Bond Portfolio Approach: V_swap = B_fixed - B_floating
    2. FRA Approach: Sum of discounted expected cash flows
    """
    
    def __init__(
        self,
        day_count: DayCountConvention = DayCountConvention.ACT_360,
        payment_frequency: PaymentFrequency = PaymentFrequency.SEMI_ANNUAL
    ):
        """
        Initialize the swap pricer.
        
        Args:
            day_count: Day count convention
            payment_frequency: Payment frequency
        """
        self.day_count = day_count
        self.payment_frequency = payment_frequency
    
    def get_day_count_fraction(self, days: int = None, years: float = None) -> float:
        """
        Calculate day count fraction based on convention.
        
        Args:
            days: Number of days (if calculating from days)
            years: Fraction of year (if already known)
            
        Returns:
            Day count fraction
        """
        if years is not None:
            return years
        
        if self.day_count == DayCountConvention.ACT_360:
            return days / 360
        elif self.day_count == DayCountConvention.ACT_365:
            return days / 365
        else:  # 30/360
            return days / 360
    
    def calculate_discount_factors(
        self,
        zero_rates: List[float],
        maturities: List[float]
    ) -> List[float]:
        """
        Calculate discount factors from zero rates.
        
        Args:
            zero_rates: List of zero/spot rates (continuous compounding)
            maturities: List of corresponding maturities in years
            
        Returns:
            List of discount factors
        """
        return [np.exp(-r * t) for r, t in zip(zero_rates, maturities)]
    
    def calculate_forward_rates(
        self,
        zero_rates: List[float],
        maturities: List[float]
    ) -> List[float]:
        """
        Calculate forward rates from zero rates.
        
        Forward rate from t1 to t2: f(t1,t2) = (r2*t2 - r1*t1) / (t2 - t1)
        
        Args:
            zero_rates: List of zero rates
            maturities: List of maturities
            
        Returns:
            List of forward rates (for each period)
        """
        forward_rates = []
        for i in range(len(maturities)):
            if i == 0:
                # First forward rate is the first spot rate
                forward_rates.append(zero_rates[0])
            else:
                t1, t2 = maturities[i-1], maturities[i]
                r1, r2 = zero_rates[i-1], zero_rates[i]
                fwd = (r2 * t2 - r1 * t1) / (t2 - t1)
                forward_rates.append(fwd)
        
        return forward_rates
    
    def price_swap_bond_method(
        self,
        notional: float,
        fixed_rate: float,
        zero_rates: List[float],
        maturities: List[float],
        current_floating_rate: float = None,
        is_payer: bool = True,
        _skip_dv01: bool = False
    ) -> SwapResult:
        """
        Price an interest rate swap using the bond portfolio method.
        
        Payer swap: Pay fixed, receive floating
        V_swap = B_floating - B_fixed (for payer)
        
        Args:
            notional: Notional principal
            fixed_rate: Fixed swap rate
            zero_rates: Zero rates for each payment date
            maturities: Payment dates in years
            current_floating_rate: Current floating rate (if not at reset)
            is_payer: True for payer swap (pay fixed), False for receiver
            _skip_dv01: Internal flag to prevent recursion
            
        Returns:
            SwapResult with swap value and details
        """
        n_payments = len(maturities)
        discount_factors = self.calculate_discount_factors(zero_rates, maturities)
        
        # Calculate period length (assuming equal spacing)
        period = 1.0 / self.payment_frequency.value
        
        # Fixed leg value (like a bond)
        fixed_coupon = fixed_rate * notional * period
        cash_flows_fixed = [fixed_coupon] * n_payments
        cash_flows_fixed[-1] += notional  # Add notional at maturity
        
        fixed_leg_pv = sum(cf * df for cf, df in zip(cash_flows_fixed, discount_factors))
        
        # Floating leg value
        # At reset date, floating leg = notional
        # Between reset dates: B_float = (L + notional) * DF_next
        if current_floating_rate is None:
            # At reset date
            floating_leg_pv = notional
        else:
            # Between reset dates
            next_payment = maturities[0]
            next_cash_flow = current_floating_rate * notional * period + notional
            floating_leg_pv = next_cash_flow * discount_factors[0]
        
        # Calculate forward rates for floating cash flows (for display)
        forward_rates = self.calculate_forward_rates(zero_rates, maturities)
        cash_flows_floating = [fwd * notional * period for fwd in forward_rates]
        cash_flows_floating[-1] += notional
        
        # Swap value
        if is_payer:
            swap_value = floating_leg_pv - fixed_leg_pv
        else:
            swap_value = fixed_leg_pv - floating_leg_pv
        
        # Calculate par swap rate
        par_rate = self.calculate_par_swap_rate(discount_factors, maturities)
        
        # Calculate DV01 (skip if called from within calculate_dv01 to prevent recursion)
        if _skip_dv01:
            dv01 = 0.0
        else:
            dv01 = self.calculate_dv01(notional, fixed_rate, zero_rates, maturities, is_payer)
        
        return SwapResult(
            swap_value=swap_value,
            fixed_leg_value=fixed_leg_pv,
            floating_leg_value=floating_leg_pv,
            par_swap_rate=par_rate,
            dv01=dv01,
            cash_flows_fixed=cash_flows_fixed,
            cash_flows_floating=cash_flows_floating,
            payment_dates=maturities
        )
    
    def price_swap_fra_method(
        self,
        notional: float,
        fixed_rate: float,
        zero_rates: List[float],
        maturities: List[float],
        is_payer: bool = True,
        _skip_dv01: bool = False
    ) -> SwapResult:
        """
        Price an interest rate swap using the FRA (Forward Rate Agreement) method.
        
        Swap = Portfolio of FRAs
        Each FRA settles the difference between fixed and forward rate
        
        Args:
            notional: Notional principal
            fixed_rate: Fixed swap rate
            zero_rates: Zero rates for each payment date
            maturities: Payment dates in years
            is_payer: True for payer swap
            _skip_dv01: Internal flag to prevent recursion
            
        Returns:
            SwapResult with swap value and details
        """
        discount_factors = self.calculate_discount_factors(zero_rates, maturities)
        forward_rates = self.calculate_forward_rates(zero_rates, maturities)
        
        period = 1.0 / self.payment_frequency.value
        
        # Calculate value of each FRA
        swap_value = 0.0
        cash_flows_fixed = []
        cash_flows_floating = []
        
        for i, (fwd_rate, df) in enumerate(zip(forward_rates, discount_factors)):
            fixed_cf = fixed_rate * notional * period
            floating_cf = fwd_rate * notional * period
            
            cash_flows_fixed.append(fixed_cf)
            cash_flows_floating.append(floating_cf)
            
            # FRA value (payer receives floating, pays fixed)
            if is_payer:
                fra_value = (floating_cf - fixed_cf) * df
            else:
                fra_value = (fixed_cf - floating_cf) * df
            
            swap_value += fra_value
        
        # Add notional exchange effect (nets to zero but shows in leg values)
        cash_flows_fixed[-1] += notional
        cash_flows_floating[-1] += notional
        
        # Calculate leg PVs
        fixed_leg_pv = sum(cf * df for cf, df in zip(cash_flows_fixed, discount_factors))
        floating_leg_pv = sum(cf * df for cf, df in zip(cash_flows_floating, discount_factors))
        
        # Par rate and DV01 (skip if called from within calculate_dv01 to prevent recursion)
        par_rate = self.calculate_par_swap_rate(discount_factors, maturities)
        if _skip_dv01:
            dv01 = 0.0
        else:
            dv01 = self.calculate_dv01(notional, fixed_rate, zero_rates, maturities, is_payer)
        
        return SwapResult(
            swap_value=swap_value,
            fixed_leg_value=fixed_leg_pv,
            floating_leg_value=floating_leg_pv,
            par_swap_rate=par_rate,
            dv01=dv01,
            cash_flows_fixed=cash_flows_fixed,
            cash_flows_floating=cash_flows_floating,
            payment_dates=maturities
        )
    
    def calculate_par_swap_rate(
        self,
        discount_factors: List[float],
        maturities: List[float]
    ) -> float:
        """
        Calculate the par swap rate (rate that makes swap value = 0).
        
        Par_Rate = (1 - DF_n) / Σ(DF_i × τ_i)
        
        Args:
            discount_factors: List of discount factors
            maturities: List of maturities
            
        Returns:
            Par swap rate
        """
        period = 1.0 / self.payment_frequency.value
        
        # Sum of discounted day count fractions (annuity factor)
        annuity = sum(df * period for df in discount_factors)
        
        # Par rate formula
        par_rate = (1 - discount_factors[-1]) / annuity
        
        return par_rate
    
    def calculate_dv01(
        self,
        notional: float,
        fixed_rate: float,
        zero_rates: List[float],
        maturities: List[float],
        is_payer: bool = True,
        bump_size: float = 0.0001  # 1 basis point
    ) -> float:
        """
        Calculate DV01 (dollar value of 1 basis point).
        
        Args:
            notional: Notional principal
            fixed_rate: Fixed rate
            zero_rates: Zero rates
            maturities: Maturities
            is_payer: Payer or receiver
            bump_size: Rate bump size (default 1bp)
            
        Returns:
            DV01 value
        """
        # Base case (skip DV01 calculation to prevent recursion)
        base_result = self.price_swap_bond_method(
            notional, fixed_rate, zero_rates, maturities, None, is_payer, _skip_dv01=True
        )
        
        # Bump all rates up
        bumped_rates = [r + bump_size for r in zero_rates]
        bumped_result = self.price_swap_bond_method(
            notional, fixed_rate, bumped_rates, maturities, None, is_payer, _skip_dv01=True
        )
        
        dv01 = bumped_result.swap_value - base_result.swap_value
        
        return dv01
    
    def bootstrap_zero_curve(
        self,
        par_rates: List[float],
        maturities: List[float]
    ) -> List[float]:
        """
        Bootstrap zero rates from par rates.
        
        Args:
            par_rates: List of par swap rates
            maturities: List of maturities
            
        Returns:
            List of zero rates
        """
        zero_rates = []
        discount_factors = []
        
        period = 1.0 / self.payment_frequency.value
        
        for i, (par_rate, T) in enumerate(zip(par_rates, maturities)):
            if i == 0:
                # First zero rate equals first par rate (approximately)
                # For first period: (1 + par_rate * period) * DF = 1
                df = 1 / (1 + par_rate * period)
                zero_rate = -np.log(df) / T
            else:
                # Bootstrap: solve for DF_n
                # par_rate * Σ(DF_i * period) + DF_n = 1
                coupon_sum = sum(df * period for df in discount_factors)
                df = (1 - par_rate * coupon_sum) / (1 + par_rate * period)
                zero_rate = -np.log(df) / T
            
            zero_rates.append(zero_rate)
            discount_factors.append(df)
        
        return zero_rates
    
    def calculate_comparative_advantage(
        self,
        company_a_fixed: float,
        company_a_floating_spread: float,
        company_b_fixed: float,
        company_b_floating_spread: float
    ) -> Dict:
        """
        Calculate potential gain from comparative advantage swap.
        
        Args:
            company_a_fixed: Company A's fixed rate borrowing cost
            company_a_floating_spread: Company A's floating spread over reference
            company_b_fixed: Company B's fixed rate borrowing cost  
            company_b_floating_spread: Company B's floating spread over reference
            
        Returns:
            Dictionary with comparative advantage analysis
        """
        # Calculate quality spread differential
        fixed_diff = company_b_fixed - company_a_fixed
        floating_diff = company_b_floating_spread - company_a_floating_spread
        
        # Total gain from swap
        total_gain = fixed_diff - floating_diff
        
        # Determine who has comparative advantage where
        if fixed_diff > floating_diff:
            # A has comparative advantage in fixed
            # B has comparative advantage in floating
            fixed_borrower = 'A'
            floating_borrower = 'B'
        else:
            fixed_borrower = 'B'
            floating_borrower = 'A'
        
        return {
            'total_gain': total_gain,
            'fixed_rate_diff': fixed_diff,
            'floating_rate_diff': floating_diff,
            'fixed_borrower': fixed_borrower,
            'floating_borrower': floating_borrower,
            'gain_per_party': total_gain / 2,
            'swap_beneficial': total_gain > 0
        }

