"""测试策略缓存加载"""
import sys
import os

# 添加路径
sys.path.insert(0, os.path.dirname(__file__))

from config_loader import load_strategy_cache

def test_load_cache():
    """测试加载缓存"""
    print("测试加载策略缓存...")
    
    try:
        config = load_strategy_cache()
        
        print("\n✅ 成功加载策略缓存")
        print(f"\n版本: {config.get('version')}")
        print(f"更新日期: {config.get('updated')}")
        
        print("\n📊 网格策略配置:")
        grid = config.get('grid', {})
        for key, value in grid.items():
            print(f"  {key}: {value}")
        
        print("\n📈 动量策略配置:")
        momentum = config.get('momentum', {})
        for key, value in momentum.items():
            print(f"  {key}: {value}")
        
        print("\n🛡️ 风控配置:")
        risk = config.get('risk', {})
        for key, value in risk.items():
            print(f"  {key}: {value}")
        
        print("\n💡 经验教训:")
        lessons = config.get('lessons', [])
        if lessons:
            for i, lesson in enumerate(lessons, 1):
                print(f"  {i}. {lesson}")
        else:
            print("  (暂无)")
        
        return True
    
    except Exception as e:
        print(f"\n❌ 加载失败: {e}")
        return False

if __name__ == "__main__":
    success = test_load_cache()
    sys.exit(0 if success else 1)
