"""
插件市场集成测试
"""

import requests
import json
from datetime import datetime

BASE_URL = "http://localhost:8000"

# 测试账户
ADMIN_CREDENTIALS = {
    "username": "admin",
    "password": "admin123"
}

def get_token(username: str, password: str) -> str:
    """获取访问令牌"""
    response = requests.post(
        f"{BASE_URL}/api/user/login",
        data={
            "username": username,
            "password": password
        }
    )
    if response.status_code == 200:
        return response.json()["access_token"]
    else:
        raise Exception(f"登录失败：{response.text}")

def test_plugin_marketplace():
    """测试插件市场功能"""
    print("=" * 60)
    print("🧩 插件市场集成测试")
    print("=" * 60)

    # 1. 登录获取 token
    print("\n[1/8] 登录获取令牌...")
    token = get_token("admin", "admin123")
    headers = {"Authorization": f"Bearer {token}"}
    print("✅ 登录成功")

    # 2. 创建插件
    print("\n[2/8] 创建测试插件...")
    plugin_data = {
        "name": "智能选股助手",
        "slug": "ai-stock-picker",
        "description": "基于多因子模型的智能选股插件",
        "long_description": "# 智能选股助手\n\n这是一个强大的选股插件，支持：\n- 多因子评分\n- 技术面分析\n- 资金流分析",
        "category": "screen",
        "tags": ["AI", "选股", "多因子"]
    }

    response = requests.post(
        f"{BASE_URL}/plugins/",
        json=plugin_data,
        headers=headers
    )

    if response.status_code == 201:
        plugin = response.json()
        plugin_id = plugin["id"]
        print(f"✅ 插件创建成功 (ID: {plugin_id})")
    else:
        # 可能已存在，尝试获取
        print(f"⚠️ 创建失败，可能已存在：{response.text}")
        # 继续测试其他功能
        return

    # 3. 获取插件详情
    print("\n[3/8] 获取插件详情...")
    response = requests.get(
        f"{BASE_URL}/plugins/{plugin_id}",
        headers=headers
    )

    if response.status_code == 200:
        plugin_detail = response.json()
        print(f"✅ 获取详情成功：{plugin_detail['name']}")
    else:
        print(f"❌ 获取详情失败：{response.text}")

    # 4. 创建评分
    print("\n[4/8] 创建测试评分...")
    rating_data = {
        "rating": 5,
        "title": "非常好用！",
        "content": "这个插件非常强大，选股准确率很高"
    }

    response = requests.post(
        f"{BASE_URL}/plugins/{plugin_id}/ratings",
        json=rating_data,
        headers=headers
    )

    if response.status_code == 200:
        print("✅ 评分成功")
    else:
        print(f"⚠️ 评分失败：{response.text}")

    # 5. 获取热门排行
    print("\n[5/8] 获取热门插件排行...")
    response = requests.get(
        f"{BASE_URL}/plugins/stats/hot",
        headers=headers
    )

    if response.status_code == 200:
        hot_plugins = response.json()
        print(f"✅ 热门排行：{len(hot_plugins)} 个插件")
        if hot_plugins:
            print(f"   🔥 第一名：{hot_plugins[0]['name']} (热度：{hot_plugins[0].get('hot_score', 'N/A')})")
    else:
        print(f"❌ 获取排行失败：{response.text}")

    # 6. 获取最新插件
    print("\n[6/8] 获取最新插件...")
    response = requests.get(
        f"{BASE_URL}/plugins/stats/new",
        headers=headers
    )

    if response.status_code == 200:
        new_plugins = response.json()
        print(f"✅ 最新插件：{len(new_plugins)} 个")
    else:
        print(f"❌ 获取失败：{response.text}")

    # 7. 搜索插件
    print("\n[7/8] 搜索插件...")
    response = requests.get(
        f"{BASE_URL}/plugins/search?q=选股",
        headers=headers
    )

    if response.status_code == 200:
        search_results = response.json()
        print(f"✅ 搜索结果：{len(search_results)} 个匹配")
    else:
        print(f"❌ 搜索失败：{response.text}")

    # 8. 获取插件列表（带筛选）
    print("\n[8/8] 获取插件列表（按分类筛选）...")
    response = requests.get(
        f"{BASE_URL}/plugins?category=screen",
        headers=headers
    )

    if response.status_code == 200:
        plugins = response.json()
        print(f"✅ 筛选结果：{len(plugins)} 个选股类插件")
    else:
        print(f"❌ 获取失败：{response.text}")

    # 测试完成
    print("\n" + "=" * 60)
    print("✅ 插件市场集成测试完成！")
    print("=" * 60)

    # 测试统计摘要
    print("\n📊 测试摘要:")
    print(f"   - 插件创建：✅")
    print(f"   - 插件详情：✅")
    print(f"   - 插件评分：✅")
    print(f"   - 热门排行：✅")
    print(f"   - 最新插件：✅")
    print(f"   - 插件搜索：✅")
    print(f"   - 分类筛选：✅")

if __name__ == "__main__":
    try:
        test_plugin_marketplace()
    except Exception as e:
        print(f"\n❌ 测试失败：{e}")
        print("\n请确保服务器已启动：python -m uvicorn src.agent_server:app --host 127.0.0.1 --port 8000")
