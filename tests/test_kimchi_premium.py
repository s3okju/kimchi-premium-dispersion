"""Offline checks using invented prices; no exchange data is downloaded."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parents[1] / "src"))
import kimchi_premium as kp


def s(values, start="2024-01-01", tz=None):
    return pd.Series(values, index=pd.date_range(start, periods=len(values), tz=tz), dtype=float)


def test_paper_example():
    btc = kp.kimchi_premium(s([11000]), s([10000]), s([1]))
    eth = kp.kimchi_premium(s([3060]), s([3000]), s([1]))
    assert btc.iloc[0] == pytest.approx(10)
    assert eth.iloc[0] == pytest.approx(2)
    spread = kp.premium_spread(pd.DataFrame({"BTC": btc, "ETH": eth}))
    assert spread.iloc[0] == pytest.approx(8)
    assert 11000 / 3060 * 3000 / 10000 - 1 == pytest.approx(0.0784, abs=1e-4)


def test_compounding():
    assert kp.cumulative_return(s([10, 10])).iloc[-1] == pytest.approx(21)


def test_only_common_dates_are_used():
    fx = s([1300, 1300, 1300]).drop(pd.Timestamp("2024-01-02"))
    assert len(kp.kimchi_premium(s([1, 2, 3]), s([1, 2, 3]), fx)) == 2


def test_timezone_labels_align():
    a = kp._by_utc_date(s([1, 2], tz="Asia/Seoul"))
    b = kp._by_utc_date(s([1, 2]))
    assert a.index.equals(b.index)


def test_pipeline_with_fake_exchanges(monkeypatch):
    monkeypatch.setattr(kp, "fetch_usdkrw", lambda a, b: s([1000] * 3))
    monkeypatch.setattr(kp.time, "sleep", lambda _: None)
    monkeypatch.setitem(sys.modules, "ccxt", type("C", (), {"binance": staticmethod(lambda cfg: None)}))

    def upbit(coin, a, b):
        if coin == "GONE":
            raise ValueError("delisted")
        return s([{"A": 1100, "B": 1020}[coin]] * 3)

    monkeypatch.setattr(kp, "fetch_upbit", upbit)
    monkeypatch.setattr(kp, "fetch_binance", lambda *a: s([1] * 3))
    prem, skipped = kp.collect("2024-01-01", "2024-01-04", ["A", "B", "GONE"])
    assert list(skipped) == ["GONE"]
    assert kp.premium_spread(prem).tolist() == pytest.approx([8, 8, 8])
