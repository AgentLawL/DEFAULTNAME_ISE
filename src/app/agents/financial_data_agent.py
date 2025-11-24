"""
Financial Data Agent - Historical Stock Data with yfinance

Handles multi-day stock data queries using Yahoo Finance API
CRITICAL: Returns real historical OHLC data for specified time periods
"""
from typing import Dict, Any, List, Optional
from datetime import datetime, timedelta
from .base import AgentBase, AgentResult
import yfinance as yf


class FinancialDataAgent(AgentBase):
    """
    Agent for retrieving historical stock data

    Uses yfinance (Yahoo Finance) for free historical data
    NO mock data - only real market data

    Supports:
    - Multi-day historical data (OHLC + Volume)
    - Time periods: 5d, 1mo, 1y, etc.
    - Statistics calculation (net change, highs, lows, averages)
    """

    def __init__(self):
        super().__init__()

    @property
    def agent_name(self) -> str:
        return "FinancialDataAgent"

    @property
    def agent_type(self) -> str:
        return "tool"

    @property
    def capabilities(self) -> List[str]:
        return [
            "historical_stock_data",
            "multi_day_prices",
            "ohlc_data",
            "stock_statistics",
            "financial_analysis"
        ]

    async def execute(self, input_data: Dict[str, Any]) -> AgentResult:
        """
        Execute historical stock data retrieval

        Args:
            input_data: {
                "symbol": str,  # Stock ticker (e.g., "NVDA", "AAPL")
                "period": str,  # Time period (e.g., "5d", "1mo", "1y")
                "interval": str (optional, default="1d")  # Data interval
            }

        Returns:
            AgentResult with historical data including:
            - Daily OHLC prices
            - Period statistics
            - Volume data
        """
        try:
            self.validate_input(input_data)

            symbol = input_data["symbol"]
            period = input_data.get("period", "5d")
            interval = input_data.get("interval", "1d")

            print(f"📊 FinancialDataAgent executing: {symbol} for {period}")

            # Get historical data
            historical_data = self._get_historical_data(symbol, period, interval)

            if not historical_data or len(historical_data["daily_data"]) == 0:
                return AgentResult(
                    agent_name=self.agent_name,
                    success=False,
                    data=[],
                    has_real_data=False,
                    error=f"No historical data available for {symbol}",
                    metadata={"symbol": symbol, "period": period}
                )

            result = AgentResult(
                agent_name=self.agent_name,
                success=True,
                data=[historical_data],
                has_real_data=True,
                metadata={
                    "symbol": symbol,
                    "period": period,
                    "interval": interval,
                    "num_days": len(historical_data["daily_data"])
                }
            )

            self.execution_history.append(result)
            print(f"✅ FinancialDataAgent retrieved {len(historical_data['daily_data'])} days of data")

            return result

        except Exception as e:
            return self.handle_error(e, input_data)

    def _get_historical_data(
        self,
        symbol: str,
        period: str,
        interval: str
    ) -> Optional[Dict[str, Any]]:
        """
        Get historical stock data using yfinance

        Args:
            symbol: Stock ticker symbol
            period: Time period (5d, 1mo, 1y, etc.)
            interval: Data interval (1d, 1h, etc.)

        Returns:
            Dictionary with:
            - symbol: str
            - period: str
            - daily_data: List of daily OHLC data points
            - statistics: Period statistics
        """
        try:
            # Create ticker object
            ticker = yf.Ticker(symbol)

            # Get historical data
            hist = ticker.history(period=period, interval=interval)

            if hist.empty:
                print(f"❌ No data returned from Yahoo Finance for {symbol}")
                return None

            # Convert to daily data points
            daily_data = []
            for date, row in hist.iterrows():
                daily_data.append({
                    "date": date.strftime("%Y-%m-%d"),
                    "day_of_week": date.strftime("%A"),
                    "open": round(float(row["Open"]), 2),
                    "high": round(float(row["High"]), 2),
                    "low": round(float(row["Low"]), 2),
                    "close": round(float(row["Close"]), 2),
                    "volume": int(row["Volume"]),
                    "change": round(float(row["Close"] - row["Open"]), 2),
                    "change_percent": round(
                        ((row["Close"] - row["Open"]) / row["Open"]) * 100, 2
                    ) if row["Open"] != 0 else 0.0
                })

            # Calculate period statistics
            if len(daily_data) > 0:
                start_price = daily_data[0]["open"]
                end_price = daily_data[-1]["close"]
                all_highs = [d["high"] for d in daily_data]
                all_lows = [d["low"] for d in daily_data]
                all_closes = [d["close"] for d in daily_data]
                total_volume = sum(d["volume"] for d in daily_data)

                statistics = {
                    "start_price": start_price,
                    "end_price": end_price,
                    "net_change": round(end_price - start_price, 2),
                    "net_change_percent": round(
                        ((end_price - start_price) / start_price) * 100, 2
                    ) if start_price != 0 else 0.0,
                    "highest": round(max(all_highs), 2),
                    "lowest": round(min(all_lows), 2),
                    "average_close": round(sum(all_closes) / len(all_closes), 2),
                    "total_volume": total_volume,
                    "num_days": len(daily_data)
                }
            else:
                statistics = {}

            return {
                "symbol": symbol,
                "period": period,
                "interval": interval,
                "daily_data": daily_data,
                "statistics": statistics
            }

        except Exception as e:
            print(f"❌ Error fetching historical data: {e}")
            return None

    def validate_input(self, input_data: Dict[str, Any]) -> bool:
        """Validate financial data agent input"""
        super().validate_input(input_data)

        if "symbol" not in input_data:
            raise ValueError("Input must contain 'symbol' field")

        if not isinstance(input_data["symbol"], str):
            raise ValueError("Symbol must be a string")

        if len(input_data["symbol"].strip()) == 0:
            raise ValueError("Symbol cannot be empty")

        # Validate period format if provided
        if "period" in input_data:
            period = input_data["period"]
            valid_periods = ["1d", "5d", "1mo", "3mo", "6mo", "1y", "2y", "5y", "10y", "ytd", "max"]
            if period not in valid_periods:
                # Check if it's a custom format like "7d" or "2mo"
                import re
                if not re.match(r'^\d+[dmo]$', period) and period not in valid_periods:
                    raise ValueError(f"Invalid period format: {period}")

        return True
