# tests/test_data_fetcher.py
import pytest
from unittest.mock import patch, Mock
import pandas as pd
from data_fetcher import DataFetcher


def test_parse_fear_greed_index():
    """测试解析恐慌贪婪指数"""
    fetcher = DataFetcher()
    mock_response = Mock()
    mock_response.json.return_value = {
        "fear_and_greed": {
            "score": 45
        }
    }
    with patch.object(fetcher, '_fetch_cnn_data', return_value=mock_response):
        result = fetcher.get_fear_greed_index()
        assert 0 <= result <= 100


def test_fear_greed_index_bounds():
    """测试恐慌贪婪指数边界值"""
    fetcher = DataFetcher()
    mock_data = {"fear_and_greed": {"score": 75}}
    result = fetcher._parse_fear_greed_index(mock_data)
    assert result == 75


def test_vix_via_akshare():
    """测试通过AKShare获取VIX指数"""
    fetcher = DataFetcher()

    # 模拟AKShare返回的DataFrame
    mock_df = pd.DataFrame({
        "日期": ["2026-02-13"],
        "收盘": [22.5]
    })

    with patch('data_fetcher.ak.index_investing_global', return_value=mock_df):
        result = fetcher._fetch_vix_via_akshare()
        assert result == 22.5


def test_vix_positive():
    """测试VIX指数为正数"""
    fetcher = DataFetcher()

    mock_df = pd.DataFrame({
        "日期": ["2026-02-13"],
        "收盘": [15.0]
    })

    with patch('data_fetcher.ak.index_investing_global', return_value=mock_df):
        result = fetcher._fetch_vix_via_akshare()
        assert result > 0


def test_vix_fallback_on_error():
    """测试VIX获取失败时返回默认值"""
    fetcher = DataFetcher()

    with patch('data_fetcher.ak.index_investing_global', side_effect=Exception("API Error")):
        result = fetcher.get_vix()
        assert result == 20.0  # 默认值
