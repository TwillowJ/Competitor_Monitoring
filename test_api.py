"""测试 API 接口"""

import requests
import json

BASE_URL = "http://localhost:8080/api"

def test_health():
    """测试健康检查"""
    print("测试健康检查...")
    response = requests.get(f"{BASE_URL}/health")
    print(f"状态: {response.status_code}")
    print(f"响应: {response.json()}")
    print()

def test_get_products():
    """测试获取产品列表"""
    print("测试获取产品列表...")
    response = requests.get(f"{BASE_URL}/products")
    print(f"状态: {response.status_code}")
    data = response.json()
    print(f"产品数量: {data.get('count', 0)}")
    if data.get('products'):
        print(f"第一个产品: {data['products'][0]['my_sku']}")
    print()

def test_get_stats():
    """测试获取统计信息"""
    print("测试获取统计信息...")
    response = requests.get(f"{BASE_URL}/monitoring/stats")
    print(f"状态: {response.status_code}")
    stats = response.json()
    print(f"监控产品数: {stats.get('total_products', 0)}")
    print(f"监控竞品数: {stats.get('total_competitors', 0)}")
    print(f"历史记录数: {stats.get('total_records', 0)}")
    print()

def test_get_latest():
    """测试获取最新监控数据"""
    print("测试获取最新监控数据...")
    response = requests.get(f"{BASE_URL}/monitoring/latest")
    print(f"状态: {response.status_code}")
    data = response.json()
    print(f"最新记录数: {data.get('count', 0)}")
    if data.get('data'):
        latest = data['data'][0]
        print(f"最新一条: {latest.get('competitor_name')} - 价格: ¥{latest.get('price')}")
    print()

if __name__ == "__main__":
    print("="*60)
    print("电商竞品监控系统 API 测试")
    print("="*60)
    print()

    try:
        test_health()
        test_get_products()
        test_get_stats()
        test_get_latest()

        print("="*60)
        print("✓ 所有测试完成")
        print("="*60)

    except requests.exceptions.ConnectionError:
        print("❌ 错误: 无法连接到服务器")
        print("请先运行: python start_web.py")
    except Exception as e:
        print(f"❌ 测试失败: {e}")
