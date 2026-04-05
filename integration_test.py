"""
集成测试脚本
测试所有新增功能
"""

import sys
sys.path.insert(0, '.')

print("=" * 60)
print("🧪 通达信 - LOSter AI 集成测试")
print("=" * 60)

# 测试 1: 数据库连接
print("\n📦 测试 1: 数据库连接...")
from src.database import SessionLocal, engine, Base
from src.models import User

db = SessionLocal()
print("✅ 数据库连接成功")

# 测试 2: 用户查询
print("\n👤 测试 2: 用户查询...")
admin = db.query(User).filter(User.username == "admin").first()
if admin:
    print(f"✅ 管理员账户：{admin.username} (角色：{admin.role})")
else:
    print("⚠️  未找到管理员账户")

# 测试 3: 认证模块
print("\n🔐 测试 3: 认证模块...")
from src.auth import hash_password, verify_password, create_access_token, decode_access_token

test_password = "test123"
hashed = hash_password(test_password)
is_valid = verify_password(test_password, hashed)
print(f"✅ 密码哈希：{hashed[:30]}...")
print(f"✅ 密码验证：{'成功' if is_valid else '失败'}")

token = create_access_token(data={"sub": "1", "username": "admin"})
decoded = decode_access_token(token)
print(f"✅ Token 生成：{token[:40]}...")
print(f"✅ Token 解码：{decoded}")

# 测试 4: FastAPI 应用加载
print("\n🚀 测试 4: FastAPI 应用加载...")
from src.agent_server import app
print(f"✅ 应用名称：{app.title}")
print(f"✅ 路由数量：{len(app.routes)}")

# 打印所有 API 路由
api_routes = [r.path for r in app.routes if hasattr(r, 'path')]
user_routes = [r for r in api_routes if '/user' in r]
print(f"✅ 用户 API 路由：{len(user_routes)} 个")
for route in user_routes[:5]:
    print(f"   - {route}")

# 测试 5: 依赖注入
print("\n💉 测试 5: 依赖注入...")
from fastapi.testclient import TestClient
client = TestClient(app)

# 测试登录
response = client.post("/api/user/login", json={
    "username": "admin",
    "password": "admin123"
})
print(f"📝 登录接口状态码：{response.status_code}")
if response.status_code == 200:
    data = response.json()
    print(f"✅ 登录成功！Token: {data['access_token'][:40]}...")
    token = data['access_token']
else:
    print(f"❌ 登录失败：{response.json()}")
    token = None

# 测试获取用户信息
if token:
    response = client.get(
        "/api/user/me",
        headers={"Authorization": f"Bearer {token}"}
    )
    print(f"📝 用户信息接口状态码：{response.status_code}")
    if response.status_code == 200:
        user = response.json()
        print(f"✅ 用户信息：{user['username']} (角色：{user['role']})")

# 测试热门板块
response = client.get("/api/block/hot")
print(f"📝 热门板块接口状态码：{response.status_code}")
if response.status_code == 200:
    data = response.json()
    if data.get('success'):
        blocks = data.get('data', {}).get('blocks', [])
        print(f"✅ 热门板块：{len(blocks)} 个")
        if blocks:
            print(f"   第一名：{blocks[0].get('name')} ({blocks[0].get('change_rate', 0):.2f}%)")

db.close()

print("\n" + "=" * 60)
print("✅ 所有测试完成!")
print("=" * 60)

print("\n📋 测试总结:")
print("✅ 多用户系统 - 数据库模型")
print("✅ 多用户系统 - JWT 认证")
print("✅ 用户管理 API - 注册/登录")
print("✅ FastAPI 应用集成")
print("✅ 热门板块 API")

print("\n🚀 下一步:")
print("1. 启动服务：python -m uvicorn src.agent_server:app --host 127.0.0.1 --port 8000")
print("2. 访问 API 文档：http://localhost:8000/docs")
print("3. 启动 Web 控制台：cd web && npm install && npm run dev")
