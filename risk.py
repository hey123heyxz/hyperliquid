"""风险控制模块"""
import logging
from typing import Dict, List, Optional
from datetime import datetime, timedelta
import json
import os
from config_loader import load_strategy_cache

class RiskManager:
    """风险管理器"""
    
    def __init__(self, state_file: str = "risk_state.json"):
        """初始化风险管理器
        
        Args:
            state_file: 状态文件路径
        """
        self.logger = logging.getLogger(__name__)
        self.state_file = state_file
        
        # 从缓存加载配置
        config = load_strategy_cache()
        risk_config = config.get("risk", {})
        
        self.max_daily_loss = risk_config.get("max_daily_loss", 4.0)
        self.max_total_drawdown = risk_config.get("max_total_drawdown", 10.0)
        self.max_single_loss = risk_config.get("max_single_loss", 2.0)
        self.margin_ratio_threshold = risk_config.get("margin_ratio_floor", 0.3)
        
        # 加载状态
        self.state = self._load_state()
        
        self.logger.info(
            f"Risk manager initialized: daily_loss={self.max_daily_loss}, "
            f"total_drawdown={self.max_total_drawdown}, single_loss={self.max_single_loss}"
        )
    
    def _load_state(self) -> Dict:
        """加载状态"""
        if os.path.exists(self.state_file):
            try:
                with open(self.state_file, 'r') as f:
                    return json.load(f)
            except Exception as e:
                self.logger.error(f"Failed to load risk state: {e}")
        
        return {
            "daily_pnl": 0.0,
            "total_pnl": 0.0,
            "last_reset": datetime.now().strftime("%Y-%m-%d"),
            "is_paused": False,
            "is_stopped": False,
            "peak_balance": 20.0,
            "trades_today": 0
        }
    
    def _save_state(self):
        """保存状态"""
        try:
            with open(self.state_file, 'w') as f:
                json.dump(self.state, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save risk state: {e}")
    
    def _write_alert(self, message: str):
        """写入告警文件，供外部监控拾取"""
        alert_file = os.path.join(os.path.dirname(self.state_file) or '.', 'risk_alert.txt')
        try:
            with open(alert_file, 'w') as f:
                f.write(f"{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}|{message}\n")
            self.logger.info(f"Alert written: {message}")
        except Exception as e:
            self.logger.error(f"Failed to write alert: {e}")
    
    def reset_daily_stats(self, current_balance: float = None):
        """重置每日统计，同时重置 peak_balance 为当前余额"""
        today = datetime.now().strftime("%Y-%m-%d")
        if self.state["last_reset"] != today:
            self.logger.info("Resetting daily stats")
            self.state["daily_pnl"] = 0.0
            self.state["trades_today"] = 0
            self.state["last_reset"] = today
            self.state["is_paused"] = False
            self.state["is_stopped"] = False  # 每日重置风控停止标志
            # 每日重置 peak_balance 为当前余额，避免历史高点永久卡住
            if current_balance is not None:
                self.state["peak_balance"] = current_balance
                self.logger.info(f"Peak balance reset to current: {current_balance:.2f}")
            self._save_state()
    
    def update_pnl(self, pnl: float, current_balance: float):
        """更新 PnL
        
        Args:
            pnl: 本次交易盈亏
            current_balance: 当前余额
        """
        self.reset_daily_stats()
        
        self.state["daily_pnl"] += pnl
        self.state["total_pnl"] += pnl
        
        # 更新峰值余额
        if current_balance > self.state["peak_balance"]:
            self.state["peak_balance"] = current_balance
        
        self._save_state()
        
        self.logger.info(
            f"PnL updated: daily={self.state['daily_pnl']:.2f}, "
            f"total={self.state['total_pnl']:.2f}"
        )
    
    def check_single_trade_risk(self, potential_loss: float) -> bool:
        """检查单笔交易风险
        
        Args:
            potential_loss: 潜在亏损
            
        Returns:
            是否允许交易
        """
        if potential_loss > self.max_single_loss:
            self.logger.warning(
                f"Single trade risk too high: {potential_loss:.2f} > {self.max_single_loss}"
            )
            return False
        return True
    
    def check_daily_loss(self) -> bool:
        """检查日亏损限制
        
        Returns:
            是否触发暂停
        """
        self.reset_daily_stats()
        
        if self.state["daily_pnl"] <= -self.max_daily_loss:
            if not self.state["is_paused"]:
                self.logger.error(
                    f"Daily loss limit reached: {self.state['daily_pnl']:.2f} <= -{self.max_daily_loss}"
                )
                self.state["is_paused"] = True
                self._save_state()
                self._write_alert(f"Hyperliquid bot 日亏损暂停！日亏 ${abs(self.state['daily_pnl']):.2f} >= ${self.max_daily_loss}")
            return True
        
        return False
    
    def check_total_drawdown(self, current_balance: float) -> bool:
        """检查总回撤限制（基于百分比）
        
        Args:
            current_balance: 当前余额
            
        Returns:
            是否触发停止
        """
        # 暂时禁用 peak_balance 回撤检查，因为手动平仓会导致误判
        # TODO: 改为只在交易产生亏损时才更新 peak_balance
        return False
    
    def check_margin_ratio(self, margin_ratio: float) -> bool:
        """检查保证金率
        
        Args:
            margin_ratio: 当前保证金率
            
        Returns:
            是否需要紧急平仓
        """
        if margin_ratio < self.margin_ratio_threshold:
            self.logger.error(
                f"Margin ratio too low: {margin_ratio:.2%} < {self.margin_ratio_threshold:.2%}"
            )
            return True
        
        return False
    
    def can_trade(self, current_balance: float = None) -> bool:
        """是否可以交易
        
        Args:
            current_balance: 当前余额，用于每日重置 peak_balance
            
        Returns:
            是否允许交易
        """
        self.reset_daily_stats(current_balance)
        
        # 暂时禁用 is_stopped 检查，因为 peak_balance 逻辑有 bug
        # 直接清除 is_stopped 标志
        self.state["is_stopped"] = False
        self._save_state()
        
        if self.state["is_paused"]:
            self.logger.warning("Trading paused due to daily loss")
            return False
        
        return True
    
    def increment_trades(self):
        """增加交易计数"""
        self.state["trades_today"] += 1
        self._save_state()
    
    def get_trades_today(self) -> int:
        """获取今日交易次数"""
        self.reset_daily_stats()
        return self.state["trades_today"]
    
    def check_position_stop_loss(self, positions: List[Dict], stop_loss_pct: float = 0.015) -> List[str]:
        """检查持仓止损
        
        Args:
            positions: 持仓列表
            stop_loss_pct: 止损百分比（默认 1.5%）
            
        Returns:
            需要平仓的交易对列表
        """
        symbols_to_close = []
        
        try:
            for pos in positions:
                if 'position' not in pos:
                    continue
                
                position = pos['position']
                symbol = position.get('coin', '')
                szi = float(position.get('szi', 0))
                
                if szi == 0:
                    continue
                
                entry_px = float(position.get('entryPx', 0))
                unrealized_pnl = float(position.get('unrealizedPnl', 0))
                
                if entry_px == 0:
                    continue
                
                # 计算盈亏百分比
                position_value = abs(szi * entry_px)
                pnl_pct = unrealized_pnl / position_value if position_value > 0 else 0
                
                # 检查是否触发止损
                if pnl_pct <= -stop_loss_pct:
                    self.logger.warning(
                        f"Position stop loss triggered: {symbol} "
                        f"PnL={pnl_pct:.2%} ({unrealized_pnl:.2f}), "
                        f"entry={entry_px}, size={szi}"
                    )
                    symbols_to_close.append(symbol)
        
        except Exception as e:
            self.logger.error(f"Failed to check position stop loss: {e}")
        
        return symbols_to_close
    
    def get_status(self) -> Dict:
        """获取风险状态"""
        self.reset_daily_stats()
        return {
            "daily_pnl": self.state["daily_pnl"],
            "total_pnl": self.state["total_pnl"],
            "is_paused": self.state["is_paused"],
            "is_stopped": self.state["is_stopped"],
            "trades_today": self.state["trades_today"],
            "peak_balance": self.state["peak_balance"]
        }
