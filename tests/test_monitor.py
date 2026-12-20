import json
import sqlite3
from datetime import datetime
from unittest.mock import patch

import pytest

from analyzer import StrategyAnalyzer
from config import Config, StorageMode
from data_fetcher import DataFetcher
from main import main, should_notify
from models import MarketData
from notifier import EmailNotifier
from storage import DataStorage


@pytest.mark.parametrize(
    "bad",
    [None, {}, {"score": None}, {"score": 101}, {"score": -0.1}, {"score": True}, {"score": "nan"}],
)
def test_missing_or_invalid_fg(bad):
    with pytest.raises(ValueError):
        DataFetcher()._parse_fear_greed_index({"fear_and_greed": bad})


def test_valid_readings_unchanged():
    assert DataFetcher()._parse_fear_greed_index({"fear_and_greed": {"score": 25.95}}) == 25
    with patch("data_fetcher.requests.get") as get:
        get.return_value.text = '<div class="QuoteStrip-lastPrice">18.52</div>'
        assert DataFetcher().get_vix() == 18.52


@pytest.mark.parametrize("bad", [-1, 0, float("inf"), float("nan")])
def test_vix_missing_never_triggers_signal(bad):
    with (
        patch.object(DataFetcher, "get_fear_greed_index", return_value=15),
        patch.object(DataFetcher, "get_vix", return_value=bad),
        pytest.raises(ValueError),
    ):
        DataFetcher().fetch_all()
    for method in (StrategyAnalyzer().monitor, StrategyAnalyzer().analyze):
        with pytest.raises(ValueError):
            method(20, bad)


def test_sqlite_upgrade_and_dedupe(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with sqlite3.connect("old.db") as conn:
        conn.execute("""CREATE TABLE signals(id INTEGER PRIMARY KEY, date DATE,
            fear_greed_index INTEGER, vix REAL, action TEXT, position_level INTEGER,
            reason TEXT, sent BOOLEAN DEFAULT 0, created_at DATETIME DEFAULT CURRENT_TIMESTAMP)""")
        conn.execute("""INSERT INTO signals VALUES
            (1, '2020-05-01', 30, 20, '加仓', 70, '', 1, CURRENT_TIMESTAMP)""")
    storage = DataStorage(StorageMode.SQLITE, "old.db")
    assert storage.get_latest_signal().alert_key == ""
    a = StrategyAnalyzer()
    first = a.monitor(20, 26)
    assert should_notify(first, storage)
    first.sent = True
    storage.save_signal(first)
    storage.save_signal(a.monitor(60, 19))  # latest unsent must not suppress a retry
    assert not should_notify(a.monitor(19, 27), storage)
    assert should_notify(a.monitor(19, 40), storage)
    assert should_notify(a.monitor(60, 19), storage)
    assert should_notify(a.analyze(20, 26), storage)
    assert should_notify(a.monitor(19, 27), DataStorage(StorageMode.MEMORY))


def test_offline_preview_is_read_only(tmp_path, capsys):
    cfg = Config(
        storage_mode=StorageMode.SQLITE, db_path=str(tmp_path / "test.db"), strategy_mode="guarded"
    )
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all") as fetch,
        patch("smtplib.SMTP") as smtp,
    ):
        main(["--dry-run", "--fg", "20", "--vix", "41"])
        result = capsys.readouterr().out
        assert "极度恐慌" in result and "满仓" not in result and "-1%" not in result
        fetch.assert_not_called()
        smtp.assert_not_called()
        assert not (tmp_path / "test.db").exists()
        main(["--mode", "legacy", "--dry-run", "--fg", "20", "--vix", "41"])
        assert "满仓" in capsys.readouterr().out


@pytest.mark.parametrize("args", [["--fg", "20", "--vix", "30"], ["--dry-run", "--vix", "30"]])
def test_offline_inputs_cannot_be_sent(args):
    with pytest.raises(SystemExit):
        main(args)


def test_portfolio_email_and_privacy(tmp_path, capsys):
    now = datetime.now()
    from zoneinfo import ZoneInfo

    d = datetime.now(ZoneInfo("America/New_York")).date().isoformat()
    secret = json.dumps(
        {
            "as_of": d,
            "goal": 18000,
            "floor": 8000,
            "accounts": {"private": {"cash": 2000, "positions": {"ABC": 9000}}},
        }
    )
    cfg = Config(
        storage_mode=StorageMode.SQLITE,
        db_path=str(tmp_path / "db"),
        email_sender="test@example.org",
        email_recipient="test@example.org",
        email_password="secret",
        portfolio_json=secret,
        strategy_mode="guarded",
    )
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all", return_value=MarketData(now, 20, 41, now)),
        patch.object(EmailNotifier, "_send_email", return_value=True) as send,
    ):
        main([])
        main([])
        send.assert_called_once()
        msg = send.call_args.args[0]
        assert "满仓" not in msg["Subject"]
        for part in msg.get_payload():
            text = part.get_payload(decode=True).decode()
            assert "11,000.00" in text and "单股" in text
            assert "private" not in text
        assert "11,000" not in capsys.readouterr().out


def test_stale_portfolio_fails_closed():
    cfg = Config(
        email_sender="a",
        email_recipient="b",
        email_password="secret",
        portfolio_json='{"as_of":"2000-01-01","floor":1,"goal":3,"accounts":{}}',
        strategy_mode="guarded",
    )
    now = datetime.now()
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all", return_value=MarketData(now, 10, 40, now)),
        patch.object(EmailNotifier, "send_signal") as send,
        patch.object(EmailNotifier, "send_error") as alarm,
        pytest.raises(RuntimeError),
    ):
        main([])
    alarm.assert_called_once()
    send.assert_not_called()


def test_mail_failure_is_retryable(tmp_path):
    cfg = Config(
        storage_mode=StorageMode.SQLITE,
        db_path=str(tmp_path / "db"),
        email_sender="a",
        email_password="test",
        email_recipient="b",
    )
    now = datetime.now()
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all", return_value=MarketData(now, 50, 19, now)),
        patch.object(EmailNotifier, "send_signal", side_effect=[False, True]) as send,
    ):
        with pytest.raises(RuntimeError, match="邮件未发送成功"):
            main([])
        assert DataStorage(cfg.storage_mode, cfg.db_path).get_latest_signal() is None
        main([])
        assert send.call_count == 2
        assert DataStorage(cfg.storage_mode, cfg.db_path).get_latest_signal().sent
