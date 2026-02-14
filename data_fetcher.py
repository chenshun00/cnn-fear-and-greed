# data_fetcher.py
import requests
from datetime import datetime
from models import MarketData

CNN_API_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"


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
        """获取VIX恐慌指数（使用AKShare，中国可访问）"""
        try:
            return self._fetch_vix_via_akshare()
        except Exception as e:
            print(f"AKShare获取VIX失败: {e}")
            return 20.0  # 默认值

    def _fetch_vix_via_akshare(self) -> float:
        """通过AKShare获取VIX指数"""
        import akshare as ak

        # 获取VIX恐慌指数数据
        df = ak.index_investing_global(country="美国", index_name="VIX恐慌指数")
        if df is not None and not df.empty:
            # 获取最新一条数据的收盘价
            latest = df.iloc[-1]
            return float(latest["收盘"])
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
