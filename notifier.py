# notifier.py
import smtplib
import ssl
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from html import escape
from typing import ClassVar

from config import EmailProvider
from models import Signal


class EmailNotifier:
    """邮件通知服务"""

    SMTP_CONFIGS: ClassVar[dict] = {
        EmailProvider.GMAIL: {
            "host": "smtp.gmail.com",
            "port": 587,
        },
        EmailProvider.QQ: {
            "host": "smtp.qq.com",
            "port": 587,
        }
    }

    def __init__(self, provider: EmailProvider, sender: str,
                 password: str, recipient: str):
        self.provider = provider
        self.sender = sender
        self.password = password
        self.recipient = recipient
        self.config = self._get_smtp_config(provider)

    @classmethod
    def _get_smtp_config(cls, provider: EmailProvider) -> dict:
        """获取SMTP配置"""
        return cls.SMTP_CONFIGS.get(provider, cls.SMTP_CONFIGS[EmailProvider.QQ])

    def send_signal(self, signal: Signal) -> bool:
        """发送交易信号邮件"""
        msg = self._build_email(signal)
        return self._send_email(msg)

    def _format_subject(self, action: str, position: int) -> str:
        """格式化邮件主题"""
        if position >= 0:
            return f"【仓位提醒】建议{action}至{position}%"
        return f"【仓位提醒】建议{action}"

    def _build_email(self, signal: Signal) -> MIMEMultipart:
        """构建邮件内容"""
        msg = MIMEMultipart("alternative")
        msg["From"] = self.sender
        msg["To"] = self.recipient
        if signal.alert_key:
            msg["Subject"] = f"【市场与风险提醒】{signal.action}"
        else:
            msg["Subject"] = self._format_subject(signal.action, signal.position_level)

        text = self._format_text_content(signal)
        html = self._format_html_content(signal)

        msg.attach(MIMEText(text, "plain", "utf-8"))
        msg.attach(MIMEText(html, "html", "utf-8"))

        return msg

    def _format_text_content(self, signal: Signal) -> str:
        """格式化纯文本内容"""
        date_str = signal.date.strftime("%Y-%m-%d")
        position_str = f"{signal.position_level}%" if signal.position_level >= 0 else "保持当前"

        if signal.alert_key:
            return (f"市场监控 ({date_str})\nCNN 恐慌贪婪指数 {signal.fear_greed_index}"
                    f" · VIX {signal.vix:.2f}\n{signal.action}\n\n{signal.reason}\n"
                    "\n仅供人工复核，未执行任何交易。")
        return f"""市场指标 ({date_str})
=====================================
恐慌贪婪指数: {signal.fear_greed_index}
VIX指数: {signal.vix:.2f}

操作建议
=====================================
操作: {signal.action}
建议仓位: {position_str}
依据: {signal.reason}

提示: 此为参考建议,请结合自身情况决策。
"""

    def _format_html_content(self, signal: Signal) -> str:
        """格式化HTML内容"""
        date_str = signal.date.strftime("%Y-%m-%d")
        position_str = f"{signal.position_level}%" if signal.position_level >= 0 else "保持当前"

        if signal.alert_key:
            content = escape(self._format_text_content(signal)).replace("\n", "<br>")
            return f'<!DOCTYPE html><html lang="zh"><body>{content}</body></html>'
        return f"""
<!DOCTYPE html>
<html>
<body style="font-family: Arial, sans-serif;">
    <h2>📊 市场指标 ({date_str})</h2>
    <hr>
    <p>• <strong>恐慌贪婪指数:</strong> {signal.fear_greed_index}</p>
    <p>• <strong>VIX指数:</strong> {signal.vix:.2f}</p>

    <h2>💡 操作建议</h2>
    <hr>
    <p>• <strong>操作:</strong> {signal.action}</p>
    <p>• <strong>建议仓位:</strong> {position_str}</p>
    <p>• <strong>依据:</strong> {escape(signal.reason)}</p>

    <hr>
    <p style="color: #666; font-size: 12px;">⚠️ 提示: 此为参考建议,请结合自身情况决策。</p>
</body>
</html>
"""

    def _send_email(self, msg: MIMEMultipart) -> bool:
        """发送邮件"""
        try:
            with smtplib.SMTP(self.config["host"], self.config["port"], timeout=30) as server:
                server.starttls(context=ssl.create_default_context())
                server.login(self.sender, self.password)
                server.sendmail(self.sender, self.recipient, msg.as_string())
            return True
        except Exception as e:  # noqa: BLE001 - SMTP 边界统一返回失败，调用方停止任务
            print(f"发送邮件失败（{type(e).__name__}）")
            return False

    def send_error(self, error_message: str) -> bool:
        """发送错误告警邮件"""
        msg = MIMEMultipart()
        msg["From"] = self.sender
        msg["To"] = self.recipient
        msg["Subject"] = "【告警】市场监控系统异常"

        text = f"""市场监控系统异常

时间: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
错误信息: {error_message}

请及时检查系统状态。
"""
        msg.attach(MIMEText(text, "plain", "utf-8"))
        return self._send_email(msg)
