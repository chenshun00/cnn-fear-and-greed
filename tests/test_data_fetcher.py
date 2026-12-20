# tests/test_data_fetcher.py
from unittest.mock import Mock, patch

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


def test_vix_fallback_on_error():
    """测试VIX获取失败时返回默认值"""
    fetcher = DataFetcher()

    with patch.object(fetcher, '_fetch_vix_from_web', side_effect=Exception("Network Error")):
        result = fetcher.get_vix()
        assert result == -1.0  # 默认值（获取失败）


def test_parse_vix_from_html():
    with patch("data_fetcher.requests.get") as get:
        get.return_value.text = '<script>{"quotePrice":"23.70"}</script>'
        assert DataFetcher().get_vix() == 23.70
        get.return_value.raise_for_status.assert_called_once()
