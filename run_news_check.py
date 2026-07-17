"""运行消息面检查并更新策略缓存"""
import logging
import json
from datetime import datetime
from news_monitor import NewsMonitor
from exchange import HyperliquidExchange
from utils import load_config
from config_loader import load_strategy_cache

def update_strategy_cache(market_analysis: dict):
    """更新策略缓存
    
    Args:
        market_analysis: 市场分析结果
    """
    # 加载现有缓存
    cache = load_strategy_cache()
    
    # 更新 market_context
    cache["market_context"] = {
        "sentiment": market_analysis["sentiment"],
        "fear_greed": market_analysis["fear_greed_index"]["value"],
        "funding_rate_btc": market_analysis["funding_rate"].get("BTC", 0.0),
        "last_updated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "s_events": market_analysis["s_level_events"],
        "recommendation": market_analysis["recommendation"]
    }
    
    # 写回文件
    cache_path = "/Users/iceking/.openclaw/workspace/trading/hyperliquid/strategy_cache.json"
    with open(cache_path, 'w') as f:
        json.dump(cache, f, indent=2)
    
    logging.info(f"Updated strategy cache with market context: {cache['market_context']}")


def main():
    """主函数"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    logger = logging.getLogger(__name__)
    logger.info("Starting news check")
    
    try:
        # 加载配置
        config = load_config("config.json")
        
        # 初始化交易所
        exchange = HyperliquidExchange(
            account_address=config["account_address"],
            secret_key=config["secret_key"],
            testnet=config.get("testnet", True)
        )
        
        # 运行监控
        monitor = NewsMonitor(exchange)
        result = monitor.run()
        
        # 更新策略缓存
        update_strategy_cache(result)
        
        logger.info("News check completed successfully")
        
        # 输出结果供外部使用
        print(json.dumps(result, indent=2))
        
    except Exception as e:
        logger.error(f"News check failed: {e}")
        raise


if __name__ == "__main__":
    main()
