# data_fetcher.py
import re
from datetime import datetime
from math import isfinite

import requests

from models import MarketData

CNN_API_URL = "https://production.dataviz.cnn.io/index/fearandgreed/graphdata"
VIX_WEB_URL = "https://www.cnbc.com/quotes/.VIX"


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
        block = data.get("fear_and_greed") if isinstance(data, dict) else None
        raw = block.get("score") if isinstance(block, dict) else None
        if type(raw) not in (int, float, str):
            raise ValueError("CNN 未返回有效的 score")
        score = float(raw)
        if not isfinite(score) or not 0 <= score <= 100:
            raise ValueError("CNN score 越界")
        return int(score)

    def get_vix(self) -> float:
        """获取VIX恐慌指数（网页抓取方式）"""
        try:
            return self._fetch_vix_from_web()
        except Exception as e:  # noqa: BLE001 - 保留 get_vix 旧接口，fetch_all 拒绝负数
            print(f"获取VIX失败: {e}")
            return -1.0  # 默认值（获取失败）

    def _fetch_vix_from_web(self) -> float:
        """从网页抓取VIX指数"""
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

        # 尝试从 CNBC 获取
        response = requests.get(VIX_WEB_URL, headers=headers, timeout=30)
        response.raise_for_status()

        # 从 HTML 中提取 VIX 值
        # CNBC 页面中 VIX 值通常在特定格式的 HTML 元素中
        html = response.text

        # 尝试多种匹配模式
        patterns = [
            r'"quotePrice"\s*:\s*"([\d.]+)"',
            r'"livePrice"\s*:\s*"([\d.]+)"',
            r'data-quote-price="([\d.]+)"',
            r'class="QuoteStrip-lastPrice[^"]*"[^>]*>([\d.]+)',
        ]

        for pattern in patterns:
            match = re.search(pattern, html)
            if match:
                return float(match.group(1))

        # 如果上述模式都不匹配，尝试更通用的搜索
        # 查找类似 "VIX" 后面跟着数字的模式
        vix_pattern = r'(?:VIX|volatility)[^\d]*(\d{1,2}\.\d{2})'
        match = re.search(vix_pattern, html, re.IGNORECASE)
        if match:
            return float(match.group(1))

        raise ValueError("无法从网页解析VIX值")

    def fetch_all(self) -> MarketData:
        """获取所有数据"""
        now = datetime.now()
        fg = self.get_fear_greed_index()
        vix = self.get_vix()
        if not isfinite(vix) or vix <= 0:
            raise ValueError("VIX 暂不可用，本次不生成信号")
        return MarketData(
            date=now,
            fear_greed_index=fg,
            vix=vix,
            created_at=now,
        )
