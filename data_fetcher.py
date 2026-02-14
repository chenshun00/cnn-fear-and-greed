# data_fetcher.py
import requests
from datetime import datetime
from models import MarketData

CNN_API_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
YAHOO_FINANCE_VIX_URL = "https://query1.finance.yahoo.com/v8/finance/chart/%5EVIX"


class DataFetcher:
    """获取CNN恐慌贪婪指数和VIX数据"""

    def get_fear_greed_index(self) -> int:
        """从CNN获取恐慌贪婪指数 (0-100)"""
        response = self._fetch_cnn_data()
        data = response.json()
        return self._parse_fear_greed_index(data)

    def _fetch_cnn_data(self) -> requests.Response:
        """获取CNN原始数据"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        response = requests.get(CNN_API_URL, headers=headers, timeout=30)
        response.raise_for_status()
        return response

    def _parse_fear_greed_index(self, data: dict) -> int:
        """解析恐慌贪婪指数"""
        score = data.get("fear_and_greed", {}).get("score", 50)
        return int(score)

    def get_vix(self) -> float:
        """获取VIX恐慌指数"""
        response = self._fetch_vix_data()
        data = response.json()
        return self._parse_vix(data)

    def _fetch_vix_data(self) -> requests.Response:
        """获取VIX原始数据"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        params = {"interval": "1d", "range": "1d"}
        response = requests.get(
            YAHOO_FINANCE_VIX_URL, headers=headers, params=params, timeout=30
        )
        response.raise_for_status()
        return response

    def _parse_vix(self, data: dict) -> float:
        """解析VIX指数"""
        try:
            result = data.get("chart", {}).get("result", [{}])[0]
            price = result.get("meta", {}).get("regularMarketPrice", 20.0)
            return float(price)
        except (KeyError, IndexError, TypeError):
            return 20.0  # 默认值

    def fetch_all(self) -> MarketData:
        """获取所有数据"""
        now = datetime.now()
        return MarketData(
            date=now,
            fear_greed_index=self.get_fear_greed_index(),
            vix=self.get_vix(),
            created_at=now,
        )
