
from unittest.mock import MagicMock, patch
from app.services.data_source.tushare_client import TushareClient


def test_tushare_client_without_token():
    client = TushareClient()
    client.pro = None
    result = client.get_stock_list()
    assert result["success"] is False
    assert "not initialized" in result["error"]


@patch("app.services.data_source.tushare_client.ts.set_token")
@patch("app.services.data_source.tushare_client.ts.pro_api")
def test_tushare_client_get_stock_list(mock_pro_api, mock_set_token):
    mock_pro = MagicMock()
    mock_df = MagicMock()
    mock_df.__len__ = MagicMock(return_value=2)
    mock_df.to_dict.return_value = [
        {"ts_code": "000001.SZ", "symbol": "000001", "name": "平安银行"},
        {"ts_code": "600000.SH", "symbol": "600000", "name": "浦发银行"},
    ]
    mock_pro.stock_basic.return_value = mock_df
    mock_pro_api.return_value = mock_pro

    client = TushareClient()
    result = client.get_stock_list()

    assert result["success"] is True
    assert len(result["data"]) == 2
    assert result["data"][0]["ts_code"] == "000001.SZ"
