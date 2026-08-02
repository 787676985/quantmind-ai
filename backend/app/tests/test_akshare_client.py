
from unittest.mock import MagicMock, patch
from app.services.data_source.akshare_client import AKShareClient


def test_akshare_client_disabled():
    with patch("app.services.data_source.akshare_client.settings.AKSHARE_ENABLED", False):
        client = AKShareClient()
        client.ak = None
        result = client.get_spot_em()
        assert result["success"] is False
        assert "not initialized" in result["error"]


@patch("app.services.data_source.akshare_client.settings.AKSHARE_ENABLED", True)
@patch("app.services.data_source.akshare_client.pd.DataFrame")
def test_akshare_client_get_spot_em(mock_dataframe):
    mock_ak = MagicMock()
    mock_ak.stock_zh_a_spot_em.return_value = MagicMock(empty=False)
    mock_ak.stock_zh_a_spot_em.return_value.to_dict.return_value = [
        {"代码": "000001", "名称": "平安银行", "市盈率-动态": "5.2"},
    ]
    mock_dataframe.return_value.empty = False

    client = AKShareClient()
    client.ak = mock_ak
    result = client.get_spot_em()

    assert result["success"] is True
    assert len(result["data"]) == 1
    assert result["data"][0]["代码"] == "000001"
