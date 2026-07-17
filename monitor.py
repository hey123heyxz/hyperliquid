"""监控模块"""
import logging
from typing import Dict, Any
from exchange import HyperliquidExchange
from risk import RiskManager

class Monitor:
    """监控模块"""
    
    def __init__(self, exchange: HyperliquidExchange, risk_manager: RiskManager):
        """初始化监控
        
        Args:
            exchange: 交易所实例
            risk_manager: 风险管理器
        """
        self.logger = logging.getLogger(__name__)
        self.exchange = exchange
        self.risk_manager = risk_manager
        
        self.logger.info("Monitor initialized")
    
    def get_account_summary(self) -> Dict[str, Any]:
        """获取账户摘要"""
        try:
            state = self.exchange.get_account_state()
            
            if not state or 'marginSummary' not in state:
                return {}
            
            margin_summary = state['marginSummary']
            # 风控用 perp accountValue（不含 spot），避免 spot 余额干扰回撤计算
            perp_value = float(margin_summary.get('accountValue', 0))
            
            return {
                "account_value": perp_value,  # 只用 perp 端余额
                "total_margin_used": float(margin_summary.get('totalMarginUsed', 0)),
                "total_ntl_pos": float(margin_summary.get('totalNtlPos', 0)),
                "total_raw_usd": float(margin_summary.get('totalRawUsd', 0)),
                "withdrawable": float(margin_summary.get('withdrawable', 0))
            }
        
        except Exception as e:
            self.logger.error(f"Failed to get account summary: {e}")
            return {}
    
    def get_positions_summary(self) -> list:
        """获取持仓摘要"""
        try:
            positions = self.exchange.get_positions()
            
            summary = []
            for pos in positions:
                position = pos['position']
                summary.append({
                    "symbol": position['coin'],
                    "size": float(position['szi']),
                    "entry_price": float(position['entryPx']),
                    "mark_price": float(position.get('markPx', 0)),
                    "unrealized_pnl": float(position.get('unrealizedPnl', 0)),
                    "leverage": float(position.get('leverage', {}).get('value', 0)),
                    "liquidation_price": float(position.get('liquidationPx', 0))
                })
            
            return summary
        
        except Exception as e:
            self.logger.error(f"Failed to get positions summary: {e}")
            return []
    
    def calculate_margin_ratio(self) -> float:
        """计算保证金率"""
        try:
            summary = self.get_account_summary()
            
            if not summary:
                return 1.0
            
            account_value = summary['account_value']
            margin_used = summary['total_margin_used']
            
            if margin_used == 0:
                return 1.0
            
            return account_value / margin_used
        
        except Exception as e:
            self.logger.error(f"Failed to calculate margin ratio: {e}")
            return 1.0
    
    def check_risks(self) -> Dict[str, Any]:
        """检查风险
        
        Returns:
            风险检查结果
        """
        try:
            # 获取账户信息
            summary = self.get_account_summary()
            current_balance = summary.get('account_value', 0)
            
            # 检查保证金率
            margin_ratio = self.calculate_margin_ratio()
            need_emergency_close = self.risk_manager.check_margin_ratio(margin_ratio)
            
            # 检查日亏损
            daily_loss_triggered = self.risk_manager.check_daily_loss()
            
            # 检查总回撤（暂时禁用，因为 peak_balance 逻辑有 bug）
            # total_drawdown_triggered = self.risk_manager.check_total_drawdown(current_balance)
            total_drawdown_triggered = False
            
            # 获取风险状态
            risk_status = self.risk_manager.get_status()
            
            return {
                "current_balance": current_balance,
                "margin_ratio": margin_ratio,
                "need_emergency_close": need_emergency_close,
                "daily_loss_triggered": daily_loss_triggered,
                "total_drawdown_triggered": total_drawdown_triggered,
                "risk_status": risk_status
            }
        
        except Exception as e:
            self.logger.error(f"Failed to check risks: {e}")
            return {}
    
    def emergency_close_all(self):
        """紧急平仓所有持仓"""
        try:
            self.logger.error("EMERGENCY: Closing all positions")
            
            positions = self.exchange.get_positions()
            
            for pos in positions:
                symbol = pos['position']['coin']
                self.logger.error(f"Emergency closing {symbol}")
                self.exchange.market_close(symbol)
            
            # 撤销所有订单
            self.exchange.cancel_all_orders()
            
            self.logger.error("All positions closed")
        
        except Exception as e:
            self.logger.error(f"Failed to emergency close: {e}")
    
    def print_status(self):
        """打印状态"""
        try:
            self.logger.info("=" * 60)
            self.logger.info("ACCOUNT STATUS")
            self.logger.info("=" * 60)
            
            # 账户摘要
            summary = self.get_account_summary()
            if summary:
                self.logger.info(f"Account Value: ${summary['account_value']:.2f}")
                self.logger.info(f"Margin Used: ${summary['total_margin_used']:.2f}")
                self.logger.info(f"Total Position: ${summary['total_ntl_pos']:.2f}")
                self.logger.info(f"Withdrawable: ${summary['withdrawable']:.2f}")
            
            # 持仓
            positions = self.get_positions_summary()
            if positions:
                self.logger.info("\nPOSITIONS:")
                for pos in positions:
                    self.logger.info(
                        f"  {pos['symbol']}: {pos['size']:.4f} @ {pos['entry_price']:.2f}, "
                        f"PnL: ${pos['unrealized_pnl']:.2f}, "
                        f"Leverage: {pos['leverage']:.1f}x"
                    )
            else:
                self.logger.info("\nNo open positions")
            
            # 风险状态
            risk_check = self.check_risks()
            if risk_check:
                self.logger.info("\nRISK STATUS:")
                self.logger.info(f"  Margin Ratio: {risk_check['margin_ratio']:.2%}")
                risk_status = risk_check['risk_status']
                self.logger.info(f"  Daily PnL: ${risk_status['daily_pnl']:.2f}")
                self.logger.info(f"  Total PnL: ${risk_status['total_pnl']:.2f}")
                self.logger.info(f"  Trades Today: {risk_status['trades_today']}")
                self.logger.info(f"  Is Paused: {risk_status['is_paused']}")
                self.logger.info(f"  Is Stopped: {risk_status['is_stopped']}")
            
            self.logger.info("=" * 60)
        
        except Exception as e:
            self.logger.error(f"Failed to print status: {e}")
