"""Hyperliquid 交易 Bot 主程序"""
import sys
import signal
import time
import logging
from typing import Dict, Any

from utils import load_config, setup_logger
from exchange import HyperliquidExchange
from risk import RiskManager
from monitor import Monitor
from strategy.grid import GridStrategy
# from strategy.momentum import MomentumStrategy  # 已取消

class TradingBot:
    """交易 Bot"""
    
    def __init__(self, config_path: str = "config.json"):
        """初始化
        
        Args:
            config_path: 配置文件路径
        """
        # 设置日志
        self.logger = setup_logger()
        
        # 加载配置
        self.logger.info(f"Loading config from {config_path}")
        self.config = load_config(config_path)
        
        # 初始化交易所
        self.exchange = HyperliquidExchange(
            account_address=self.config['account_address'],
            secret_key=self.config['secret_key'],
            testnet=self.config.get('testnet', True)
        )
        
        # 初始化风险管理器
        self.risk_manager = RiskManager()
        
        # 初始化监控
        self.monitor = Monitor(self.exchange, self.risk_manager)
        
        # 初始化策略（从 strategy_cache.json 读取参数）
        self.grid_strategy = GridStrategy(exchange=self.exchange)
        # momentum 策略已取消 (2026-02-17)
        
        self.logger.info("Trading bot initialized")
    
    def run_cycle(self):
        """运行一个交易周期"""
        try:
            self.logger.info("Starting trading cycle")
            
            # 如果 exchange 初始化失败，尝试重新初始化
            if self.exchange.info is None or self.exchange.exchange is None:
                self.logger.warning("Exchange not initialized, attempting to reinitialize...")
                try:
                    from hyperliquid.info import Info
                    from hyperliquid.exchange import Exchange
                    base_url = "https://api.hyperliquid-testnet.xyz" if self.exchange.testnet else "https://api.hyperliquid.xyz"
                    self.exchange.info = Info(base_url=base_url, skip_ws=True)
                    self.exchange.exchange = Exchange(
                        self.exchange.account,
                        base_url=base_url,
                        account_address=self.exchange.account_address
                    )
                    self.logger.info("Exchange reinitialized successfully")
                except Exception as e:
                    self.logger.warning(f"Failed to reinitialize exchange: {e}, skipping cycle")
                    return
            
            # 打印状态
            self.monitor.print_status()
            
            # 检查风险
            risk_check = self.monitor.check_risks()
            
            # 紧急平仓
            if risk_check.get('need_emergency_close'):
                self.logger.error("Emergency close triggered!")
                self.monitor.emergency_close_all()
                return
            
            # 检查是否可以交易
            current_balance = risk_check.get('current_balance', None)
            if not self.risk_manager.can_trade(current_balance):
                self.logger.warning("Trading not allowed due to risk limits")
                return
            
            # 运行网格策略
            self.logger.info("Running grid strategy")
            self.grid_strategy.run()
            
            self.logger.info("Trading cycle completed")
        
        except Exception as e:
            self.logger.error(f"Error in trading cycle: {e}", exc_info=True)
    
    def run(self, interval: int = 60):
        """运行 Bot
        
        Args:
            interval: 运行间隔（秒）
        """
        self.logger.info(f"Starting trading bot (interval={interval}s)")
        
        # 捕获 SIGTERM 使 kill 也能触发 shutdown
        def _handle_sigterm(sig, frame):
            raise SystemExit(0)
        signal.signal(signal.SIGTERM, _handle_sigterm)
        
        try:
            while True:
                self.run_cycle()
                
                self.logger.info(f"Sleeping for {interval} seconds...")
                time.sleep(interval)
        
        except KeyboardInterrupt:
            self.logger.info("Bot stopped by user")
        except (SystemExit, Exception) as e:
            if isinstance(e, SystemExit):
                self.logger.info("Bot stopped by SIGTERM")
            else:
                self.logger.error(f"Fatal error: {e}", exc_info=True)
        finally:
            self.shutdown()
    
    def shutdown(self):
        """关闭 Bot：撤销所有挂单并平仓"""
        self.logger.info("Shutting down — cancelling orders and closing positions...")
        
        try:
            # 1. 撤销所有挂单
            self.exchange.cancel_all_orders()
            self.logger.info("All open orders cancelled")
        except Exception as e:
            self.logger.error(f"Failed to cancel orders during shutdown: {e}")
        
        try:
            # 2. 平掉所有持仓
            positions = self.exchange.get_positions()
            if positions:
                for pos in positions:
                    coin = pos['position']['coin']
                    szi = float(pos['position']['szi'])
                    if szi != 0:
                        self.exchange.market_close(coin)
                        self.logger.info(f"Closed position: {coin} (size={szi})")
                self.logger.info("All positions closed")
            else:
                self.logger.info("No positions to close")
        except Exception as e:
            self.logger.error(f"Failed to close positions during shutdown: {e}")
        
        self.logger.info("Shutdown complete")

def main():
    """主函数"""
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    
    bot = TradingBot(config_path)
    bot.run(interval=60)

if __name__ == "__main__":
    main()
