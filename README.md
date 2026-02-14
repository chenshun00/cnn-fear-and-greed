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

---

## 策略说明

基于逆向投资原则，在市场恐慌时加仓，贪婪时减仓。

### 仓位建议表

| Fear & Greed | VIX | 仓位 | 操作建议 |
|--------------|-----|------|----------|
| <= 25 | >= 40 | 100% | 满仓 - 极端恐慌，历史性买入机会 |
| <= 25 | >= 25 | 100% | 满仓 - 极度恐慌，强买入信号 |
| <= 25 | < 25 | 90% | 重仓 - 恐慌程度高 |
| 25-30 | >= 25 | 80% | 加仓 - 恐慌加仓 |
| 25-30 | >= 18 | 70% | 加仓 - VIX确认 |
| 25-30 | < 18 | 50% | 中仓 - VIX较低 |
| 30-35 | >= 18 | 40% | 建仓 - 建仓良机 |
| 30-35 | < 18 | 25% | 轻仓 - 试探建仓 |
| 35-50 | >= 18 | 15% | 试探 - 可少量买入 |
| 35-50 | >= 12 | 5% | 观察 - 市场平稳 |
| 35-50 | < 12 | 0% | 观察 - 市场可能过热 |
| 50-55 | - | 持有 | 中性区域，持有不动 |
| 55-60 | - | 40% | 减仓 - 市场贪婪 |
| 60-70 | - | 15% | 轻仓 - 过度贪婪 |
| > 70 | - | 0% | 清仓 - 极度贪婪 |

---

## 参数设置与数据来源

### 恐慌贪婪指数阈值

| 参数 | 值 | 数据来源 | 设置理由 |
|------|-----|----------|----------|
| `FG_EXTREME_FEAR` | 25 | [CNN官方](https://www.cnn.com/markets/fear-and-greed) + [Finhacker统计](https://www.finhacker.cz/en/fear-and-greed-index-historical-data-and-chart/) | 极度恐慌边界，历史胜率72%，6个月收益+15.6% |
| `FG_FEAR` | 30 | CNN官方定义 | 恐慌边界，3个月收益+4.5%，胜率65% |
| `FG_MODERATE` | 35 | [SentimentTrader回测](https://sentimentrader.com/blog/from-maximum-fear-to-extreme-greed) | 30-40区间胜率65%，建仓黄金起点 |
| `FG_NEUTRAL` | 50 | CNN官方定义 | 中性边界，统计中位数51 |
| `FG_CAUTION` | 55 | 2024年数据分析 | 46%时间>55，减仓信号 |
| `FG_GREED` | 60 | [SSRN研究](https://papers.ssrn.com/sol3/Delivery.cfm/5995354.pdf) | 胜率降至48%，大幅减仓 |
| `FG_EXTREME_GREED` | 70 | Finhacker统计 | FG>70后收益-1.5%，清仓信号 |

### VIX阈值

| 参数 | 值 | 数据来源 | 设置理由 |
|------|-----|----------|----------|
| `VIX_LOW` | 12 | [CBOE研究](https://www.cboe.com/insights/posts/inside-volatility-trading-breaking-down-the-vix-index-and-its-correlation-to-the-s-p-500-index/) | VIX<12表示过度自满，往往预示调整 |
| `VIX_NORMAL` | 18 | VIX历史均值 | 接近长期均值19，正常波动边界 |
| `VIX_HIGH` | 25 | [Hartford Funds](https://www.hartfordfunds.com/practice-management/client-conversations/managing-volatility/when-fear-runs-high-time-to-buy.html) | 恐慌水平，买入胜率65% |
| `VIX_EXTREME` | 40 | 极端事件分析 | 十年一遇买入机会(如2024年8月5日VIX飙至65) |

---

## 核心研究数据

### 恐慌贪婪指数历史回测

| FG区间 | 未来3个月收益 | 未来6个月收益 | 胜率 |
|--------|---------------|---------------|------|
| 0-25（极度恐慌） | +8.2% | +15.6% | 72% |
| 25-40（恐慌） | +4.5% | +9.8% | 65% |
| 40-60（中性） | +2.1% | +4.5% | 55% |
| 60-75（贪婪） | +0.8% | +1.2% | 48% |
| 75-100（极度贪婪） | -1.5% | -2.3% | 38% |

> 数据来源: [SentimentTrader](https://sentimentrader.com/blog/from-maximum-fear-to-extreme-greed), [Finhacker](https://www.finhacker.cz/en/fear-and-greed-index-historical-data-and-chart/)

### VIX与标普500相关性

| 指标 | 数值 | 来源 |
|------|------|------|
| 日收益率相关系数 | **-0.70** | [Macroption](https://www.macroption.com/vix-spx-correlation/) |
| 组合信号预测准确率 | **68.75%** | [SSRN研究](https://papers.ssrn.com/sol3/Delivery.cfm/5995354.pdf) |

### 情绪持续时间统计 (2011-2026)

| 情绪状态 | 平均持续天数 | 历史占比 |
|----------|--------------|----------|
| 极度恐慌 (0-25) | 41.6天 | 15% |
| 恐慌 (25-40) | 56.8天 | 26% |
| 中性 (40-60) | 16天 | 18% |
| 贪婪 (60-75) | 11.8天 | 32% |
| 极度贪婪 (75-100) | 7.7天 | 10% |

> 数据来源: [Finhacker历史统计](https://www.finhacker.cz/en/fear-and-greed-index-historical-data-and-chart/)

---

## 投资建议

### 最佳买入时机

```
信号强度: ★★★★★
条件: FG < 25 且 VIX > 25
历史胜率: 72%
预期收益: 6个月 +15.6%
```

### 最佳卖出时机

```
信号强度: ★★★★★
条件: FG > 70
历史胜率: 62% (避免亏损)
预期收益: 若不卖出，3个月 -1.5%
```

### 核心原则

1. **组合使用指标**: FG+VIX组合准确率68.75%，比单独使用高20%
2. **逆向投资**: 市场恐慌时买入，贪婪时卖出
3. **耐心等待**: 极端贪婪平均只持续7.7天，极度恐慌持续41.6天
4. **分批操作**: 不要试图精确抄底/逃顶，分批进出更安全

---

## 参考文献

- [CNN Fear & Greed Index](https://www.cnn.com/markets/fear-and-greed) - 官方指数
- [Fear & Greed Index as a Predictor for S&P 500](https://papers.ssrn.com/sol3/Delivery.cfm/5995354.pdf) - SSRN学术研究
- [Finhacker Historical Data](https://www.finhacker.cz/en/fear-and-greed-index-historical-data-and-chart/) - 2011-2026历史统计
- [CBOE VIX Research](https://www.cboe.com/insights/posts/inside-volatility-trading-breaking-down-the-vix-index-and-its-correlation-to-the-s-p-500-index/) - VIX官方研究
- [Hartford Funds - When Fear Runs High](https://www.hartfordfunds.com/practice-management/client-conversations/managing-volatility/when-fear-runs-high-time-to-buy.html) - 投资策略研究
- [VIX S&P500 Correlation](https://www.macroption.com/vix-spx-correlation/) - 相关性分析

---

## 获取QQ邮箱授权码

1. 登录 QQ邮箱网页版
2. 设置 -> 账户 -> POP3/SMTP服务
3. 开启服务，获取16位授权码
