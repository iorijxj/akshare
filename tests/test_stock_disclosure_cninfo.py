"""巨潮公告查询：三板股票（退市后转到三板的代码，如 400001）也能按代码取到公告。"""

import pytest

from akshare.stock.finance import stock_disclosure_cninfo as cninfo

THIRD_BOARD_LIST = {
    "stockList": [{"code": "400001", "orgId": "9900000001", "zwjc": "示例3"}]
}
MAIN_BOARD_LIST = {
    "stockList": [{"code": "000001", "orgId": "gssz0000001", "zwjc": "平安银行"}]
}
ANNOUNCEMENT = {
    "secCode": "400001",
    "secName": "示例3",
    "announcementTitle": "关于股票转让方式变更的公告",
    "announcementTime": 1797955200000,
    "announcementId": "1220000001",
    "orgId": "9900000001",
}


class Response:
    def __init__(self, payload: dict):
        self._payload = payload

    def json(self) -> dict:
        return self._payload


@pytest.fixture
def posted(monkeypatch) -> list:
    getattr(cninfo, "__get_stock_json").cache_clear()
    payloads = []

    def fake_get(url, **kwargs):
        name = url.rsplit("/", 1)[-1]
        return Response(
            THIRD_BOARD_LIST if name == "gfzr_stock.json" else MAIN_BOARD_LIST
        )

    def fake_post(url, data=None, **kwargs):
        payloads.append(dict(data))
        return Response({"totalAnnouncement": 1, "announcements": [ANNOUNCEMENT]})

    monkeypatch.setattr(cninfo.http, "get", fake_get)
    monkeypatch.setattr(cninfo.http, "post", fake_post)
    yield payloads
    getattr(cninfo, "__get_stock_json").cache_clear()


def test_third_board_symbol_is_looked_up_in_its_own_list(posted):
    df = cninfo.stock_zh_a_disclosure_report_cninfo(
        symbol="400001", market="三板", start_date="20250101", end_date="20261223"
    )
    assert df["代码"].tolist() == ["400001"]
    assert df["公告标题"].tolist() == ["关于股票转让方式变更的公告"]
    assert posted[0]["stock"] == "400001,9900000001"


def test_third_board_symbol_is_queried_without_the_empty_third_column(posted):
    # 2026-12-23 实测：column=third 不带任何条件也查不到公告，指定股票且不限栏目才有
    cninfo.stock_zh_a_disclosure_report_cninfo(
        symbol="400001", market="三板", start_date="20250101", end_date="20261223"
    )
    assert {payload["column"] for payload in posted} == {""}


def test_third_board_symbol_missing_from_the_list_raises_key_error(posted):
    with pytest.raises(KeyError):
        cninfo.stock_zh_a_disclosure_report_cninfo(symbol="400999", market="三板")


def test_main_board_query_keeps_its_column(posted):
    cninfo.stock_zh_a_disclosure_report_cninfo(symbol="000001", market="沪深京")
    assert posted[0]["stock"] == "000001,gssz0000001"
    assert {payload["column"] for payload in posted} == {"szse"}
