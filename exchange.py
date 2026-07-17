"""Hyperliquid SDK 封装"""
from hyperliquid.info import Info
from hyperliquid.exchange import Exchange
from eth_account import Account
from typing import Dict, List, Optional, Any
import logging
import time

class HyperliquidExchange:
    """Hyperliquid 交易所封装"""
    
    def __init__(self, account_address: str, secret_key: str, testnet: bool = True):
        """初始化
        
        Args:
            account_address: 钱包地址
            secret_key: 私钥
            testnet: 是否使用测试网
        """
        self.logger = logging.getLogger(__name__)
        self.account_address = account_address
        self.testnet = testnet
        
        # 初始化账户
        self.account = Account.from_key(secret_key)
        
        # 初始化 Info 和 Exchange（带重试）
        base_url = "https://api.hyperliquid-testnet.xyz" if testnet else "https://api.hyperliquid.xyz"
        
        max_retries = 3
        for attempt in range(max_retries):
            try:
                self.info = Info(base_url=base_url, skip_ws=True)
                self.exchange = Exchange(
                    self.account,
                    base_url=base_url,
                    account_address=account_address
                )
                self.logger.info(f"Initialized Hyperliquid exchange (testnet={testnet})")
                break
            except Exception as e:
                self.logger.warning(f"Failed to initialize exchange (attempt {attempt+1}/{max_retries}): {e}")
                if attempt < max_retries - 1:
                    time.sleep(2)  # 等待 2 秒后重试
                else:
                    self.logger.error("Failed to initialize exchange after retries, continuing anyway...")
                    # 继续运行，希望下次循环能成功
                    self.info = None
                    self.exchange = None
        
        # 缓存 tick size 和 size decimals
        self._tick_size_cache: Dict[str, float] = {}
        self._sz_decimals_cache: Dict[str, int] = {}
        
        self.logger.info(f"Initialized Hyperliquid exchange (testnet={testnet})")
    
    def get_account_state(self) -> Dict[str, Any]:
        """获取账户状态"""
        try:
            state = self.info.user_state(self.account_address)
            return state
        except Exception as e:
            self.logger.error(f"Failed to get account state: {e}")
            return {}
    
    def get_balance(self) -> float:
        """获取账户余额（统一账户：perp accountValue + spot USDC）"""
        try:
            total = 0.0
            # perp 端
            state = self.get_account_state()
            if state and 'marginSummary' in state:
                total += float(state['marginSummary']['accountValue'])
            # spot 端 USDC
            spot = self.info.spot_user_state(self.account_address)
            if spot and 'balances' in spot:
                for b in spot['balances']:
                    if b['coin'] == 'USDC':
                        total += float(b['total'])
                        break
            return total
        except Exception as e:
            self.logger.error(f"Failed to get balance: {e}")
            return 0.0
    
    def get_positions(self) -> List[Dict[str, Any]]:
        """获取当前持仓"""
        try:
            state = self.get_account_state()
            if state and 'assetPositions' in state:
                return [p for p in state['assetPositions'] if float(p['position']['szi']) != 0]
            return []
        except Exception as e:
            self.logger.error(f"Failed to get positions: {e}")
            return []
    
    def get_mid_price(self, symbol: str) -> Optional[float]:
        """获取中间价"""
        try:
            all_mids = self.info.all_mids()
            if symbol in all_mids:
                return float(all_mids[symbol])
            return None
        except Exception as e:
            self.logger.error(f"Failed to get mid price for {symbol}: {e}")
            return None
    
    def get_tick_size(self, symbol: str) -> float:
        """获取价格 tick size"""
        # 硬编码常见资产的 tick size（Hyperliquid 实际值）
        KNOWN_TICKS = {"BTC": 1.0, "ETH": 0.1, "SOL": 0.01}
        if symbol in KNOWN_TICKS:
            return KNOWN_TICKS[symbol]
        if symbol not in self._tick_size_cache:
            try:
                book = self.info.l2_snapshot(symbol)
                if book and book['levels'][0]:
                    px = book['levels'][0][0]['px']
                    if '.' in px:
                        decimals = len(px.split('.')[1])
                        self._tick_size_cache[symbol] = 10 ** -decimals
                    else:
                        self._tick_size_cache[symbol] = 1.0
                else:
                    self._tick_size_cache[symbol] = 1.0
            except:
                self._tick_size_cache[symbol] = 1.0
        return self._tick_size_cache[symbol]

    def round_price(self, symbol: str, price: float) -> float:
        """按 tick size 取整价格"""
        tick = self.get_tick_size(symbol)
        if tick >= 1:
            return float(round(price / tick) * int(tick))
        decimals = len(str(tick).split('.')[1])
        return round(price, decimals)

    def place_order(
        self,
        symbol: str,
        is_buy: bool,
        size: float,
        price: float,
        reduce_only: bool = False,
        post_only: bool = True
    ) -> Optional[Dict[str, Any]]:
        """下单
        
        Args:
            symbol: 交易对（如 "BTC"）
            is_buy: 是否买入
            size: 数量
            price: 价格（自动按 tick size 取整）
            reduce_only: 是否只减仓
            post_only: 是否只做 maker
        """
        try:
            price = self.round_price(symbol, price)
            order_result = self.exchange.order(
                symbol,
                is_buy,
                size,
                price,
                {
                    "limit": {"tif": "Gtc"},
                    "postOnly": post_only
                },
                reduce_only=reduce_only
            )
            
            self.logger.info(f"Placed order: {symbol} {'BUY' if is_buy else 'SELL'} {size} @ {price}")
            return order_result
        except Exception as e:
            self.logger.error(f"Failed to place order: {e}")
            return None
    
    def place_trigger_order(
        self,
        symbol: str,
        is_buy: bool,
        size: float,
        trigger_px: float,
        limit_px: float,
        tpsl: str = "sl",
        reduce_only: bool = True,
        is_market: bool = True,
    ) -> Optional[Dict[str, Any]]:
        """下触发单（止损/止盈）

        Args:
            symbol: 交易对
            is_buy: 触发后的方向（平多头用 SELL，平空头用 BUY）
            size: 数量
            trigger_px: 触发价格
            limit_px: 触发后的限价（is_market=True 时仅做滑点保护）
            tpsl: "sl" 止损 / "tp" 止盈
            reduce_only: 是否只减仓（默认 True）
            is_market: 触发后是否市价成交（默认 True）

        Returns:
            订单结果
        """
        try:
            trigger_px = self.round_price(symbol, trigger_px)
            limit_px = self.round_price(symbol, limit_px)
            order_type = {
                "trigger": {
                    "triggerPx": trigger_px,
                    "isMarket": is_market,
                    "tpsl": tpsl,
                }
            }
            result = self.exchange.order(
                symbol,
                is_buy,
                size,
                limit_px,
                order_type=order_type,
                reduce_only=reduce_only,
            )
            self.logger.info(
                f"Placed {tpsl.upper()} trigger order: {symbol} "
                f"{'BUY' if is_buy else 'SELL'} {size} trigger@{trigger_px} limit@{limit_px}"
            )
            return result
        except Exception as e:
            self.logger.error(f"Failed to place trigger order: {e}")
            return None

    def cancel_order(self, symbol: str, oid: int) -> bool:
        """撤单"""
        try:
            result = self.exchange.cancel(symbol, oid)
            self.logger.info(f"Cancelled order {oid} for {symbol}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to cancel order: {e}")
            return False
    
    def cancel_all_orders(self, symbol: Optional[str] = None) -> bool:
        """撤销所有订单"""
        try:
            # 获取所有未成交订单
            open_orders = self.get_open_orders(symbol)
            
            if not open_orders:
                self.logger.info(f"No open orders to cancel for {symbol or 'all symbols'}")
                return True
            
            # 逐个撤单
            for order in open_orders:
                oid = order['oid']
                order_symbol = order.get('coin', symbol)
                self.cancel_order(order_symbol, oid)
            
            self.logger.info(f"Cancelled {len(open_orders)} orders for {symbol or 'all symbols'}")
            return True
        except Exception as e:
            self.logger.error(f"Failed to cancel all orders: {e}")
            return False
    
    def get_open_orders(self, symbol: Optional[str] = None) -> List[Dict[str, Any]]:
        """获取未成交订单"""
        try:
            orders = self.info.open_orders(self.account_address)
            if symbol:
                orders = [o for o in orders if o.get('coin') == symbol]
            return orders
        except Exception as e:
            self.logger.error(f"Failed to get open orders: {e}")
            return []
    
    def update_leverage(self, leverage: int, symbol: str, is_cross: bool = True) -> bool:
        """设置杠杆
        
        Args:
            leverage: 杠杆倍数
            symbol: 交易对
            is_cross: 是否全仓模式
            
        Returns:
            是否成功
        """
        try:
            result = self.exchange.update_leverage(leverage, symbol, is_cross=is_cross)
            self.logger.info(f"Updated leverage for {symbol}: {leverage}x (cross={is_cross})")
            return True
        except Exception as e:
            self.logger.error(f"Failed to update leverage: {e}")
            return False
    
    def market_close(self, symbol: str) -> Optional[Dict[str, Any]]:
        """市价平仓"""
        try:
            result = self.exchange.market_close(symbol)
            self.logger.info(f"Market closed position for {symbol}")
            return result
        except Exception as e:
            self.logger.error(f"Failed to market close: {e}")
            return None
    
    def get_recent_trades(self, symbol: str, limit: int = 100) -> List[Dict[str, Any]]:
        """获取最近成交"""
        try:
            trades = self.info.user_fills(self.account_address)
            if symbol:
                trades = [t for t in trades if t['coin'] == symbol]
            return trades[:limit]
        except Exception as e:
            self.logger.error(f"Failed to get recent trades: {e}")
            return []
