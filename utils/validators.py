"""
Input Validation Utilities.

Provides validation functions for derivative pricing inputs
to ensure data quality and prevent calculation errors.
"""
import numpy as np
from typing import Dict, List, Optional, Tuple, Union
from dataclasses import dataclass
from enum import Enum


class ValidationLevel(Enum):
    """Validation severity levels."""
    ERROR = "error"
    WARNING = "warning"
    INFO = "info"


@dataclass
class ValidationResult:
    """Result of a validation check."""
    is_valid: bool
    level: ValidationLevel
    message: str
    field: str
    value: any = None
    suggested_value: any = None


class InputValidator:
    """
    Validates inputs for derivative pricing calculations.
    
    Checks for:
    - Value ranges (positive prices, valid rates, etc.)
    - Logical consistency (strike vs spot, time to maturity, etc.)
    - Data type correctness
    """
    
    def __init__(self, strict: bool = False):
        """
        Initialize the validator.
        
        Args:
            strict: If True, warnings are treated as errors
        """
        self.strict = strict
    
    def validate_option_inputs(
        self,
        spot: float,
        strike: float,
        time_to_maturity: float,
        risk_free_rate: float,
        volatility: float,
        dividend_yield: float = 0.0
    ) -> List[ValidationResult]:
        """
        Validate option pricing inputs.
        
        Args:
            spot: Spot price
            strike: Strike price
            time_to_maturity: Time to maturity in years
            risk_free_rate: Risk-free rate
            volatility: Volatility
            dividend_yield: Dividend yield
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        
        # Spot price validation
        if spot is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Spot price is required",
                field="spot"
            ))
        elif spot <= 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Spot price must be positive",
                field="spot",
                value=spot,
                suggested_value=abs(spot) if spot != 0 else 100
            ))
        
        # Strike price validation
        if strike is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Strike price is required",
                field="strike"
            ))
        elif strike <= 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Strike price must be positive",
                field="strike",
                value=strike,
                suggested_value=abs(strike) if strike != 0 else 100
            ))
        
        # Time to maturity validation
        if time_to_maturity is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Time to maturity is required",
                field="time_to_maturity"
            ))
        elif time_to_maturity < 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Time to maturity cannot be negative",
                field="time_to_maturity",
                value=time_to_maturity,
                suggested_value=abs(time_to_maturity)
            ))
        elif time_to_maturity == 0:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Option is at expiration",
                field="time_to_maturity",
                value=time_to_maturity
            ))
        elif time_to_maturity > 30:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Time to maturity exceeds 30 years - verify input",
                field="time_to_maturity",
                value=time_to_maturity
            ))
        
        # Volatility validation
        if volatility is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Volatility is required",
                field="volatility"
            ))
        elif volatility < 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Volatility cannot be negative",
                field="volatility",
                value=volatility,
                suggested_value=abs(volatility)
            ))
        elif volatility == 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Volatility cannot be zero",
                field="volatility",
                value=volatility,
                suggested_value=0.2
            ))
        elif volatility > 3:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Volatility exceeds 300% - verify if intentional",
                field="volatility",
                value=volatility
            ))
        
        # Risk-free rate validation
        if risk_free_rate is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Risk-free rate is required",
                field="risk_free_rate"
            ))
        elif risk_free_rate < -0.1:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Risk-free rate is significantly negative",
                field="risk_free_rate",
                value=risk_free_rate
            ))
        elif risk_free_rate > 0.5:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Risk-free rate exceeds 50% - verify input",
                field="risk_free_rate",
                value=risk_free_rate
            ))
        
        # Dividend yield validation
        if dividend_yield is not None:
            if dividend_yield < 0:
                results.append(ValidationResult(
                    is_valid=False,
                    level=ValidationLevel.ERROR,
                    message="Dividend yield cannot be negative",
                    field="dividend_yield",
                    value=dividend_yield,
                    suggested_value=0
                ))
            elif dividend_yield > 0.2:
                results.append(ValidationResult(
                    is_valid=True,
                    level=ValidationLevel.WARNING,
                    message="Dividend yield exceeds 20% - verify input",
                    field="dividend_yield",
                    value=dividend_yield
                ))
        
        # Cross-field validations
        if spot is not None and strike is not None and spot > 0 and strike > 0:
            ratio = spot / strike
            if ratio > 5 or ratio < 0.2:
                results.append(ValidationResult(
                    is_valid=True,
                    level=ValidationLevel.WARNING,
                    message=f"Spot/Strike ratio of {ratio:.2f} is extreme - verify inputs",
                    field="spot_strike_ratio",
                    value=ratio
                ))
        
        return results
    
    def validate_forward_inputs(
        self,
        spot: float,
        risk_free_rate: float,
        time_to_maturity: float,
        dividend_yield: float = 0.0,
        storage_cost: float = 0.0,
        convenience_yield: float = 0.0
    ) -> List[ValidationResult]:
        """
        Validate forward/futures pricing inputs.
        
        Args:
            spot: Spot price
            risk_free_rate: Risk-free rate
            time_to_maturity: Time to maturity
            dividend_yield: Dividend yield
            storage_cost: Storage cost rate
            convenience_yield: Convenience yield
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        
        # Spot price
        if spot is None or spot <= 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Spot price must be positive",
                field="spot",
                value=spot
            ))
        
        # Time to maturity
        if time_to_maturity is None or time_to_maturity < 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Time to maturity must be non-negative",
                field="time_to_maturity",
                value=time_to_maturity
            ))
        
        # Storage cost
        if storage_cost is not None and storage_cost < 0:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Storage cost is negative - verify if intentional",
                field="storage_cost",
                value=storage_cost
            ))
        
        # Convenience yield
        if convenience_yield is not None and convenience_yield < 0:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Convenience yield is negative - verify if intentional",
                field="convenience_yield",
                value=convenience_yield
            ))
        
        return results
    
    def validate_swap_inputs(
        self,
        notional: float,
        fixed_rate: float,
        zero_rates: List[float],
        maturities: List[float]
    ) -> List[ValidationResult]:
        """
        Validate swap pricing inputs.
        
        Args:
            notional: Notional principal
            fixed_rate: Fixed swap rate
            zero_rates: List of zero rates
            maturities: List of maturities
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        
        # Notional
        if notional is None or notional <= 0:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Notional must be positive",
                field="notional",
                value=notional
            ))
        
        # Fixed rate
        if fixed_rate is None:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Fixed rate is required",
                field="fixed_rate"
            ))
        elif fixed_rate < -0.05 or fixed_rate > 0.30:
            results.append(ValidationResult(
                is_valid=True,
                level=ValidationLevel.WARNING,
                message="Fixed rate is outside typical range (-5% to 30%)",
                field="fixed_rate",
                value=fixed_rate
            ))
        
        # Zero rates and maturities length match
        if zero_rates is not None and maturities is not None:
            if len(zero_rates) != len(maturities):
                results.append(ValidationResult(
                    is_valid=False,
                    level=ValidationLevel.ERROR,
                    message="Zero rates and maturities must have same length",
                    field="zero_rates_maturities"
                ))
            
            # Check maturities are increasing
            if len(maturities) > 1:
                for i in range(1, len(maturities)):
                    if maturities[i] <= maturities[i-1]:
                        results.append(ValidationResult(
                            is_valid=False,
                            level=ValidationLevel.ERROR,
                            message="Maturities must be strictly increasing",
                            field="maturities",
                            value=maturities
                        ))
                        break
        
        return results
    
    def validate_yield_curve(
        self,
        maturities: List[float],
        rates: List[float]
    ) -> List[ValidationResult]:
        """
        Validate yield curve inputs.
        
        Args:
            maturities: List of maturities
            rates: List of rates
            
        Returns:
            List of ValidationResult objects
        """
        results = []
        
        if not maturities or not rates:
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Maturities and rates cannot be empty",
                field="curve"
            ))
            return results
        
        if len(maturities) != len(rates):
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="Maturities and rates must have same length",
                field="curve"
            ))
        
        # Check for negative maturities
        if any(m <= 0 for m in maturities):
            results.append(ValidationResult(
                is_valid=False,
                level=ValidationLevel.ERROR,
                message="All maturities must be positive",
                field="maturities"
            ))
        
        # Check for reasonable rates
        for i, rate in enumerate(rates):
            if rate < -0.1 or rate > 1.0:
                results.append(ValidationResult(
                    is_valid=True,
                    level=ValidationLevel.WARNING,
                    message=f"Rate at maturity {maturities[i]} is unusual: {rate:.2%}",
                    field="rates",
                    value=rate
                ))
        
        return results
    
    def has_errors(self, results: List[ValidationResult]) -> bool:
        """
        Check if any validation result is an error.
        
        Args:
            results: List of ValidationResult objects
            
        Returns:
            True if any errors exist
        """
        for result in results:
            if not result.is_valid:
                return True
            if self.strict and result.level == ValidationLevel.WARNING:
                return True
        return False
    
    def get_error_messages(self, results: List[ValidationResult]) -> List[str]:
        """
        Extract error messages from validation results.
        
        Args:
            results: List of ValidationResult objects
            
        Returns:
            List of error message strings
        """
        messages = []
        for result in results:
            if not result.is_valid:
                messages.append(f"❌ {result.field}: {result.message}")
            elif result.level == ValidationLevel.WARNING:
                messages.append(f"⚠️ {result.field}: {result.message}")
        return messages
    
    @staticmethod
    def safe_float(value: any, default: float = 0.0) -> float:
        """
        Safely convert value to float.
        
        Args:
            value: Value to convert
            default: Default if conversion fails
            
        Returns:
            Float value
        """
        try:
            if value is None:
                return default
            return float(value)
        except (ValueError, TypeError):
            return default
    
    @staticmethod
    def clamp(value: float, min_val: float, max_val: float) -> float:
        """
        Clamp value to range.
        
        Args:
            value: Value to clamp
            min_val: Minimum value
            max_val: Maximum value
            
        Returns:
            Clamped value
        """
        return max(min_val, min(max_val, value))

