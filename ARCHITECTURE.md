# Hyperliquid Trading Bot 架构

## 概述
基于 hyperliquid-python-sdk 的自动化交易 bot，$20 本金，网格做市 + 动量跟踪混合策略。

## 技术栈
- Python 3.10+
- hyperliquid-python-sdk（官方 SDK）
- venv: /Users/iceking/.openclaw/venv

## 费率（Tier 0）
- Perp taker: 0.045%
- Perp maker: 0.015%
- 无 gas 费（deposit 后签名交易）

## 文件结构
```
trading/hyperliquid/
├── ARCHITECTURE.md     # 本文件
├── config.json         # 钱包配置（account_address + secret_key）
├── main.py             # 入口，启动策略循环
├── exchange.py         # Hyperliquid SDK 封装（下单、撤单、查询）
├── strategy/
│   ├── grid.py         # 网格做市策略
│   └── momentum.py     # 动量跟踪策略
├── risk.py             # 风险控制（仓位限制、止损、最大回撤）
├── monitor.py          # 监控模块（PnL、持仓、异常告警）
└── utils.py            # 工具函数
```

## 策略详情

### 网格做市（60% 仓位 = $12）
- 标的：BTC-PERP
- 杠杆：3x（$12 → $36 敞口）
- 在 mid price 上下各挂 3 档限价单
- 间距：0.15%（根据 ATR 动态调整）
- 单档 $6 notional
- 被吃单后自动补单
- maker fee 0.015% 是成本，但赚 spread

### 动量跟踪（40% 仓位 = $8）
- 标的：BTC-PERP 或 ETH-PERP
- 杠杆：5x（$8 → $40 敞口）
- 信号：EMA(5) 与 EMA(20) 交叉 + RSI 过滤
- 止损：1.5%
- 止盈：3%
- 每天最多 3 笔

## 风险控制
- 最大总敞口：$76（$36 + $40）
- 单笔最大亏损：$2（10% 本金）
- 日最大亏损：$4（20% 本金）→ 触发暂停
- 总回撤 50%（$10）→ 停止交易，通知少爷
- 清算保护：margin ratio < 30% 时全部平仓

## 钱包
- 使用已有的 Polymarket 钱包地址
- 私钥通过 config.json 加载（不硬编码）
- 需要先将 ETH 桥接到 Hyperliquid L1，再 deposit 到交易账户

## 部署
- 本地运行（Mac Mini）
- 通过 cron 或 heartbeat 触发监控
- 异常通过 Telegram 通知少爷
