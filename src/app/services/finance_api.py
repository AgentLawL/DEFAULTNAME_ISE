"""
Finance API - Alpha Vantage / Yahoo Finance integration
"""
from typing import Dict, List
from ... import config
from .api_client import APIClient

class FinanceAPI(APIClient):
    """Finance API client for stock data"""

    def __init__(self):
        super().__init__()
        self.api_key = config.FINANCE_API_KEY
        self.base_url = config.FINANCE_API_URL

        if not self.api_key or self.api_key == "YOUR_FINANCE_KEY":
            print("⚠️  Finance API key not configured")
        else:
            print("✅ Finance API initialized with Alpha Vantage")

    def get_stock_quote(self, symbol: str) -> List[Dict]:
        """
        Get current stock quote

        Args:
            symbol: Stock ticker (e.g., "NVDA", "AAPL")

        Returns:
            List[Dict]: Formatted stock data
        """
        try:
            params = {
                "function": "GLOBAL_QUOTE",
                "symbol": symbol,
                "apikey": self.api_key
            }

            print(f"📈 Fetching stock quote for: {symbol}")
            data = self._make_request(self.base_url, params=params)

            quote = data.get("Global Quote", {})

            if not quote:
                raise Exception(f"No data found for symbol: {symbol}")

            result = {
                "type": "stock_quote",
                "symbol": quote.get("01. symbol", symbol),
                "price": float(quote.get("05. price", 0)),
                "change": float(quote.get("09. change", 0)),
                "change_percent": quote.get("10. change percent", "0%"),
                "volume": int(quote.get("06. volume", 0)),
                "latest_trading_day": quote.get("07. latest trading day", ""),
                "source": "alpha_vantage"
            }

            print(f"✅ Retrieved quote for {symbol}: ${result['price']}")
            return [result]

        except Exception as e:
            print(f"❌ Finance API error for {symbol}: {str(e)}")
            return [{
                "type": "stock_quote",
                "symbol": symbol,
                "error": str(e),
                "message": f"Could not fetch stock data for {symbol}"
            }]

    def get_multiple_quotes(self, symbols: List[str]) -> List[Dict]:
        """
        Get stock quotes for multiple symbols (for comparison)

        Args:
            symbols: List of stock tickers (e.g., ["NVDA", "AMD"])

        Returns:
            List[Dict]: List of stock data for each symbol
        """
        results = []
        for symbol in symbols:
            quote = self.get_stock_quote(symbol)
            results.extend(quote)
        return results
