# Hyperliquid Trading Bot

基于 hyperliquid-python-sdk 的自动化交易 bot，$20 本金，网格做市 + 动量跟踪混合策略。

## 功能特性

- **网格做市策略**：60% 仓位（$12），3x 杠杆，在 BTC-PERP 上下 3 档限价单
- **动量跟踪策略**：40% 仓位（$8），5x 杠杆，基于 EMA 交叉 + RSI 过滤
- **严格风险控制**：
  - 日最大亏损 $4 → 暂停交易
  - 总回撤 $10 → 停止交易
  - 保证金率 < 30% → 紧急平仓
- **实时监控**：账户状态、持仓、PnL、风险指标

## 安装

1. 激活 venv：
```bash
source /Users/iceking/.openclaw/venv/bin/activate
```

2. SDK 已安装（hyperliquid-python-sdk 0.22.0）

## 配置

1. 复制配置示例：
```bash
cd /Users/iceking/.openclaw/workspace/trading/hyperliquid
cp config.json.example config.json
```

2. 编辑 `config.json`，填入你的钱包信息：
```json
{
  "account_address": "0xYourWalletAddress",
  "secret_key": "0xYourPrivateKey",
  "testnet": true
}
```

**注意**：
- 先在 testnet 测试！
- 不要提交 config.json 到 git
- 私钥保密

## 测试连接

运行测试脚本验证 SDK 连接：

```bash
python test_connection.py
```

成功输出示例：
```
✓ Successfully retrieved account state
✓ Balance: $20.00
✓ BTC mid price: $50000.00
CONNECTION TEST PASSED ✓
```

## 运行

启动 bot：

```bash
python main.py
```

Bot 会每 60 秒运行一次交易周期：
1. 检查风险状态
2. 运行网格策略（补充订单）
3. 运行动量策略（检查信号）

## 文件结构

```
trading/hyperliquid/
├── README.md              # 本文件
├── ARCHITECTURE.md        # 架构文档
├── config.json.example    # 配置示例
├── config.json            # 实际配置（不提交）
├── main.py                # 主程序入口
├── test_connection.py     # 连接测试
├── exchange.py            # Hyperliquid SDK 封装
├── risk.py                # 风险控制
├── monitor.py             # 监控模块
├── utils.py               # 工具函数
└── strategy/
    ├── __init__.py
    ├── grid.py            # 网格做市策略
    └── momentum.py        # 动量跟踪策略
```

## 风险控制

Bot 内置多层风险保护：

1. **单笔限制**：单笔最大亏损 $2
2. **日限制**：日亏损 $4 触发暂停，次日自动恢复
3. **总限制**：总回撤 $10 触发停止，需手动重启
4. **保证金保护**：保证金率 < 30% 自动平仓

风险状态保存在 `risk_state.json`。

## 费率

- Maker fee: 0.015%
- Taker fee: 0.045%
- 无 gas 费

## 监控

Bot 会打印详细日志：
- 账户余额和保证金使用
- 持仓信息和未实现 PnL
- 风险指标（日 PnL、总 PnL、交易次数）
- 订单执行情况

## 注意事项

1. **先用 testnet 测试**：确保策略逻辑正确
2. **小额开始**：即使是 $20，也要谨慎
3. **监控日志**：定期检查 bot 运行状态
4. **备份私钥**：不要丢失钱包访问权限
5. **理解风险**：加密货币交易有风险，可能损失全部本金

## 故障排除

### 连接失败
- 检查 account_address 和 secret_key 是否正确
- 确认 testnet 设置正确
- 验证网络连接

### 下单失败
- 检查账户余额是否足够
- 确认杠杆设置合理
- 查看日志中的错误信息

### 风险触发
- 查看 risk_state.json 了解当前状态
- 日亏损暂停会在次日自动恢复
- 总回撤停止需要手动重启（删除 risk_state.json 或修改状态）

## 开发

修改策略参数：编辑 `config.json`

添加新策略：在 `strategy/` 目录创建新文件，参考现有策略实现

## License

MIT
