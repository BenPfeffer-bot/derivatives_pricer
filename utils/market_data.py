"""
Market Data Fetching Utilities.

Provides functionality to fetch real-time and historical market data
using yfinance and other data sources.
"""
import numpy as np
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import datetime, timedelta
import warnings

try:
    import yfinance as yf
    YFINANCE_AVAILABLE = True
except ImportError:
    YFINANCE_AVAILABLE = False
    warnings.warn("yfinance not installed. Real market data features disabled.")


@dataclass
class StockData:
    """Container for stock market data."""
    symbol: str
    price: float
    change: float
    change_pct: float
    volume: int
    high_52w: float
    low_52w: float
    dividend_yield: float
    market_cap: float


@dataclass
class OptionChainData:
    """Container for option chain data."""
    symbol: str
    expiration_dates: List[str]
    calls: pd.DataFrame
    puts: pd.DataFrame


class MarketDataFetcher:
    """
    Fetches market data from various sources.
    
    Primary source is yfinance for stock and options data.
    Includes fallback demo data for offline use.
    """
    
    def __init__(self, use_cache: bool = True):
        """
        Initialize the market data fetcher.
        
        Args:
            use_cache: Whether to cache fetched data
        """
        self.use_cache = use_cache
        self._cache = {}
        self._cache_time = {}
        self.cache_duration = timedelta(minutes=5)
    
    def get_stock_data(self, symbol: str) -> Optional[StockData]:
        """
        Fetch current stock data for a symbol.
        
        Args:
            symbol: Stock ticker symbol
            
        Returns:
            StockData object or None if unavailable
        """
        if not YFINANCE_AVAILABLE:
            return self._get_demo_stock_data(symbol)
        
        # Check cache
        cache_key = f"stock_{symbol}"
        if self._is_cached(cache_key):
            return self._cache[cache_key]
        
        try:
            ticker = yf.Ticker(symbol)
            info = ticker.info
            
            data = StockData(
                symbol=symbol,
                price=info.get('regularMarketPrice', info.get('currentPrice', 0)),
                change=info.get('regularMarketChange', 0),
                change_pct=info.get('regularMarketChangePercent', 0),
                volume=info.get('regularMarketVolume', 0),
                high_52w=info.get('fiftyTwoWeekHigh', 0),
                low_52w=info.get('fiftyTwoWeekLow', 0),
                dividend_yield=info.get('dividendYield', 0) or 0,
                market_cap=info.get('marketCap', 0)
            )
            
            self._set_cache(cache_key, data)
            return data
            
        except Exception as e:
            warnings.warn(f"Error fetching data for {symbol}: {e}")
            return self._get_demo_stock_data(symbol)
    
    def get_historical_prices(
        self,
        symbol: str,
        period: str = "1y",
        interval: str = "1d"
    ) -> Optional[pd.DataFrame]:
        """
        Fetch historical price data.
        
        Args:
            symbol: Stock ticker symbol
            period: Time period (1d, 5d, 1mo, 3mo, 6mo, 1y, 2y, 5y, max)
            interval: Data interval (1m, 2m, 5m, 15m, 30m, 60m, 1d, 1wk, 1mo)
            
        Returns:
            DataFrame with OHLCV data
        """
        if not YFINANCE_AVAILABLE:
            return self._get_demo_historical_data(symbol, period)
        
        cache_key = f"hist_{symbol}_{period}_{interval}"
        if self._is_cached(cache_key):
            return self._cache[cache_key]
        
        try:
            ticker = yf.Ticker(symbol)
            hist = ticker.history(period=period, interval=interval)
            
            self._set_cache(cache_key, hist)
            return hist
            
        except Exception as e:
            warnings.warn(f"Error fetching historical data for {symbol}: {e}")
            return self._get_demo_historical_data(symbol, period)
    
    def get_option_chain(
        self,
        symbol: str,
        expiration: str = None
    ) -> Optional[OptionChainData]:
        """
        Fetch option chain data for a symbol.
        
        Args:
            symbol: Stock ticker symbol
            expiration: Expiration date (YYYY-MM-DD format)
            
        Returns:
            OptionChainData object
        """
        if not YFINANCE_AVAILABLE:
            return self._get_demo_option_chain(symbol)
        
        try:
            ticker = yf.Ticker(symbol)
            
            # Get available expiration dates
            expirations = list(ticker.options)
            
            if not expirations:
                return self._get_demo_option_chain(symbol)
            
            # Use first expiration if none specified
            if expiration is None:
                expiration = expirations[0]
            
            # Get option chain
            opt = ticker.option_chain(expiration)
            
            return OptionChainData(
                symbol=symbol,
                expiration_dates=expirations,
                calls=opt.calls,
                puts=opt.puts
            )
            
        except Exception as e:
            warnings.warn(f"Error fetching options for {symbol}: {e}")
            return self._get_demo_option_chain(symbol)
    
    def calculate_historical_volatility(
        self,
        symbol: str,
        period: str = "1y",
        window: int = 252
    ) -> float:
        """
        Calculate historical volatility from price data.
        
        Args:
            symbol: Stock ticker symbol
            period: Time period for data
            window: Rolling window for calculation
            
        Returns:
            Annualized volatility
        """
        hist = self.get_historical_prices(symbol, period)
        
        if hist is None or len(hist) < 2:
            return 0.20  # Default 20% volatility
        
        # Calculate log returns
        log_returns = np.log(hist['Close'] / hist['Close'].shift(1)).dropna()
        
        # Annualized volatility
        volatility = log_returns.std() * np.sqrt(252)
        
        return volatility
    
    def get_risk_free_rate(self) -> float:
        """
        Get current risk-free rate approximation.
        
        Uses 13-week Treasury bill rate as proxy.
        
        Returns:
            Risk-free rate as decimal
        """
        if not YFINANCE_AVAILABLE:
            return 0.05  # Default 5%
        
        try:
            # Try to get Treasury yield
            tnx = yf.Ticker("^TNX")  # 10-year Treasury
            info = tnx.info
            rate = info.get('regularMarketPrice', 5.0) / 100
            return rate
        except:
            return 0.05
    
    def _is_cached(self, key: str) -> bool:
        """Check if cached data is still valid."""
        if not self.use_cache:
            return False
        if key not in self._cache:
            return False
        if datetime.now() - self._cache_time.get(key, datetime.min) > self.cache_duration:
            return False
        return True
    
    def _set_cache(self, key: str, data):
        """Set cache entry."""
        if self.use_cache:
            self._cache[key] = data
            self._cache_time[key] = datetime.now()
    
    def _get_demo_stock_data(self, symbol: str) -> StockData:
        """Generate demo stock data for offline use."""
        np.random.seed(hash(symbol) % 2**32)
        base_price = 100 + np.random.randn() * 50
        
        return StockData(
            symbol=symbol,
            price=max(10, base_price),
            change=np.random.randn() * 2,
            change_pct=np.random.randn() * 2,
            volume=int(np.random.uniform(1e6, 1e8)),
            high_52w=base_price * 1.3,
            low_52w=base_price * 0.7,
            dividend_yield=np.random.uniform(0, 0.04),
            market_cap=np.random.uniform(1e9, 1e12)
        )
    
    def _get_demo_historical_data(
        self,
        symbol: str,
        period: str
    ) -> pd.DataFrame:
        """Generate demo historical data."""
        np.random.seed(hash(symbol) % 2**32)
        
        # Determine number of days
        period_days = {
            '1mo': 22, '3mo': 66, '6mo': 126,
            '1y': 252, '2y': 504, '5y': 1260
        }
        n_days = period_days.get(period, 252)
        
        # Generate price series
        dates = pd.date_range(end=datetime.now(), periods=n_days, freq='B')
        
        # Random walk for prices
        returns = np.random.randn(n_days) * 0.02
        prices = 100 * np.exp(np.cumsum(returns))
        
        df = pd.DataFrame({
            'Open': prices * (1 + np.random.randn(n_days) * 0.01),
            'High': prices * (1 + np.abs(np.random.randn(n_days)) * 0.02),
            'Low': prices * (1 - np.abs(np.random.randn(n_days)) * 0.02),
            'Close': prices,
            'Volume': np.random.uniform(1e6, 1e8, n_days).astype(int)
        }, index=dates)
        
        return df
    
    def _get_demo_option_chain(self, symbol: str) -> OptionChainData:
        """Generate demo option chain data."""
        np.random.seed(hash(symbol) % 2**32)
        
        # Generate expiration dates
        today = datetime.now()
        expirations = [
            (today + timedelta(days=d)).strftime('%Y-%m-%d')
            for d in [7, 14, 30, 60, 90, 180, 365]
        ]
        
        # Generate strikes around ATM
        spot = 100
        strikes = np.arange(80, 125, 5)
        
        # Generate call prices
        calls_data = []
        puts_data = []
        
        for strike in strikes:
            # Simple approximation
            moneyness = spot / strike
            time_value = 5 * np.random.uniform(0.8, 1.2)
            
            call_price = max(spot - strike, 0) + time_value * moneyness
            put_price = max(strike - spot, 0) + time_value / moneyness
            
            calls_data.append({
                'strike': strike,
                'lastPrice': call_price,
                'bid': call_price * 0.95,
                'ask': call_price * 1.05,
                'volume': int(np.random.uniform(100, 10000)),
                'openInterest': int(np.random.uniform(1000, 100000)),
                'impliedVolatility': np.random.uniform(0.15, 0.35)
            })
            
            puts_data.append({
                'strike': strike,
                'lastPrice': put_price,
                'bid': put_price * 0.95,
                'ask': put_price * 1.05,
                'volume': int(np.random.uniform(100, 10000)),
                'openInterest': int(np.random.uniform(1000, 100000)),
                'impliedVolatility': np.random.uniform(0.15, 0.35)
            })
        
        return OptionChainData(
            symbol=symbol,
            expiration_dates=expirations,
            calls=pd.DataFrame(calls_data),
            puts=pd.DataFrame(puts_data)
        )

