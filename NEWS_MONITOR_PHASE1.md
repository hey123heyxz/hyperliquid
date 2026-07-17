# 消息面监控 Phase 1 实现总结

## 实现文件

### 1. news_monitor.py
消息面监控核心模块，功能包括：
- 查询 Fear & Greed Index（恐慌贪婪指数）
- 查询 Hyperliquid 资金费率（BTC 和 ETH）
- 价格波动检测（15分钟和1小时）
- 事件分级（S级和A级）
- 市场情绪分析
- 操作建议生成

**输出格式：**
```json
{
  "timestamp": "2026-02-12T18:09:43+08:00",
  "fear_greed_index": {"value": 5, "label": "Extreme Fear"},
  "funding_rate": {"BTC": -0.000004, "ETH": 0.000013},
  "s_level_events": [],
  "a_level_events": [],
  "sentiment": "bearish",
  "recommendation": "increase_position"
}
```

**事件分级规则：**
- S级：SEC诉讼/审批、ETF相关、交易所暴雷、美联储决议（当前未实现新闻抓取）
- A级：资金费率异常（>0.01%或<-0.01%）、价格异常波动

**操作建议逻辑：**
- S级事件 → close_all（全部平仓）
- 1h跌超5% → pause_trading（暂停交易）
- 15min跌超2% → reduce_leverage（降低杠杆）
- 极度恐慌（<20）且无重大事件 → increase_position（加仓）
- 极度贪婪（>80） → reduce_leverage（降低杠杆）
- 默认 → maintain_current_strategy（维持策略）

### 2. run_news_check.py
简单的执行脚本，用于：
- 运行 news_monitor.py
- 更新 strategy_cache.json 中的 market_context
- 可被 heartbeat 或 cron 调用

### 3. strategy_cache.json（已修改）
新增 market_context 字段：
```json
{
  "market_context": {
    "sentiment": "bearish",
    "fear_greed": 5,
    "funding_rate_btc": -0.000004,
    "last_updated": "2026-02-12 18:09",
    "s_events": [],
    "recommendation": "increase_position"
  }
}
```

### 4. strategy/grid.py（已修改）
网格策略新增功能：
- 读取 market_context.recommendation
- 如果 recommendation = reduce_leverage → 杠杆降到 2x
- 如果 recommendation = pause_trading → 不挂新单
- 如果 recommendation = close_all → 不挂新单

### 5. strategy/momentum.py（已修改）
动量策略新增功能：
- 读取 market_context.recommendation
- 如果 recommendation = close_all → 不开新仓

## 使用方法

### 手动运行
```bash
cd /Users/iceking/.openclaw/workspace/trading/hyperliquid
source /Users/iceking/.openclaw/venv/bin/activate
python3 run_news_check.py
```

### 定期运行（建议）
可以通过 cron 或 heartbeat 定期调用：
```bash
# 每小时运行一次
0 * * * * cd /Users/iceking/.openclaw/workspace/trading/hyperliquid && source /Users/iceking/.openclaw/venv/bin/activate && python3 run_news_check.py >> logs/news_check.log 2>&1
```

## 测试结果

✓ news_monitor.py 可以独立运行
✓ run_news_check.py 成功更新 strategy_cache.json
✓ grid.py 正确读取 market_context 并调整杠杆
✓ momentum.py 正确读取 market_context 并避免开新仓
✓ 所有策略导入成功

## 注意事项

1. **价格波动检测限制**：由于 news_monitor.py 每次运行时价格历史为空，需要多次运行才能积累历史数据。建议：
   - 将价格历史持久化到文件
   - 或者通过 Hyperliquid API 获取历史K线数据

2. **新闻抓取未实现**：当前版本未实现真实的新闻抓取（如 SEC、ETF 等S级事件），只依赖：
   - Fear & Greed Index
   - 资金费率
   - 价格波动

3. **API限制**：
   - Fear & Greed Index API 免费但有速率限制
   - Hyperliquid funding_history 需要 startTime 参数

4. **不影响核心逻辑**：
   - 未修改 exchange.py 和 main.py
   - 策略代码只增加了 market_context 的读取和响应
   - 保持代码简洁，无过度工程化

## 下一步优化建议

1. 持久化价格历史数据
2. 实现真实的新闻抓取（RSS、API等）
3. 增加更多数据源（链上数据、社交媒体情绪等）
4. 优化事件分级算法
5. 增加回测功能验证建议的有效性
