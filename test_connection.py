"""测试 Hyperliquid SDK 连接"""
import sys
from utils import load_config, setup_logger
from exchange import HyperliquidExchange

def test_connection(config_path: str = "config.json"):
    """测试连接
    
    Args:
        config_path: 配置文件路径
    """
    logger = setup_logger()
    
    try:
        # 加载配置
        logger.info(f"Loading config from {config_path}")
        config = load_config(config_path)
        
        # 初始化交易所
        logger.info("Initializing exchange...")
        exchange = HyperliquidExchange(
            account_address=config['account_address'],
            secret_key=config['secret_key'],
            testnet=config.get('testnet', True)
        )
        
        # 测试获取账户状态
        logger.info("Testing get_account_state()...")
        state = exchange.get_account_state()
        if state:
            logger.info("✓ Successfully retrieved account state")
            if 'marginSummary' in state:
                margin = state['marginSummary']
                logger.info(f"  Account Value: ${float(margin.get('accountValue', 0)):.2f}")
                logger.info(f"  Total Margin Used: ${float(margin.get('totalMarginUsed', 0)):.2f}")
        else:
            logger.error("✗ Failed to retrieve account state")
            return False
        
        # 测试获取余额
        logger.info("Testing get_balance()...")
        balance = exchange.get_balance()
        logger.info(f"✓ Balance: ${balance:.2f}")
        
        # 测试获取持仓
        logger.info("Testing get_positions()...")
        positions = exchange.get_positions()
        logger.info(f"✓ Open positions: {len(positions)}")
        for pos in positions:
            position = pos['position']
            logger.info(f"  {position['coin']}: {position['szi']}")
        
        # 测试获取中间价
        logger.info("Testing get_mid_price()...")
        for symbol in ['BTC', 'ETH']:
            mid_price = exchange.get_mid_price(symbol)
            if mid_price:
                logger.info(f"✓ {symbol} mid price: ${mid_price:.2f}")
            else:
                logger.warning(f"✗ Failed to get {symbol} mid price")
        
        # 测试获取未成交订单
        logger.info("Testing get_open_orders()...")
        orders = exchange.get_open_orders()
        logger.info(f"✓ Open orders: {len(orders)}")
        
        logger.info("\n" + "=" * 60)
        logger.info("CONNECTION TEST PASSED ✓")
        logger.info("=" * 60)
        logger.info("\nYou can now:")
        logger.info("1. Copy config.json.example to config.json")
        logger.info("2. Fill in your account_address and secret_key")
        logger.info("3. Run: python main.py")
        
        return True
    
    except FileNotFoundError:
        logger.error(f"Config file not found: {config_path}")
        logger.info("\nPlease create config.json from config.json.example:")
        logger.info("  cp config.json.example config.json")
        logger.info("  # Edit config.json with your credentials")
        return False
    
    except Exception as e:
        logger.error(f"Connection test failed: {e}", exc_info=True)
        logger.info("\nTroubleshooting:")
        logger.info("1. Check your account_address and secret_key in config.json")
        logger.info("2. Make sure testnet is set to true for testing")
        logger.info("3. Verify you have funds in your Hyperliquid testnet account")
        return False

def main():
    """主函数"""
    config_path = sys.argv[1] if len(sys.argv) > 1 else "config.json"
    
    success = test_connection(config_path)
    sys.exit(0 if success else 1)

if __name__ == "__main__":
    main()
