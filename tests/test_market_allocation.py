from datetime import datetime
from unittest.mock import patch

import pytest

from config import Config
from main import main
from market_allocation import recommend
from models import MarketData
from notifier import EmailNotifier


@pytest.mark.parametrize(
    "fg,vix,expect",
    [
        (20, 30, (6, 4)),
        (20, 15, (5.4, 3.6)),
        (28, 22, (4.2, 2.8)),
        (40, 17, (0.3, 0.2)),
        (52, 19, (3, 2)),
        (60, 15, (2.4, 1.6)),
        (80, 12, (0, 0)),
    ],
)
def test_recommendations(fg, vix, expect):
    s = recommend(fg, vix)
    assert f"TQQQ {expect[0]:g}%" in s.reason
    assert f"SPXL {expect[1]:g}%" in s.reason
    assert "QQQ 42%" in s.reason and "SPY 28%" in s.reason
    assert float(s.reason.split("现金或短期美债 ")[1].split("%")[0]) == pytest.approx(
        30 - sum(expect)
    )
    assert s.position_level == round(70 + 3 * sum(expect))


def test_every_valid_input_sums_and_is_bounded():
    for fg in range(101):
        for vix in (1, 12, 18, 25, 40, 60):
            s = recommend(fg, vix)
            lines = s.reason.splitlines()
            weights = [float(line.split()[-1][:-1]) for line in lines[:5]]
            assert sum(weights) == pytest.approx(100)
            assert sum((weights[1], weights[3])) <= 10
            assert s.alert_key


def test_send_full_allocation_without_snapshot(capsys):
    cfg = Config(
        email_sender="test@example.com",
        email_password="x",
        email_recipient="test@example.com",
        portfolio_json="invalid and ignored",
    )
    now = datetime.now()
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all", return_value=MarketData(now, 20, 30, now)),
        patch.object(EmailNotifier, "_send_email", return_value=True) as send,
    ):
        main([])
        mail = send.call_args.args[0]
        text = mail.get_payload()[0].get_payload(decode=True).decode()
        for part in ("QQQ 42%", "TQQQ 6%", "SPY 28%", "SPXL 4%", "现金或短期美债 20%"):
            assert part in text
        assert "invalid and ignored" not in capsys.readouterr().out


def test_failure_never_sends_allocation():
    cfg = Config(email_sender="x", email_password="x", email_recipient="x")
    with (
        patch("main.Config.from_env", return_value=cfg),
        patch("main.DataFetcher.fetch_all", side_effect=ValueError("bad data")),
        patch.object(EmailNotifier, "send_error", return_value=True) as err,
        patch.object(EmailNotifier, "send_signal") as send,
        pytest.raises(RuntimeError),
    ):
        main([])
    err.assert_called_once()
    send.assert_not_called()
