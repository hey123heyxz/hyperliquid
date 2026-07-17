"""验证所有模块是否能正常导入"""
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

def test_imports():
    """测试所有模块导入"""
    print("测试模块导入...\n")
    
    errors = []
    
    # 测试 config_loader
    try:
        from config_loader import load_strategy_cache, save_strategy_cache
        print("✅ config_loader")
    except Exception as e:
        print(f"❌ config_loader: {e}")
        errors.append(("config_loader", e))
    
    # 测试 risk
    try:
        from risk import RiskManager
        print("✅ risk")
    except Exception as e:
        print(f"❌ risk: {e}")
        errors.append(("risk", e))
    
    # 测试 grid strategy
    try:
        from strategy.grid import GridStrategy
        print("✅ strategy.grid")
    except Exception as e:
        print(f"❌ strategy.grid: {e}")
        errors.append(("strategy.grid", e))
    
    # 测试 momentum strategy
    try:
        from strategy.momentum import MomentumStrategy
        print("✅ strategy.momentum")
    except Exception as e:
        print(f"❌ strategy.momentum: {e}")
        errors.append(("strategy.momentum", e))
    
    # 测试 daily_summary
    try:
        from daily_summary import DailySummary
        print("✅ daily_summary")
    except Exception as e:
        print(f"❌ daily_summary: {e}")
        errors.append(("daily_summary", e))
    
    if errors:
        print(f"\n❌ 发现 {len(errors)} 个错误:")
        for module, error in errors:
            print(f"  {module}: {error}")
        return False
    else:
        print("\n✅ 所有模块导入成功!")
        return True

if __name__ == "__main__":
    success = test_imports()
    sys.exit(0 if success else 1)
