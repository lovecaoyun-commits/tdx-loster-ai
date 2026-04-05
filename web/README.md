# 通达信 - LOSter AI Web 控制台

## 🚀 快速启动

### 后端服务

```bash
# 安装依赖
pip install -r requirements.txt

# 启动服务
python -m src
```

访问：http://localhost:8000/docs

### 前端控制台

```bash
# 进入 web 目录
cd web

# 安装依赖
npm install

# 启动开发服务器
npm run dev
```

访问：http://localhost:3000

---

## 📋 功能特性

### 多用户系统
- ✅ 用户注册/登录
- ✅ JWT Token 认证
- ✅ QQ 快捷登录
- ✅ 用户配额管理
- ✅ API Key 管理

### Web 控制台
- ✅ 数据看板 - 实时行情、热门板块、API 使用统计
- ✅ 选股中心 - 条件选股、AI 智能选股、策略回测
- 🔄 板块资金流 - 主力资金监控
- 🔄 回测分析 - 策略收益可视化

---

## 🔐 默认管理员

首次启动后，使用以下方式创建管理员：

```python
# 在 Python 环境中执行
from src.database import SessionLocal
from src.models import User
from src.auth import get_password_hash, generate_api_key

db = SessionLocal()
admin = User(
    username="admin",
    hashed_password=get_password_hash("admin123"),
    qq_id="",
    api_key=generate_api_key(),
    role="admin"
)
db.add(admin)
db.commit()
print("管理员创建成功！")
```

---

## 📊 API 接口

### 用户管理
- `POST /api/user/register` - 用户注册
- `POST /api/user/login` - 用户登录
- `POST /api/user/qq/login` - QQ 快捷登录
- `GET /api/user/me` - 获取当前用户信息
- `GET /api/user/quota` - 获取配额使用情况

### 股票功能
- `POST /api/quote` - 获取实时行情
- `POST /api/kline` - 获取 K 线数据
- `POST /api/screen` - 条件选股
- `POST /api/backtest` - 策略回测
- `GET /api/block/hot` - 热门板块排名
- `POST /api/ai/select` - AI 智能选股

---

## 🛠️ 技术栈

**后端**:
- Python 3.11+ / FastAPI
- SQLAlchemy (ORM)
- JWT 认证
- SQLite 数据库

**前端**:
- React 18 + TypeScript
- Vite (构建工具)
- TailwindCSS (样式)
- Zustand (状态管理)
- Recharts (图表)
- Axios (HTTP 客户端)

---

## 📝 更新日志

### v1.1.0 (2026-03-18)
- ✨ 新增多用户系统
- ✨ 新增 Web 控制台
- ✨ 新增 JWT 认证
- ✨ 新增 QQ 快捷登录
- ✨ 新增用户配额管理
- ✨ 新增数据看板页面
- ✨ 新增选股中心页面

### v1.0.0 (2026-03-17)
- ✨ 初始版本发布
- ✨ 策略回测框架
- ✨ 板块资金流分析
- ✨ AI 智能选股
- ✨ 分布式部署
