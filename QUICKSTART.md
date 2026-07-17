# 快速开始指南

## 1. 准备工作

确保已安装 hyperliquid-python-sdk：
```bash
source /Users/iceking/.openclaw/venv/bin/activate
pip list | grep hyperliquid
```

应该看到：`hyperliquid-python-sdk 0.22.0`

## 2. 配置钱包

编辑 `config.json`，填入你的钱包信息：

```bash
nano config.json
```

修改这两行：
```json
"account_address": "0xYourActualWalletAddress",
"secret_key": "0xYourActualPrivateKey",
```

**重要**：
- 先用 testnet 测试（`"testnet": true`）
- 确保钱包有测试币
- 不要分享私钥

## 3. 测试连接

运行测试脚本：

```bash
python test_connection.py
```

如果看到 `CONNECTION TEST PASSED ✓`，说明配置正确。

## 4. 运行 Bot

启动交易 bot：

```bash
python main.py
```

Bot 会：
- 每 60 秒运行一次
- 打印账户状态和持仓
- 自动执行网格和动量策略
- 监控风险指标

按 `Ctrl+C` 停止。

## 5. 监控运行

观察日志输出：
- `ACCOUNT STATUS` - 账户余额、保证金使用
- `POSITIONS` - 当前持仓和 PnL
- `RISK STATUS` - 日 PnL、总 PnL、交易次数

## 6. 风险触发

如果触发风险限制：

- **日亏损 $4**：暂停交易，次日自动恢复
- **总回撤 $10**：停止交易，需手动处理
- **保证金率 < 30%**：紧急平仓所有持仓

查看风险状态：
```bash
cat risk_state.json
```

## 7. 调整参数

修改策略参数：编辑 `config.json`

常见调整：
- `grid_spacing`：网格间距（默认 0.15%）
- `stop_loss`：止损百分比（默认 1.5%）
- `take_profit`：止盈百分比（默认 3%）
- `max_trades_per_day`：每日最大交易次数（默认 3）

## 8. 从 Testnet 到 Mainnet

测试成功后，切换到主网：

1. 编辑 `config.json`：
```json
"testnet": false
```

2. 确保主网钱包有足够余额（至少 $20）

3. 重新运行测试：
```bash
python test_connection.py
```

4. 启动 bot：
```bash
python main.py
```

## 常见问题

**Q: 如何停止 bot？**
A: 按 `Ctrl+C`

**Q: 如何重置风险状态？**
A: 删除 `risk_state.json`：`rm risk_state.json`

**Q: 如何查看历史交易？**
A: 登录 Hyperliquid 网页查看，或使用 `exchange.get_recent_trades()`

**Q: Bot 崩溃了怎么办？**
A: 查看错误日志，检查网络连接和账户状态，重新启动

**Q: 如何调试？**
A: 在代码中添加更多日志，或使用 Python 调试器：`python -m pdb main.py`

## 安全提示

1. **不要分享私钥**
2. **不要提交 config.json 到 git**
3. **定期备份钱包**
4. **小额测试**
5. **理解风险**

## 获取帮助

- 查看 `README.md` 了解详细信息
- 查看 `ARCHITECTURE.md` 了解架构设计
- 阅读 Hyperliquid 官方文档：https://hyperliquid.gitbook.io/
