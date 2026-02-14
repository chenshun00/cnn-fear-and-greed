# notifier.py
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime
from config import EmailProvider
from models import Signal


class EmailNotifier:
    """邮件通知服务"""

    SMTP_CONFIGS = {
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
    <p>• <strong>依据:</strong> {signal.reason}</p>

    <hr>
    <p style="color: #666; font-size: 12px;">⚠️ 提示: 此为参考建议,请结合自身情况决策。</p>
</body>
</html>
"""

    def _send_email(self, msg: MIMEMultipart) -> bool:
        """发送邮件"""
        try:
            with smtplib.SMTP(self.config["host"], self.config["port"]) as server:
                server.starttls()
                server.login(self.sender, self.password)
                server.sendmail(self.sender, self.recipient, msg.as_string())
            return True
        except Exception as e:
            print(f"发送邮件失败: {e}")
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
