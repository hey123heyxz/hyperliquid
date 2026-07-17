"""工具函数"""
import json
import logging
from datetime import datetime
from typing import Dict, Any

def load_config(config_path: str = "config.json") -> Dict[str, Any]:
    """加载配置文件"""
    with open(config_path, 'r') as f:
        return json.load(f)

def setup_logger(name: str = "hyperliquid_bot") -> logging.Logger:
    """设置日志（配置 root logger 确保所有模块日志都输出）"""
    # 配置 root logger
    root = logging.getLogger()
    root.setLevel(logging.INFO)
    
    # 避免重复添加 handler
    if not root.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        handler.setFormatter(formatter)
        root.addHandler(handler)
    
    return logging.getLogger(name)

def calculate_ema(prices: list, period: int) -> float:
    """计算 EMA"""
    if len(prices) < period:
        return sum(prices) / len(prices)
    
    multiplier = 2 / (period + 1)
    ema = sum(prices[:period]) / period
    
    for price in prices[period:]:
        ema = (price - ema) * multiplier + ema
    
    return ema

def calculate_rsi(prices: list, period: int = 14) -> float:
    """计算 RSI"""
    if len(prices) < period + 1:
        return 50.0
    
    gains = []
    losses = []
    
    for i in range(1, len(prices)):
        change = prices[i] - prices[i-1]
        if change > 0:
            gains.append(change)
            losses.append(0)
        else:
            gains.append(0)
            losses.append(abs(change))
    
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    
    if avg_loss == 0:
        return 100.0
    
    rs = avg_gain / avg_loss
    rsi = 100 - (100 / (1 + rs))
    
    return rsi

def format_timestamp(ts: int = None) -> str:
    """格式化时间戳"""
    if ts is None:
        ts = datetime.now().timestamp()
    return datetime.fromtimestamp(ts).strftime('%Y-%m-%d %H:%M:%S')
