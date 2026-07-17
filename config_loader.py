"""策略配置加载器"""
import json
import os
from typing import Dict

CACHE_FILE = os.path.join(os.path.dirname(__file__), "strategy_cache.json")

def load_strategy_cache() -> Dict:
    """加载策略缓存配置
    
    Returns:
        策略配置字典
    """
    try:
        with open(CACHE_FILE, 'r') as f:
            return json.load(f)
    except Exception as e:
        raise RuntimeError(f"Failed to load strategy cache: {e}")

def save_strategy_cache(config: Dict):
    """保存策略缓存配置
    
    Args:
        config: 策略配置字典
    """
    try:
        with open(CACHE_FILE, 'w') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
    except Exception as e:
        raise RuntimeError(f"Failed to save strategy cache: {e}")
