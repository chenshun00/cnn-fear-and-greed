# tests/test_notifier.py
from notifier import EmailNotifier
from config import EmailProvider
from models import Signal
from datetime import datetime
from unittest.mock import Mock, patch, MagicMock


def test_smtp_config_gmail():
    """测试Gmail SMTP配置"""
    config = EmailNotifier._get_smtp_config(EmailProvider.GMAIL)
    assert config["host"] == "smtp.gmail.com"
    assert config["port"] == 587


def test_smtp_config_qq():
    """测试QQ邮箱SMTP配置"""
    config = EmailNotifier._get_smtp_config(EmailProvider.QQ)
    assert config["host"] == "smtp.qq.com"
    assert config["port"] == 587


def test_format_email_subject():
    """测试邮件主题格式"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")
    subject = notifier._format_subject("加仓", 70)
    assert "加仓" in subject
    assert "70" in subject


def test_format_email_subject_without_position():
    """测试无仓位时的邮件主题格式"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")
    subject = notifier._format_subject("保持", -1)
    assert "保持" in subject
    assert "%" not in subject


def test_build_email():
    """测试构建邮件内容"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    signal = Signal(
        date=datetime(2024, 1, 15),
        fear_greed_index=65,
        vix=18.5,
        action="加仓",
        position_level=70,
        reason="市场情绪转好,VIX回落",
        sent=False
    )

    msg = notifier._build_email(signal)

    assert msg["From"] == "test@qq.com"
    assert msg["To"] == "to@qq.com"
    assert "加仓" in msg["Subject"]
    assert "70" in msg["Subject"]


def test_format_text_content():
    """测试纯文本内容格式"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    signal = Signal(
        date=datetime(2024, 1, 15),
        fear_greed_index=65,
        vix=18.5,
        action="加仓",
        position_level=70,
        reason="市场情绪转好",
        sent=False
    )

    text = notifier._format_text_content(signal)

    assert "2024-01-15" in text
    assert "65" in text
    assert "18.50" in text
    assert "加仓" in text
    assert "70%" in text
    assert "市场情绪转好" in text


def test_format_html_content():
    """测试HTML内容格式"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    signal = Signal(
        date=datetime(2024, 1, 15),
        fear_greed_index=65,
        vix=18.5,
        action="加仓",
        position_level=70,
        reason="市场情绪转好",
        sent=False
    )

    html = notifier._format_html_content(signal)

    assert "2024-01-15" in html
    assert "65" in html
    assert "18.50" in html
    assert "加仓" in html
    assert "70%" in html
    assert "市场情绪转好" in html
    assert "<!DOCTYPE html>" in html


@patch('smtplib.SMTP')
def test_send_email_success(mock_smtp):
    """测试成功发送邮件"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    # Mock SMTP server
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server

    signal = Signal(
        date=datetime(2024, 1, 15),
        fear_greed_index=65,
        vix=18.5,
        action="加仓",
        position_level=70,
        reason="市场情绪转好",
        sent=False
    )

    result = notifier.send_signal(signal)

    assert result is True
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("test@qq.com", "pass")
    mock_server.sendmail.assert_called_once()


@patch('smtplib.SMTP')
def test_send_email_failure(mock_smtp):
    """测试发送邮件失败"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    # Mock SMTP server to raise exception
    mock_smtp.return_value.__enter__.return_value.login.side_effect = Exception("认证失败")

    signal = Signal(
        date=datetime(2024, 1, 15),
        fear_greed_index=65,
        vix=18.5,
        action="加仓",
        position_level=70,
        reason="市场情绪转好",
        sent=False
    )

    result = notifier.send_signal(signal)

    assert result is False


@patch('smtplib.SMTP')
def test_send_error_email(mock_smtp):
    """测试发送错误告警邮件"""
    notifier = EmailNotifier(EmailProvider.QQ, "test@qq.com", "pass", "to@qq.com")

    # Mock SMTP server
    mock_server = MagicMock()
    mock_smtp.return_value.__enter__.return_value = mock_server

    result = notifier.send_error("测试错误信息")

    assert result is True
    mock_server.starttls.assert_called_once()
    mock_server.login.assert_called_once_with("test@qq.com", "pass")
    mock_server.sendmail.assert_called_once_with("test@qq.com", "to@qq.com", mock_server.sendmail.call_args[0][2])
