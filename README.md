# CNN恐慌贪婪指数监控系统

自动监控CNN恐慌贪婪指数和VIX恐慌指数，基于逆向投资策略生成仓位建议，并通过邮件发送通知。

## 快速开始

### 1. 配置环境变量

复制配置模板：
```bash
cp .env.example .env
```

编辑 `.env` 文件，填入邮箱配置：
```bash
STORAGE_MODE=memory
EMAIL_PROVIDER=qq
EMAIL_SENDER=your_qq@qq.com
EMAIL_PASSWORD=xxxxxxxxxxxx  # QQ邮箱授权码
EMAIL_RECIPIENT=your_qq@qq.com
```

### 2. 安装依赖

```bash
pip install -r requirements.txt
```

### 3. 运行

```bash
python main.py
```

## GitHub Actions 部署

1. Fork 本仓库
2. 在仓库 Settings -> Secrets and variables -> Actions 中添加：
   - `STORAGE_MODE`: memory
   - `EMAIL_PROVIDER`: qq
   - `EMAIL_SENDER`: 发件邮箱
   - `EMAIL_PASSWORD`: 授权码
   - `EMAIL_RECIPIENT`: 收件邮箱
3. 每天北京时间9:10自动执行

## 策略说明

基于逆向投资原则，在市场恐慌时加仓，贪婪时减仓。

| Fear & Greed | VIX | 仓位 |
|--------------|-----|------|
| <= 25 | >= 25 | 100% |
| <= 25 | < 25 | 90% |
| 25-30 | >= 20 | 70% |
| 25-30 | < 20 | 50% |
| 30-40 | >= 20 | 30% |
| 30-40 | < 20 | 20% |
| 40-50 | >= 15 | 15% |
| 40-50 | < 15 | 0% |
| 50-55 | - | 持有 |
| 55-65 | - | 50% |
| 65-75 | - | 20% |
| > 75 | - | 0% |

## 获取QQ邮箱授权码

1. 登录 QQ邮箱网页版
2. 设置 -> 账户 -> POP3/SMTP服务
3. 开启服务，获取16位授权码
