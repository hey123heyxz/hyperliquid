"""消息面监控模块"""
import logging
import requests
from datetime import datetime, timedelta
from typing import Dict, List, Any
import json
from exchange import HyperliquidExchange

class NewsMonitor:
    """消息面监控"""
    
    def __init__(self, exchange: HyperliquidExchange):
        """初始化
        
        Args:
            exchange: 交易所实例
        """
        self.logger = logging.getLogger(__name__)
        self.exchange = exchange
        
        # API endpoints
        self.fear_greed_url = "https://api.alternative.me/fng/"
        
        # 价格历史缓存
        self.price_history: List[Dict[str, Any]] = []
    
    def get_fear_greed_index(self) -> Dict[str, Any]:
        """获取恐慌贪婪指数
        
        Returns:
            {"value": 45, "label": "Fear"}
        """
        try:
            response = requests.get(self.fear_greed_url, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            if data and 'data' in data and len(data['data']) > 0:
                fng = data['data'][0]
                value = int(fng['value'])
                label = fng['value_classification']
                
                self.logger.info(f"Fear & Greed Index: {value} ({label})")
                return {"value": value, "label": label}
            
            return {"value": 50, "label": "Neutral"}
        
        except Exception as e:
            self.logger.error(f"Failed to get Fear & Greed Index: {e}")
            return {"value": 50, "label": "Neutral"}
    
    def get_funding_rates(self) -> Dict[str, float]:
        """获取资金费率
        
        Returns:
            {"BTC": 0.0001, "ETH": 0.00005}
        """
        try:
            funding_rates = {}
            
            for symbol in ["BTC", "ETH"]:
                # 获取最近的资金费率历史
                # startTime 设置为 24 小时前（毫秒时间戳）
                start_time = int((datetime.now().timestamp() - 86400) * 1000)
                history = self.exchange.info.funding_history(symbol, startTime=start_time)
                
                if history and len(history) > 0:
                    # 取最新的一条
                    rate = float(history[-1]['fundingRate'])
                    funding_rates[symbol] = rate
                    self.logger.info(f"{symbol} funding rate: {rate:.6f}")
                else:
                    funding_rates[symbol] = 0.0
            
            return funding_rates
        
        except Exception as e:
            self.logger.error(f"Failed to get funding rates: {e}")
            return {"BTC": 0.0, "ETH": 0.0}
    
    def detect_price_volatility(self) -> Dict[str, Any]:
        """检测价格异常波动
        
        Returns:
            {
                "15min_change": -0.025,
                "1h_change": -0.06,
                "alert_level": "high"
            }
        """
        try:
            # 获取当前价格
            current_price = self.exchange.get_mid_price("BTC")
            if not current_price:
                return {"15min_change": 0, "1h_change": 0, "alert_level": "none"}
            
            now = datetime.now()
            
            # 记录当前价格
            self.price_history.append({
                "price": current_price,
                "timestamp": now
            })
            
            # 保留最近 2 小时的数据
            cutoff = now - timedelta(hours=2)
            self.price_history = [
                p for p in self.price_history 
                if p["timestamp"] > cutoff
            ]
            
            # 计算 15 分钟变化
            fifteen_min_ago = now - timedelta(minutes=15)
            price_15min = None
            for p in self.price_history:
                if p["timestamp"] <= fifteen_min_ago:
                    price_15min = p["price"]
                    break
            
            change_15min = 0
            if price_15min:
                change_15min = (current_price - price_15min) / price_15min
            
            # 计算 1 小时变化
            one_hour_ago = now - timedelta(hours=1)
            price_1h = None
            for p in self.price_history:
                if p["timestamp"] <= one_hour_ago:
                    price_1h = p["price"]
                    break
            
            change_1h = 0
            if price_1h:
                change_1h = (current_price - price_1h) / price_1h
            
            # 判断警报级别
            alert_level = "none"
            if change_15min <= -0.02:  # 15min 跌超 2%
                alert_level = "medium"
            if change_1h <= -0.05:  # 1h 跌超 5%
                alert_level = "high"
            
            self.logger.info(
                f"Price volatility: 15min={change_15min:.2%}, "
                f"1h={change_1h:.2%}, alert={alert_level}"
            )
            
            return {
                "15min_change": change_15min,
                "1h_change": change_1h,
                "alert_level": alert_level
            }
        
        except Exception as e:
            self.logger.error(f"Failed to detect price volatility: {e}")
            return {"15min_change": 0, "1h_change": 0, "alert_level": "none"}
    
    def classify_events(
        self, 
        funding_rates: Dict[str, float],
        volatility: Dict[str, Any]
    ) -> Dict[str, List[str]]:
        """事件分级
        
        Args:
            funding_rates: 资金费率
            volatility: 价格波动数据
            
        Returns:
            {"s_level": [], "a_level": []}
        """
        s_events = []
        a_events = []
        
        # 检查资金费率异常（A 级）
        for symbol, rate in funding_rates.items():
            if abs(rate) > 0.0001:  # 0.01%
                a_events.append(f"{symbol} funding rate abnormal: {rate:.4%}")
        
        # 检查价格波动（根据级别判断）
        if volatility["alert_level"] == "high":
            a_events.append(
                f"BTC 1h drop: {volatility['1h_change']:.2%}"
            )
        elif volatility["alert_level"] == "medium":
            a_events.append(
                f"BTC 15min drop: {volatility['15min_change']:.2%}"
            )
        
        return {"s_level": s_events, "a_level": a_events}
    
    def calculate_sentiment(
        self,
        fear_greed: Dict[str, Any],
        events: Dict[str, List[str]],
        volatility: Dict[str, Any]
    ) -> str:
        """计算市场情绪
        
        Args:
            fear_greed: 恐慌贪婪指数
            events: 事件列表
            volatility: 价格波动
            
        Returns:
            "bullish", "neutral", "bearish"
        """
        score = 0
        
        # 恐慌贪婪指数
        fng_value = fear_greed["value"]
        if fng_value < 25:
            score -= 2
        elif fng_value < 45:
            score -= 1
        elif fng_value > 75:
            score += 2
        elif fng_value > 55:
            score += 1
        
        # S 级事件
        if len(events["s_level"]) > 0:
            score -= 3
        
        # A 级事件
        if len(events["a_level"]) > 0:
            score -= 1
        
        # 价格波动
        if volatility["alert_level"] == "high":
            score -= 2
        elif volatility["alert_level"] == "medium":
            score -= 1
        
        # 判断情绪
        if score <= -2:
            return "bearish"
        elif score >= 2:
            return "bullish"
        else:
            return "neutral"
    
    def calculate_recommendation(
        self,
        sentiment: str,
        events: Dict[str, List[str]],
        volatility: Dict[str, Any],
        fear_greed: Dict[str, Any]
    ) -> str:
        """计算操作建议
        
        Args:
            sentiment: 市场情绪
            events: 事件列表
            volatility: 价格波动
            fear_greed: 恐慌贪婪指数
            
        Returns:
            操作建议
        """
        # S 级事件 → 全部平仓
        if len(events["s_level"]) > 0:
            return "close_all"
        
        # 1h 跌超 5% → 暂停交易
        if volatility["alert_level"] == "high":
            return "pause_trading"
        
        # 15min 跌超 2% → 降低杠杆
        if volatility["alert_level"] == "medium":
            return "reduce_leverage"
        
        # 极度恐慌 + 无重大事件 → 可以考虑加仓
        if fear_greed["value"] < 20 and len(events["a_level"]) == 0:
            return "increase_position"
        
        # 极度贪婪 → 降低杠杆
        if fear_greed["value"] > 80:
            return "reduce_leverage"
        
        # 默认维持策略
        return "maintain_current_strategy"
    
    def run(self) -> Dict[str, Any]:
        """运行监控
        
        Returns:
            市场分析结果
        """
        self.logger.info("Running news monitor")
        
        # 获取数据
        fear_greed = self.get_fear_greed_index()
        funding_rates = self.get_funding_rates()
        volatility = self.detect_price_volatility()
        
        # 事件分级
        events = self.classify_events(funding_rates, volatility)
        
        # 计算情绪
        sentiment = self.calculate_sentiment(fear_greed, events, volatility)
        
        # 计算建议
        recommendation = self.calculate_recommendation(
            sentiment, events, volatility, fear_greed
        )
        
        # 构建结果
        result = {
            "timestamp": datetime.now().strftime("%Y-%m-%dT%H:%M:%S+08:00"),
            "fear_greed_index": fear_greed,
            "funding_rate": funding_rates,
            "s_level_events": events["s_level"],
            "a_level_events": events["a_level"],
            "sentiment": sentiment,
            "recommendation": recommendation
        }
        
        self.logger.info(f"Market analysis: {json.dumps(result, indent=2)}")
        
        return result


if __name__ == "__main__":
    # 独立运行测试
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    # 加载配置
    import sys
    import os
    sys.path.insert(0, os.path.dirname(__file__))
    from utils import load_config
    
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
    
    # 输出结果
    print(json.dumps(result, indent=2))
