"""
Yield Curve Construction Utilities.

Provides functionality to build yield curves from various inputs
and perform interpolation/bootstrapping.
"""
import numpy as np
from scipy.interpolate import CubicSpline, interp1d
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass
from enum import Enum


class InterpolationMethod(Enum):
    """Interpolation methods for yield curves."""
    LINEAR = "linear"
    CUBIC_SPLINE = "cubic_spline"
    LOG_LINEAR = "log_linear"


@dataclass
class YieldCurvePoint:
    """Single point on a yield curve."""
    maturity: float  # Years
    rate: float  # As decimal
    discount_factor: float


@dataclass 
class YieldCurve:
    """Complete yield curve."""
    maturities: np.ndarray
    zero_rates: np.ndarray
    discount_factors: np.ndarray
    forward_rates: np.ndarray
    par_rates: np.ndarray


class YieldCurveBuilder:
    """
    Builds yield curves from various inputs.
    
    Supports:
    - Direct zero rate input
    - Par rate bootstrapping
    - Forward rate construction
    - Multiple interpolation methods
    """
    
    def __init__(
        self,
        interpolation: InterpolationMethod = InterpolationMethod.CUBIC_SPLINE
    ):
        """
        Initialize the yield curve builder.
        
        Args:
            interpolation: Interpolation method to use
        """
        self.interpolation = interpolation
    
    def build_from_zero_rates(
        self,
        maturities: List[float],
        zero_rates: List[float]
    ) -> YieldCurve:
        """
        Build yield curve from zero (spot) rates.
        
        Args:
            maturities: List of maturities in years
            zero_rates: List of zero rates (as decimals)
            
        Returns:
            YieldCurve object
        """
        maturities = np.array(maturities)
        zero_rates = np.array(zero_rates)
        
        # Calculate discount factors
        discount_factors = np.exp(-zero_rates * maturities)
        
        # Calculate forward rates
        forward_rates = self._calculate_forward_rates(maturities, zero_rates)
        
        # Calculate par rates
        par_rates = self._calculate_par_rates(maturities, discount_factors)
        
        return YieldCurve(
            maturities=maturities,
            zero_rates=zero_rates,
            discount_factors=discount_factors,
            forward_rates=forward_rates,
            par_rates=par_rates
        )
    
    def build_from_par_rates(
        self,
        maturities: List[float],
        par_rates: List[float],
        frequency: int = 2  # Semi-annual
    ) -> YieldCurve:
        """
        Build yield curve by bootstrapping from par rates.
        
        Args:
            maturities: List of maturities in years
            par_rates: List of par swap/bond rates
            frequency: Payment frequency per year
            
        Returns:
            YieldCurve object
        """
        maturities = np.array(maturities)
        par_rates = np.array(par_rates)
        
        # Bootstrap zero rates
        zero_rates = self._bootstrap_zero_rates(maturities, par_rates, frequency)
        
        # Calculate discount factors
        discount_factors = np.exp(-zero_rates * maturities)
        
        # Calculate forward rates
        forward_rates = self._calculate_forward_rates(maturities, zero_rates)
        
        return YieldCurve(
            maturities=maturities,
            zero_rates=zero_rates,
            discount_factors=discount_factors,
            forward_rates=forward_rates,
            par_rates=par_rates
        )
    
    def build_from_discount_factors(
        self,
        maturities: List[float],
        discount_factors: List[float]
    ) -> YieldCurve:
        """
        Build yield curve from discount factors.
        
        Args:
            maturities: List of maturities in years
            discount_factors: List of discount factors
            
        Returns:
            YieldCurve object
        """
        maturities = np.array(maturities)
        discount_factors = np.array(discount_factors)
        
        # Calculate zero rates from discount factors
        zero_rates = -np.log(discount_factors) / maturities
        
        # Calculate forward rates
        forward_rates = self._calculate_forward_rates(maturities, zero_rates)
        
        # Calculate par rates
        par_rates = self._calculate_par_rates(maturities, discount_factors)
        
        return YieldCurve(
            maturities=maturities,
            zero_rates=zero_rates,
            discount_factors=discount_factors,
            forward_rates=forward_rates,
            par_rates=par_rates
        )
    
    def interpolate_rate(
        self,
        curve: YieldCurve,
        target_maturity: float,
        rate_type: str = 'zero'
    ) -> float:
        """
        Interpolate a rate at a specific maturity.
        
        Args:
            curve: YieldCurve object
            target_maturity: Target maturity in years
            rate_type: 'zero', 'forward', or 'par'
            
        Returns:
            Interpolated rate
        """
        if rate_type == 'zero':
            rates = curve.zero_rates
        elif rate_type == 'forward':
            rates = curve.forward_rates
        elif rate_type == 'par':
            rates = curve.par_rates
        else:
            raise ValueError(f"Unknown rate type: {rate_type}")
        
        return self._interpolate(curve.maturities, rates, target_maturity)
    
    def get_discount_factor(
        self,
        curve: YieldCurve,
        target_maturity: float
    ) -> float:
        """
        Get interpolated discount factor for a maturity.
        
        Args:
            curve: YieldCurve object
            target_maturity: Target maturity
            
        Returns:
            Discount factor
        """
        zero_rate = self.interpolate_rate(curve, target_maturity, 'zero')
        return np.exp(-zero_rate * target_maturity)
    
    def shift_curve(
        self,
        curve: YieldCurve,
        parallel_shift: float = 0.0,
        twist: float = 0.0,
        pivot_point: float = 5.0
    ) -> YieldCurve:
        """
        Apply shifts to the yield curve for scenario analysis.
        
        Args:
            curve: Original YieldCurve
            parallel_shift: Parallel shift in basis points
            twist: Twist in basis points (positive = steepening)
            pivot_point: Pivot point for twist (in years)
            
        Returns:
            Shifted YieldCurve
        """
        # Convert basis points to decimal
        parallel_shift_dec = parallel_shift / 10000
        twist_dec = twist / 10000
        
        # Calculate twist component
        twist_shift = twist_dec * (curve.maturities - pivot_point) / pivot_point
        
        # Apply shifts to zero rates
        shifted_zero_rates = curve.zero_rates + parallel_shift_dec + twist_shift
        
        return self.build_from_zero_rates(
            curve.maturities.tolist(),
            shifted_zero_rates.tolist()
        )
    
    def _interpolate(
        self,
        x: np.ndarray,
        y: np.ndarray,
        target: float
    ) -> float:
        """
        Interpolate using the configured method.
        
        Args:
            x: X values (maturities)
            y: Y values (rates)
            target: Target x value
            
        Returns:
            Interpolated y value
        """
        if target <= x[0]:
            return y[0]
        if target >= x[-1]:
            return y[-1]
        
        if self.interpolation == InterpolationMethod.LINEAR:
            f = interp1d(x, y, kind='linear')
        elif self.interpolation == InterpolationMethod.CUBIC_SPLINE:
            f = CubicSpline(x, y)
        elif self.interpolation == InterpolationMethod.LOG_LINEAR:
            # Log-linear on discount factors
            log_y = np.log(y) if np.all(y > 0) else y
            f = interp1d(x, log_y, kind='linear')
            return np.exp(f(target))
        else:
            f = interp1d(x, y, kind='linear')
        
        return float(f(target))
    
    def _calculate_forward_rates(
        self,
        maturities: np.ndarray,
        zero_rates: np.ndarray
    ) -> np.ndarray:
        """
        Calculate instantaneous forward rates from zero rates.
        
        f(t1, t2) = (r2*t2 - r1*t1) / (t2 - t1)
        
        Args:
            maturities: Array of maturities
            zero_rates: Array of zero rates
            
        Returns:
            Array of forward rates
        """
        forward_rates = np.zeros_like(zero_rates)
        
        # First forward rate equals first spot rate
        forward_rates[0] = zero_rates[0]
        
        for i in range(1, len(maturities)):
            t1, t2 = maturities[i-1], maturities[i]
            r1, r2 = zero_rates[i-1], zero_rates[i]
            
            forward_rates[i] = (r2 * t2 - r1 * t1) / (t2 - t1)
        
        return forward_rates
    
    def _calculate_par_rates(
        self,
        maturities: np.ndarray,
        discount_factors: np.ndarray,
        frequency: int = 2
    ) -> np.ndarray:
        """
        Calculate par rates from discount factors.
        
        Par rate = (1 - DF_n) / sum(DF_i * tau)
        
        Args:
            maturities: Array of maturities
            discount_factors: Array of discount factors
            frequency: Payment frequency
            
        Returns:
            Array of par rates
        """
        par_rates = np.zeros_like(maturities)
        tau = 1.0 / frequency  # Period length
        
        for i, T in enumerate(maturities):
            # Number of payments
            n_payments = int(T * frequency)
            
            if n_payments == 0:
                par_rates[i] = -np.log(discount_factors[i]) / T
                continue
            
            # Sum of discounted periods
            # For simplicity, use linear interpolation for intermediate DFs
            annuity = 0
            for j in range(1, n_payments + 1):
                t = j * tau
                if t <= maturities[0]:
                    df = discount_factors[0] ** (t / maturities[0])
                elif t >= maturities[-1]:
                    df = discount_factors[-1]
                else:
                    # Linear interpolation in log space
                    idx = np.searchsorted(maturities, t) - 1
                    t1, t2 = maturities[idx], maturities[idx + 1]
                    df1, df2 = discount_factors[idx], discount_factors[idx + 1]
                    df = df1 * (df2/df1) ** ((t - t1)/(t2 - t1))
                annuity += df * tau
            
            par_rates[i] = (1 - discount_factors[i]) / annuity if annuity > 0 else 0
        
        return par_rates
    
    def _bootstrap_zero_rates(
        self,
        maturities: np.ndarray,
        par_rates: np.ndarray,
        frequency: int
    ) -> np.ndarray:
        """
        Bootstrap zero rates from par rates.
        
        Args:
            maturities: Array of maturities
            par_rates: Array of par rates
            frequency: Payment frequency
            
        Returns:
            Array of bootstrapped zero rates
        """
        zero_rates = np.zeros_like(par_rates)
        discount_factors = np.zeros_like(par_rates)
        tau = 1.0 / frequency
        
        for i, (T, par_rate) in enumerate(zip(maturities, par_rates)):
            if i == 0:
                # First point: simple relationship
                # (1 + par_rate * tau) * DF = 1
                discount_factors[i] = 1 / (1 + par_rate * tau)
                zero_rates[i] = -np.log(discount_factors[i]) / T
            else:
                # Bootstrap: solve for DF_n
                # par_rate * sum(DF_i * tau) + DF_n = 1
                coupon_pv = par_rate * tau * np.sum(discount_factors[:i])
                discount_factors[i] = (1 - coupon_pv) / (1 + par_rate * tau)
                zero_rates[i] = -np.log(discount_factors[i]) / T
        
        return zero_rates
    
    def generate_sample_curve(
        self,
        curve_type: str = 'normal'
    ) -> YieldCurve:
        """
        Generate a sample yield curve for demonstration.
        
        Args:
            curve_type: 'normal', 'flat', 'inverted', or 'humped'
            
        Returns:
            Sample YieldCurve
        """
        maturities = [0.25, 0.5, 1, 2, 3, 5, 7, 10, 20, 30]
        
        if curve_type == 'normal':
            # Upward sloping
            zero_rates = [0.04, 0.042, 0.045, 0.048, 0.050, 
                         0.052, 0.054, 0.055, 0.056, 0.057]
        elif curve_type == 'flat':
            zero_rates = [0.05] * 10
        elif curve_type == 'inverted':
            # Downward sloping
            zero_rates = [0.055, 0.054, 0.052, 0.050, 0.048,
                         0.046, 0.045, 0.044, 0.043, 0.042]
        elif curve_type == 'humped':
            # Hump in the middle
            zero_rates = [0.04, 0.045, 0.052, 0.055, 0.054,
                         0.052, 0.050, 0.048, 0.046, 0.045]
        else:
            zero_rates = [0.05] * 10
        
        return self.build_from_zero_rates(maturities, zero_rates)

