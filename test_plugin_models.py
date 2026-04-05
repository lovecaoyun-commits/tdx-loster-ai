"""
插件市场模型测试
测试数据库模型创建和基本操作
"""

import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from src.database import SessionLocal, engine, Base
from src.models import Plugin, PluginVersion, PluginRating, User
from src.auth import get_password_hash

print("=" * 60)
print("🧩 插件市场模型测试")
print("=" * 60)

# 1. 创建表
print("\n[1/5] 创建数据库表...")
Base.metadata.create_all(bind=engine)
print("✅ 表创建成功")

# 2. 创建测试用户
print("\n[2/5] 创建测试用户...")
db = SessionLocal()

test_user = db.query(User).filter(User.username == "plugin_tester").first()
if not test_user:
    test_user = User(
        username="plugin_tester",
        hashed_password=get_password_hash("test123"),
        qq_id="plugin_tester_qq",  # 使用唯一 QQ 号
        api_key="sk_test_plugin",
        role="user"
    )
    db.add(test_user)
    db.commit()
    print("✅ 测试用户创建成功")
else:
    print("ℹ️  测试用户已存在")

# 3. 创建插件
print("\n[3/5] 创建测试插件...")
plugin = Plugin(
    name="智能选股助手",
    slug="ai-stock-picker",
    description="基于多因子模型的智能选股插件",
    long_description="# 智能选股助手\n\n支持多因子评分、技术面分析",
    category="screen",
    tags=["AI", "选股", "多因子"],
    author_id=test_user.id,
    author_name=test_user.username,
    status="published",
    latest_version="1.0.0"
)
db.add(plugin)
db.commit()
db.refresh(plugin)
print(f"✅ 插件创建成功 (ID: {plugin.id})")

# 4. 创建插件版本
print("\n[4/5] 创建插件版本...")
version = PluginVersion(
    plugin_id=plugin.id,
    version="1.0.0",
    file_path="plugins/upload/1/v1_0_0.zip",
    file_size=10240,
    file_hash="abc123def456",
    changelog="初始版本",
    min_server_version="1.0.0",
    python_version=">=3.8",
    dependencies=["pandas", "numpy"],
    is_active=True
)
db.add(version)
db.commit()
print(f"✅ 版本创建成功 (ID: {version.id})")

# 5. 创建评分
print("\n[5/5] 创建测试评分...")
rating = PluginRating(
    plugin_id=plugin.id,
    user_id=test_user.id,
    rating=5,
    title="非常好用！",
    content="这个插件非常强大，选股准确率很高",
    is_visible=True
)
db.add(rating)
db.commit()

# 更新插件统计
plugin.avg_rating = 5.0
plugin.total_ratings = 1
plugin.total_comments = 1
db.commit()
print("✅ 评分创建成功")

# 查询验证
print("\n" + "=" * 60)
print("📊 数据验证:")
print("=" * 60)

plugins = db.query(Plugin).all()
print(f"\n插件总数：{len(plugins)}")
for p in plugins:
    print(f"   - {p.name} (评分：{p.avg_rating}, 下载：{p.downloads})")

versions = db.query(PluginVersion).filter(PluginVersion.plugin_id == plugin.id).all()
print(f"\n插件 '{plugin.name}' 版本数：{len(versions)}")

ratings = db.query(PluginRating).filter(PluginRating.plugin_id == plugin.id).all()
print(f"插件 '{plugin.name}' 评分数：{len(ratings)}")

db.close()

print("\n" + "=" * 60)
print("✅ 插件市场模型测试全部通过!")
print("=" * 60)
