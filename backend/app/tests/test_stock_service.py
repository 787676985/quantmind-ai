
from unittest.mock import MagicMock, patch
from datetime import date
from sqlalchemy.orm import Session
from app.models.stock import Stock
from app.services.stock_service import StockService, _parse_date, _ts_code_to_market


def test_parse_date():
    assert _parse_date("20240101") == date(2024, 1, 1)
    assert _parse_date("2024-01-01") == date(2024, 1, 1)
    assert _parse_date(None) is None
    assert _parse_date("") is None


def test_ts_code_to_market():
    assert _ts_code_to_market("000001.SZ") == "SZ"
    assert _ts_code_to_market("600000.SH") == "SH"


@patch("app.services.stock_service.TushareClient")
def test_sync_stock_list_upsert(mock_client_class):
    mock_client = MagicMock()
    mock_client.get_stock_list.return_value = {
        "success": True,
        "data": [
            {
                "ts_code": "000001.SZ",
                "symbol": "000001",
                "name": "平安银行",
                "industry": "银行",
                "list_date": "19910403",
                "delist_date": None,
            }
        ],
        "error": None,
    }
    mock_client_class.return_value = mock_client

    mock_db = MagicMock(spec=Session)
    service = StockService(db=mock_db)
    result = service.sync_stock_list()

    assert result["success"] is True
    assert result["data"]["count"] == 1
    mock_db.execute.assert_called_once()
    mock_db.commit.assert_called_once()
