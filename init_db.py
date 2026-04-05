"""
初始化脚本
创建管理员账户并启动服务
"""

import os
import sys

# 添加项目路径
sys.path.insert(0, os.path.dirname(__file__))

from src.database import SessionLocal, Base, engine
from src.models import User, Plugin, PluginVersion, PluginRating
from src.auth import get_password_hash, generate_api_key

def init_db():
    """初始化数据库"""
    print("📦 正在创建数据库表...")
    Base.metadata.create_all(bind=engine)
    print("✅ 数据库表创建成功")

    db = SessionLocal()

    # 检查是否已有管理员
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        print("👑 正在创建管理员账户...")
        admin = User(
            username="admin",
            hashed_password=get_password_hash("admin123"),
            qq_id="",
            api_key=generate_api_key(),
            role="admin",
            quota_daily_calls=10000,
            quota_daily_backtests=100
        )
        db.add(admin)
        db.commit()
        print("✅ 管理员创建成功!")
        print("\n📝 登录信息:")
        print(f"   用户名：admin")
        print(f"   密码：admin123")
        print(f"   API Key: {admin.api_key}")
    else:
        print("ℹ️  管理员账户已存在")

    # 创建测试用户
    test_user = db.query(User).filter(User.username == "test").first()
    if not test_user:
        print("👤 正在创建测试用户...")
        test_user = User(
            username="test",
            hashed_password=get_password_hash("test123"),
            qq_id="123456",
            api_key=generate_api_key(),
            role="user"
        )
        db.add(test_user)
        db.commit()
        print("✅ 测试用户创建成功!")
        print("\n📝 登录信息:")
        print(f"   用户名：test")
        print(f"   密码：test123")

    db.close()
    print("\n✅ 数据库初始化完成!")

if __name__ == "__main__":
    init_db()
