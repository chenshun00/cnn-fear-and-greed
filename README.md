# CNN 恐慌贪婪指数与 VIX 监控

保留 CNN 和 CNBC 的行情来源，支持邮件、SQLite 和 GitHub Actions。程序不连接券商，不会下单。

## 默认邮件提供模型参考仓位

默认 `STRATEGY_MODE=allocation`，无需填写个人持仓。邮件列出 QQQ、TQQQ、SPY、SPXL、现金或短期美债的目标占总资产百分比，合计 100%。SPY 是标普 500 ETF，SPX 本身是指数。程序保留既有 CNN 和 CNBC VIX 获取方式，不连接券商、不下单。

模型规则是固定普通指数 ETF 70%，其中 QQQ 42%、SPY 28%。原 CNN/VIX 仓位信号的 10% 转为三倍 ETF 合计，按 TQQQ 60%、SPXL 40% 分配，其余为现金或短期美债。原信号 51–55 的“持有”没有唯一目标，这里指定为 50%，也就是三倍 ETF 合计 5%。三倍 ETF 合计上限 10%，名义股票敞口最高 100%。比例仅为情景参数，并非保证收益或亏损上限。未读取当前持仓，不能识别个人集中度或计算实际交易股数。QQQ 和 SPY 有成分重叠，TQQQ、SPXL 以每日三倍为目标，长期表现受路径影响。

收到邮件后，信号来自当次抓取数据。历史模拟用前一交易日信号在下一交易日收盘执行，另每月首个交易日再平衡。邮件不是下单信号，不建议为盘中变化不断交易。周末及休市日数据可能为旧值。当前抓取器未验证 CNN 与 VIX 的数据时间或是否收盘，需人工核实后再参考。GitHub 定时任务可能延迟。历史模拟采用事后规则，无法保证未来表现。

`STRATEGY_MODE=guarded` 可恢复此前可选的本地账户快照复核，`STRATEGY_MODE=legacy` 可复现原始仓位表。两个模式都保留。默认 allocation 模式忽略 `PORTFOLIO_JSON`，不需要更新持仓。

## 试运行

```bash
python -m pip install -r requirements.txt
python main.py --dry-run --fg 20 --vix 35
python main.py --dry-run
```

试运行不发送邮件、不写入数据库。未指定指标时会请求行情。

## 可选的组合复核

将 `portfolio.example.json` 复制到 `portfolio.local.json`，更新所有金额和 `as_of` 后运行。示例数值仅用于演示。真实数据请保存在本地或私密配置中。

```bash
python main.py --portfolio portfolio.local.json --dry-run --fg 20 --vix 35
```

| 字段 | 含义 |
|---|---|
| as_of | 美东快照日期 YYYY-MM-DD。未来或超过 4 个自然日的快照会报错，长假后须重新复核 |
| floor | 合计资产警戒线，绝对美元金额。请自行设定并保持一致，不能随亏损向下移 |
| goal | 本次目标金额，须高于 floor |
| max_tqqq_pct | 情景中的 TQQQ 市值比例上限，0 到 10，默认 0，10 表示 10% |
| accounts | 按账户别名列出可用现金 cash 和持仓市值 positions，全部采用美元。无需账号、密码或股票成本 |

例如持有 20 股，每股 50 美元，持仓市值填 1000。现金里不要重复计入证券。仅适用于无融资的多头账户。支持 TQQQ 与 SPXL 按 3 倍、BIL 与 SGOV 按 0 倍、QQQ、QQQM、SPY、VOO、VTI 按 1 倍估算单日股票敞口。其余代码视作普通个股，按 1 倍估算。不要录入其他杠杆产品、反向基金、期权或空头。名义敞口不预测实际盈亏。

**计算顺序**

1. 合并所有账户的现金和持仓。同一只股票跨账户合并计算，市值超过净值 10% 时提醒复核。三倍 ETF 会单独检查。
2. 净值达到目标或触及警戒线，暂停显示常规配置。市场恐慌不会覆盖这两个状态。
3. 对区间内的净值 N，目标敞口金额为 `min(3 × (N − floor), N × (1 + 2 × max_tqqq_pct / 100))`。未超过 N 时由 QQQ 和 BIL 组成。超过 N 时将超额敞口的一半分给 TQQQ，其余资金分给 QQQ。
4. 提醒展示按该净值计算的**整个账户组合**，不能将金额直接加在现仓上。仅在月末复核，回测用上月末净值算出权重，在下月首个交易日收盘调整。每日通知并非要求每日换仓。

警戒线不能保证本金。跳空、快速下跌、数据延迟和仓位漂移都可能突破警戒线。固定警戒线不会锁定已赚利润。三倍 ETF 的目标是单日倍数，长期收益会受路径影响。策略参数属于研究假设，不提供胜率保证。

## 邮件和定时任务

本地复制 `.env.example` 为 `.env`，设置邮箱授权码和收件人。运行 `python main.py` 会发送通知，首次建议先试运行。配置快照后，邮件正文和持久化数据库会包含账户金额，注意私密性。

| 配置 | 用法 |
|---|---|
| EMAIL_PROVIDER | qq 或 gmail |
| EMAIL_SENDER / EMAIL_PASSWORD / EMAIL_RECIPIENT | 发件人、邮箱授权码、收件人 |
| STORAGE_MODE | memory 每次通知，sqlite 在同一数据库内按上次成功通知去重 |
| DB_PATH | 默认 data/monitor.db，原版表首次打开自动补充 alert_key 列 |
| STRATEGY_MODE | 默认 allocation，可选 guarded 或 legacy |
| PORTFOLIO_JSON | 可选单行 JSON，等同于上述快照。命令行文件优先。legacy 不接受快照 |

GitHub Actions 定时保持为 UTC 22:15（北京时间次日 06:15），可能延迟，可手动触发。将邮箱字段、可选的 STORAGE_MODE 和 PORTFOLIO_JSON 放入 Actions Secrets，STRATEGY_MODE 用仓库变量。定时任务不打印账户金额，切勿在公开日志中预览个人快照。使用一次性 runner 时 SQLite 默认不会跨运行保存，请勿把私人数据库提交到仓库。

SQLite 在情绪区间、VIX 区间或风险状态改变时通知，参考名义敞口变化达到 10 个百分点时也通知。邮件失败返回非零退出码，不会把该条标记为已发送。

## 离线回测

准备按交易日升序、日期不重复的 CSV，列名为 `date,fg,vix,qqq,tqqq,spxl,bil`。价格应为含分红再投资的正值序列，按共同交易日对齐。提供首个起点前至少一个有效旧信号及完整观察期。旧规则数据缺失或 FG 在 51 至 55 时沿用上次目标。缺失价格不能用零填充。

```bash
python backtest.py market.csv --start 2012-01 --end 2021-12 --years 3 \
  --initial 10000 --floor 7500 --goal 15000 --max-tqqq-pct 0 \
  --legacy-tqqq-pct 50 --fee-bps 5
```

- 每月第一个交易日收盘从现金开始。legacy 以旧规则百分比配置 TQQQ 与 SPXL，仅在目标变化的下一交易日收盘交易。两者之间 TQQQ 的占比由 legacy-tqqq-pct 指定。剩余持 BIL。qqq 作为买入持有对照，guarded 采用前述月度规则。
- 每笔证券买卖按成交额收取成本，默认 5 个基点。允许碎股，不计税、汇兑和点差。不使用当天收盘信号赚取当天收益。
- 输出先达到目标、先触及警戒线、到期均未达到的起点数，以及从高点到首次触线或到期的最大回撤。重叠样本不代表独立概率。初始资金为现金，真实转仓成本与账户净值可能不同。
- 附带测试使用合成小样本，不分发第三方历史行情。

## 测试

```bash
python -m pip install pytest
python -m pytest -q
```

离线测试不需要邮箱授权。参见 [CNN](https://www.cnn.com/markets/fear-and-greed)、[VIX](https://www.cnbc.com/quotes/.VIX)、[TQQQ 产品说明](https://www.proshares.com/our-etfs/leveraged-and-inverse/tqqq)。

## legacy 历史规则对照

下面的百分比只用于复现旧版。它不读取实际仓位，例如原来只持有 5%，旧规则发出“减仓至 40%”时照做反而会增加仓位。新版默认关闭这类指令。

| Fear & Greed | VIX | 仓位 |
|--------------|-----|------|
| <= 25 | >= 40 | 100% |
| <= 25 | 25 至 < 40 | 100% |
| <= 25 | < 25 | 90% |
| 26–30 | >= 25 | 80% |
| 26–30 | 18 至 < 25 | 70% |
| 26–30 | < 18 | 50% |
| 31–35 | >= 18 | 40% |
| 31–35 | < 18 | 25% |
| 36–50 | >= 18 | 15% |
| 36–50 | 12 至 < 18 | 5% |
| 36–50 | < 12 | 0% |
| 51–55 | 任意 | 持有 |
| 56–60 | 任意 | 40% |
| 61–70 | 任意 | 15% |
| > 70 | 任意 | 0% |
