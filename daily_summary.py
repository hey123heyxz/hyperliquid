"""每日交易总结"""
import logging
import json
import os
from datetime import datetime, timedelta
from typing import Dict, List, Optional
from exchange import HyperliquidExchange
from config_loader import load_strategy_cache, save_strategy_cache

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

class DailySummary:
    """每日交易总结"""
    
    def __init__(self, exchange: HyperliquidExchange):
        """初始化
        
        Args:
            exchange: 交易所实例
        """
        self.logger = logging.getLogger(__name__)
        self.exchange = exchange
        self.logs_dir = os.path.join(os.path.dirname(__file__), "logs")
        os.makedirs(self.logs_dir, exist_ok=True)
    
    def fetch_daily_trades(self, date: Optional[str] = None) -> List[Dict]:
        """获取当天交易记录
        
        Args:
            date: 日期 (YYYY-MM-DD)，默认今天
            
        Returns:
            交易记录列表
        """
        if date is None:
            date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            # 从 Hyperliquid API 获取用户交易历史
            # 注意：这里需要根据实际 API 调整
            user_fills = self.exchange.info.user_fills(self.exchange.address)
            
            # 过滤当天的交易
            daily_trades = []
            for fill in user_fills:
                # 时间戳转换
                fill_time = datetime.fromtimestamp(fill['time'] / 1000)
                fill_date = fill_time.strftime("%Y-%m-%d")
                
                if fill_date == date:
                    daily_trades.append(fill)
            
            # 保存到日志文件
            log_file = os.path.join(self.logs_dir, f"trades_{date}.json")
            with open(log_file, 'w') as f:
                json.dump(daily_trades, f, indent=2, ensure_ascii=False)
            
            self.logger.info(f"Fetched {len(daily_trades)} trades for {date}")
            return daily_trades
        
        except Exception as e:
            self.logger.error(f"Failed to fetch daily trades: {e}")
            return []
    
    def analyze_trades(self, trades: List[Dict]) -> Dict:
        """分析交易数据
        
        Args:
            trades: 交易记录列表
            
        Returns:
            分析结果
        """
        if not trades:
            return {
                "total_trades": 0,
                "win_rate": 0.0,
                "total_pnl": 0.0,
                "max_win": 0.0,
                "max_loss": 0.0,
                "by_strategy": {},
                "by_hour": {},
                "anomalies": []
            }
        
        total_pnl = 0.0
        wins = 0
        losses = 0
        max_win = 0.0
        max_loss = 0.0
        by_strategy = {}
        by_hour = {}
        
        for trade in trades:
            # 计算 PnL（简化版，实际需要根据开仓平仓配对计算）
            pnl = float(trade.get('closedPnl', 0))
            total_pnl += pnl
            
            if pnl > 0:
                wins += 1
                max_win = max(max_win, pnl)
            elif pnl < 0:
                losses += 1
                max_loss = min(max_loss, pnl)
            
            # 按币种统计
            coin = trade.get('coin', 'UNKNOWN')
            if coin not in by_strategy:
                by_strategy[coin] = {"trades": 0, "pnl": 0.0}
            by_strategy[coin]["trades"] += 1
            by_strategy[coin]["pnl"] += pnl
            
            # 按小时统计
            trade_time = datetime.fromtimestamp(trade['time'] / 1000)
            hour = trade_time.hour
            if hour not in by_hour:
                by_hour[hour] = {"trades": 0, "pnl": 0.0}
            by_hour[hour]["trades"] += 1
            by_hour[hour]["pnl"] += pnl
        
        # 计算胜率
        total_closed = wins + losses
        win_rate = wins / total_closed if total_closed > 0 else 0.0
        
        # 检测异常
        anomalies = []
        
        # 异常1：单笔亏损过大
        if max_loss < -2.0:
            anomalies.append(f"单笔亏损过大: ${max_loss:.2f}")
        
        # 异常2：胜率过低
        if total_closed >= 5 and win_rate < 0.3:
            anomalies.append(f"胜率过低: {win_rate:.1%}")
        
        # 异常3：某个时段亏损集中
        for hour, stats in by_hour.items():
            if stats["trades"] >= 3 and stats["pnl"] < -1.5:
                anomalies.append(f"{hour}:00 时段亏损集中: ${stats['pnl']:.2f}")
        
        return {
            "total_trades": len(trades),
            "win_rate": win_rate,
            "total_pnl": total_pnl,
            "max_win": max_win,
            "max_loss": max_loss,
            "by_strategy": by_strategy,
            "by_hour": by_hour,
            "anomalies": anomalies
        }
    
    def generate_lessons(self, analysis: Dict) -> List[str]:
        """生成经验总结
        
        Args:
            analysis: 分析结果
            
        Returns:
            经验教训列表
        """
        lessons = []
        
        # 基于胜率
        if analysis["win_rate"] > 0.6:
            lessons.append("策略表现良好，保持当前参数")
        elif analysis["win_rate"] < 0.4 and analysis["total_trades"] >= 5:
            lessons.append("胜率偏低，考虑收紧止损或调整入场条件")
        
        # 基于 PnL
        if analysis["total_pnl"] > 2.0:
            lessons.append("今日盈利可观，可适当提高仓位")
        elif analysis["total_pnl"] < -2.0:
            lessons.append("今日亏损较大，建议降低杠杆或暂停交易")
        
        # 基于策略表现
        by_strategy = analysis.get("by_strategy", {})
        if by_strategy:
            best_coin = max(by_strategy.items(), key=lambda x: x[1]["pnl"])
            worst_coin = min(by_strategy.items(), key=lambda x: x[1]["pnl"])
            
            if best_coin[1]["pnl"] > 1.0:
                lessons.append(f"{best_coin[0]} 表现优秀，可增加配置")
            if worst_coin[1]["pnl"] < -1.0:
                lessons.append(f"{worst_coin[0]} 表现不佳，考虑暂停或调整参数")
        
        # 基于异常
        anomalies = analysis.get("anomalies", [])
        if anomalies:
            lessons.append(f"发现异常: {'; '.join(anomalies)}")
        
        return lessons[:3]  # 最多返回 3 条
    
    def suggest_parameter_updates(self, analysis: Dict) -> Dict:
        """建议参数更新
        
        Args:
            analysis: 分析结果
            
        Returns:
            参数更新建议
        """
        updates = {}
        
        # 网格策略：如果频繁成交但盈利不佳，增加 spread
        by_strategy = analysis.get("by_strategy", {})
        if "BTC" in by_strategy:
            btc_stats = by_strategy["BTC"]
            if btc_stats["trades"] > 10 and btc_stats["pnl"] < 0:
                updates["grid.spread_pct"] = 0.20  # 从 0.15% 增加到 0.20%
        
        # 动量策略：如果止损频繁触发，放宽止损
        if analysis["win_rate"] < 0.3 and analysis["total_trades"] >= 5:
            updates["momentum.stop_loss_pct"] = 0.02  # 从 1.5% 放宽到 2%
        
        # 如果单笔亏损过大，降低杠杆
        if analysis["max_loss"] < -2.5:
            updates["grid.leverage"] = 2
            updates["momentum.leverage"] = 3
        
        return updates
    
    def update_strategy_cache(self, lessons: List[str], param_updates: Dict):
        """更新策略缓存
        
        Args:
            lessons: 经验教训
            param_updates: 参数更新
        """
        try:
            config = load_strategy_cache()
            
            # 添加 lessons
            config["lessons"] = lessons
            
            # 更新参数
            for key, value in param_updates.items():
                parts = key.split(".")
                if len(parts) == 2:
                    section, param = parts
                    if section in config:
                        config[section][param] = value
            
            # 记录更新历史
            if "update_history" not in config:
                config["update_history"] = []
            
            config["update_history"].append({
                "date": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "lessons": lessons,
                "param_updates": param_updates
            })
            
            # 保留最近 30 条历史
            config["update_history"] = config["update_history"][-30:]
            
            # 更新日期
            config["updated"] = datetime.now().strftime("%Y-%m-%d")
            
            save_strategy_cache(config)
            self.logger.info("Strategy cache updated")
        
        except Exception as e:
            self.logger.error(f"Failed to update strategy cache: {e}")
    
    def generate_report(self, analysis: Dict, lessons: List[str]) -> str:
        """生成报告文本
        
        Args:
            analysis: 分析结果
            lessons: 经验教训
            
        Returns:
            报告文本
        """
        date = datetime.now().strftime("%Y-%m-%d")
        
        report = f"📊 {date} 交易总结\n\n"
        
        # 基本统计
        report += f"总交易笔数: {analysis['total_trades']}\n"
        report += f"胜率: {analysis['win_rate']:.1%}\n"
        report += f"总 PnL: ${analysis['total_pnl']:.2f}\n"
        report += f"最大单笔盈利: ${analysis['max_win']:.2f}\n"
        report += f"最大单笔亏损: ${analysis['max_loss']:.2f}\n\n"
        
        # 按策略统计
        if analysis["by_strategy"]:
            report += "📈 策略表现:\n"
            for coin, stats in analysis["by_strategy"].items():
                report += f"  {coin}: {stats['trades']} 笔, PnL ${stats['pnl']:.2f}\n"
            report += "\n"
        
        # 活跃时段
        if analysis["by_hour"]:
            active_hours = sorted(
                analysis["by_hour"].items(),
                key=lambda x: x[1]["trades"],
                reverse=True
            )[:3]
            report += "⏰ 活跃时段:\n"
            for hour, stats in active_hours:
                report += f"  {hour}:00 - {stats['trades']} 笔, PnL ${stats['pnl']:.2f}\n"
            report += "\n"
        
        # 异常
        if analysis["anomalies"]:
            report += "⚠️ 异常:\n"
            for anomaly in analysis["anomalies"]:
                report += f"  • {anomaly}\n"
            report += "\n"
        
        # 经验总结
        if lessons:
            report += "💡 经验总结:\n"
            for i, lesson in enumerate(lessons, 1):
                report += f"  {i}. {lesson}\n"
        
        return report
    
    def run(self, date: Optional[str] = None) -> str:
        """执行每日总结
        
        Args:
            date: 日期 (YYYY-MM-DD)，默认今天
            
        Returns:
            报告文本
        """
        self.logger.info("Starting daily summary")
        
        # 获取交易记录
        trades = self.fetch_daily_trades(date)
        
        # 分析交易
        analysis = self.analyze_trades(trades)
        
        # 生成经验总结
        lessons = self.generate_lessons(analysis)
        
        # 建议参数更新
        param_updates = self.suggest_parameter_updates(analysis)
        
        # 更新策略缓存
        if lessons or param_updates:
            self.update_strategy_cache(lessons, param_updates)
        
        # 生成报告
        report = self.generate_report(analysis, lessons)
        
        self.logger.info("Daily summary completed")
        return report


def main():
    """主函数"""
    from utils import load_config
    
    # 加载配置
    config = load_config()
    
    # 初始化交易所
    exchange = HyperliquidExchange(
        config['private_key'],
        testnet=config.get('testnet', True)
    )
    
    # 执行总结
    summary = DailySummary(exchange)
    report = summary.run()
    
    # 输出报告
    print(report)
    
    # 保存报告到文件
    report_file = os.path.join(
        summary.logs_dir,
        f"summary_{datetime.now().strftime('%Y-%m-%d')}.txt"
    )
    with open(report_file, 'w') as f:
        f.write(report)
    
    print(f"\n报告已保存到: {report_file}")


if __name__ == "__main__":
    main()
