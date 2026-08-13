from ingestion.adapters.base import normalize_key


def test_normalize_key_vietnamese():
    assert normalize_key("Doanh thu thuần") == "revenue"
    assert normalize_key("Lợi nhuận gộp") == "gross_profit"
    assert normalize_key("ROE") == "roe"
    assert normalize_key("P/E") == "pe"
