"""验证配置加载和基本逻辑"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

def test_config_loading():
    """测试配置加载"""
    print("1. 测试配置加载...")
    
    try:
        from config_loader import load_strategy_cache
        config = load_strategy_cache()
        
        # 验证必要的字段
        assert "grid" in config, "缺少 grid 配置"
        assert "momentum" in config, "缺少 momentum 配置"
        assert "risk" in config, "缺少 risk 配置"
        
        # 验证 grid 配置
        grid = config["grid"]
        assert "symbol" in grid
        assert "spread_pct" in grid
        assert "levels" in grid
        assert "leverage" in grid
        
        # 验证 momentum 配置
        momentum = config["momentum"]
        assert "symbols" in momentum
        assert "ema_fast" in momentum
        assert "ema_slow" in momentum
        assert "stop_loss_pct" in momentum
        
        # 验证 risk 配置
        risk = config["risk"]
        assert "max_daily_loss" in risk
        assert "max_total_drawdown" in risk
        assert "max_single_loss" in risk
        
        print("   ✅ 配置加载正常，所有必要字段存在")
        return True
    
    except Exception as e:
        print(f"   ❌ 配置加载失败: {e}")
        return False

def test_risk_manager():
    """测试风险管理器"""
    print("\n2. 测试风险管理器...")
    
    try:
        from risk import RiskManager
        
        # 创建实例（会从缓存加载配置）
        rm = RiskManager()
        
        # 验证参数已加载
        assert rm.max_daily_loss > 0
        assert rm.max_total_drawdown > 0
        assert rm.max_single_loss > 0
        assert rm.margin_ratio_threshold > 0
        
        print(f"   ✅ 风险管理器初始化成功")
        print(f"      max_daily_loss: {rm.max_daily_loss}")
        print(f"      max_total_drawdown: {rm.max_total_drawdown}")
        print(f"      max_single_loss: {rm.max_single_loss}")
        print(f"      margin_ratio_threshold: {rm.margin_ratio_threshold}")
        return True
    
    except Exception as e:
        print(f"   ❌ 风险管理器测试失败: {e}")
        return False

def test_logs_directory():
    """测试日志目录"""
    print("\n3. 测试日志目录...")
    
    logs_dir = os.path.join(os.path.dirname(__file__), "logs")
    
    if os.path.exists(logs_dir) and os.path.isdir(logs_dir):
        print(f"   ✅ 日志目录存在: {logs_dir}")
        return True
    else:
        print(f"   ❌ 日志目录不存在: {logs_dir}")
        return False

def main():
    """主函数"""
    print("=" * 60)
    print("策略缓存系统验证")
    print("=" * 60)
    
    results = []
    
    results.append(test_config_loading())
    results.append(test_risk_manager())
    results.append(test_logs_directory())
    
    print("\n" + "=" * 60)
    if all(results):
        print("✅ 所有测试通过!")
        print("=" * 60)
        return True
    else:
        print(f"❌ {results.count(False)} 个测试失败")
        print("=" * 60)
        return False

if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)
