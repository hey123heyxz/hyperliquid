# 策略缓存系统

## 概述

所有策略参数现在从 `strategy_cache.json` 统一加载，不再硬编码在代码中。

## 修改的文件

### 1. 新增文件

- **config_loader.py**: 策略缓存加载器
  - `load_strategy_cache()`: 加载配置
  - `save_strategy_cache()`: 保存配置

- **daily_summary.py**: 每日交易总结
  - 从 Hyperliquid API 获取当天交易记录
  - 统计交易笔数、胜率、PnL、最大盈亏
  - 分析策略表现、活跃时段、异常情况
  - 生成经验总结（1-3 条）
  - 自动更新 strategy_cache.json
  - 建议参数优化（如 spread 太小、止损太紧等）
  - 输出总结报告

- **test_cache_loader.py**: 测试配置加载

- **logs/**: 日志目录
  - `trades_YYYY-MM-DD.json`: 每日交易记录
  - `summary_YYYY-MM-DD.txt`: 每日总结报告

### 2. 修改的文件

- **strategy/grid.py**
  - 移除所有硬编码参数
  - 从 strategy_cache.json 的 `grid` 部分读取配置
  - 参数：symbol, spread_pct, levels, leverage, allocation_pct, notional_per_level

- **strategy/momentum.py**
  - 移除所有硬编码参数
  - 从 strategy_cache.json 的 `momentum` 部分读取配置
  - 参数：symbols, ema_fast, ema_slow, rsi_low, rsi_high, leverage, allocation_pct, stop_loss_pct, take_profit_pct, max_daily_trades

- **risk.py**
  - 移除所有硬编码参数
  - 从 strategy_cache.json 的 `risk` 部分读取配置
  - 参数：max_single_loss, max_daily_loss, max_total_drawdown, margin_ratio_floor

- **main.py**
  - 简化策略初始化，只传递 exchange 参数
  - 策略自动从缓存加载配置

## 使用方法

### 运行交易 Bot

```bash
cd /Users/iceking/.openclaw/workspace/trading/hyperliquid
source /Users/iceking/.openclaw/venv/bin/activate
python3 main.py
```

### 执行每日总结

```bash
cd /Users/iceking/.openclaw/workspace/trading/hyperliquid
source /Users/iceking/.openclaw/venv/bin/activate
python3 daily_summary.py
```

每日总结会：
1. 获取当天所有交易记录
2. 保存到 `logs/trades_YYYY-MM-DD.json`
3. 分析交易数据
4. 生成经验总结
5. 更新 `strategy_cache.json` 的 lessons 和 update_history
6. 如果发现参数优化空间，自动更新参数
7. 输出报告到控制台和 `logs/summary_YYYY-MM-DD.txt`

### 测试配置加载

```bash
python3 test_cache_loader.py
```

## 配置文件结构

`strategy_cache.json`:

```json
{
  "version": 1,
  "grid": {
    "symbol": "BTC",
    "spread_pct": 0.15,
    "levels": 3,
    "leverage": 3,
    "allocation_pct": 0.6,
    "notional_per_level": 6.0
  },
  "momentum": {
    "symbols": ["BTC", "ETH"],
    "ema_fast": 5,
    "ema_slow": 20,
    "rsi_low": 30,
    "rsi_high": 70,
    "leverage": 5,
    "allocation_pct": 0.4,
    "stop_loss_pct": 0.015,
    "take_profit_pct": 0.03,
    "max_daily_trades": 3
  },
  "risk": {
    "max_single_loss": 2.0,
    "max_daily_loss": 4.0,
    "max_total_drawdown": 10.0,
    "margin_ratio_floor": 0.3
  },
  "lessons": [],
  "updated": "2026-02-12",
  "update_history": []
}
```

## 自动参数优化

daily_summary.py 会根据交易表现自动建议参数调整：

- **网格策略**: 如果频繁成交但盈利不佳 → 增加 spread_pct
- **动量策略**: 如果止损频繁触发 → 放宽 stop_loss_pct
- **杠杆**: 如果单笔亏损过大 → 降低 leverage

所有更新都会记录在 `update_history` 中，保留最近 30 条。

## 注意事项

1. 修改 `strategy_cache.json` 后，重启 Bot 即可生效
2. daily_summary.py 可以通过 cron 定时执行（建议每天收盘后）
3. 所有参数更新都有历史记录，可追溯
4. 经验教训会自动累积，最多保留 3 条最新的
