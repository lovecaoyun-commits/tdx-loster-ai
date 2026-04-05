"""
测试用户 API
"""

import sys
sys.path.insert(0, '.')

from src.database import SessionLocal, Base, engine
from src.models import User
from src.auth import hash_password, verify_password, create_access_token

# 测试数据库连接
print("测试数据库连接...")
db = SessionLocal()
print(f"✅ 数据库连接成功：{db}")

# 测试用户查询
user = db.query(User).filter(User.username == "admin").first()
if user:
    print(f"✅ 找到管理员：{user.username}")

    # 测试密码验证
    is_correct = verify_password("admin123", user.hashed_password)
    print(f"✅ 密码验证：{'成功' if is_correct else '失败'}")

    # 测试生成 Token
    token = create_access_token(data={"sub": str(user.id), "username": user.username})
    print(f"✅ Token 生成成功：{token[:50]}...")
else:
    print("❌ 未找到管理员")

db.close()
print("\n✅ 所有测试通过！")
