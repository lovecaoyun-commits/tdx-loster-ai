"""
用户数据模型
"""

from sqlalchemy import Column, Integer, String, DateTime, Boolean, JSON, Float
from datetime import datetime
from .database import Base


class User(Base):
    """用户表"""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    qq_id = Column(String, unique=True, index=True, comment="QQ 号")
    username = Column(String, unique=True, index=True, comment="用户名")
    hashed_password = Column(String, comment="加密密码")
    api_key = Column(String, unique=True, index=True, comment="API 密钥")

    # 角色：admin/vip/user
    role = Column(String, default="user", comment="用户角色")

    # 配额
    quota_daily_calls = Column(Integer, default=1000, comment="每日 API 调用次数")
    quota_daily_backtests = Column(Integer, default=10, comment="每日回测次数")

    # 使用统计
    used_calls_today = Column(Integer, default=0, comment="今日已用 API 调用")
    used_backtests_today = Column(Integer, default=0, comment="今日已用回测")
    last_reset_date = Column(String, default="", comment="配额重置日期")

    # 状态
    is_active = Column(Boolean, default=True, comment="是否启用")
    is_verified = Column(Boolean, default=False, comment="是否已验证")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    last_login_at = Column(DateTime, comment="最后登录时间")

    def __repr__(self):
        return f"<User(id={self.id}, username='{self.username}', role='{self.role}')>"


class UserStock(Base):
    """用户自选股"""
    __tablename__ = "user_stocks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, comment="用户 ID")
    stock_code = Column(String, index=True, comment="股票代码")
    stock_name = Column(String, comment="股票名称")
    group_name = Column(String, default="默认", comment="分组名称")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="添加时间")

    __table_args__ = (
        # 确保用户内股票代码不重复
        {'sqlite_autoincrement': True}
    )


class UserStrategy(Base):
    """用户自定义策略"""
    __tablename__ = "user_strategies"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, comment="用户 ID")
    name = Column(String, index=True, comment="策略名称")
    description = Column(String, comment="策略描述")

    # 策略配置 (JSON)
    config = Column(JSON, comment="策略配置")

    # 类型：screen/backtest
    strategy_type = Column(String, default="screen", comment="策略类型")

    # 统计
    total_runs = Column(Integer, default=0, comment="运行次数")
    last_run_at = Column(DateTime, comment="最后运行时间")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")


class BacktestResult(Base):
    """回测结果存储"""
    __tablename__ = "backtest_results"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, index=True, comment="用户 ID")
    strategy_id = Column(Integer, comment="策略 ID")

    # 回测配置
    config = Column(JSON, comment="回测配置")

    # 回测结果
    result = Column(JSON, comment="回测结果 JSON")

    # 关键指标
    total_return = Column(Float, comment="总收益率")
    sharpe_ratio = Column(Float, comment="夏普比率")
    max_drawdown = Column(Float, comment="最大回撤")
    win_rate = Column(Float, comment="胜率")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="回测时间")


class Plugin(Base):
    """插件市场 - 插件主表"""
    __tablename__ = "plugins"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, unique=True, index=True, comment="插件名称")
    slug = Column(String, unique=True, index=True, comment="插件标识符")
    description = Column(String, comment="插件描述")
    long_description = Column(String, comment="详细描述 (Markdown)")

    # 分类：选股/回测/数据/工具
    category = Column(String, default="tool", index=True, comment="插件分类")
    tags = Column(JSON, default=[], comment="标签列表")

    # 作者信息
    author_id = Column(Integer, index=True, comment="作者 ID")
    author_name = Column(String, comment="作者名称")

    # 统计数据
    downloads = Column(Integer, default=0, comment="下载量")
    views = Column(Integer, default=0, comment="浏览量")
    avg_rating = Column(Float, default=0.0, comment="平均评分")
    total_ratings = Column(Integer, default=0, comment="评分总数")
    total_comments = Column(Integer, default=0, comment="评论总数")

    # 状态：published/draft/archived
    status = Column(String, default="draft", index=True, comment="插件状态")

    # 最新版本号
    latest_version = Column(String, comment="最新版本号")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="创建时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")
    published_at = Column(DateTime, comment="发布时间")


class PluginVersion(Base):
    """插件市场 - 插件版本"""
    __tablename__ = "plugin_versions"

    id = Column(Integer, primary_key=True, index=True)
    plugin_id = Column(Integer, index=True, comment="插件 ID")
    version = Column(String, comment="版本号")  # 语义化版本：1.0.0

    # 文件信息
    file_path = Column(String, comment="文件存储路径")
    file_size = Column(Integer, comment="文件大小 (字节)")
    file_hash = Column(String, comment="文件 SHA256 哈希")

    # 版本说明
    changelog = Column(String, comment="更新日志")

    # 兼容性
    min_server_version = Column(String, comment="最低服务器版本要求")
    python_version = Column(String, comment="Python 版本要求")

    # 依赖
    dependencies = Column(JSON, default=[], comment="依赖列表")

    # 状态：active/deprecated
    is_active = Column(Boolean, default=True, comment="是否启用")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="上传时间")
    downloaded_at = Column(DateTime, comment="最后下载时间")

    __table_args__ = (
        # 确保同一插件的版本号不重复
        {'sqlite_autoincrement': True}
    )


class PluginRating(Base):
    """插件市场 - 评分和评论"""
    __tablename__ = "plugin_ratings"

    id = Column(Integer, primary_key=True, index=True)
    plugin_id = Column(Integer, index=True, comment="插件 ID")
    user_id = Column(Integer, index=True, comment="用户 ID")

    # 评分：1-5 星
    rating = Column(Integer, comment="评分 (1-5)")

    # 评论内容
    title = Column(String, comment="评论标题")
    content = Column(String, comment="评论内容")

    # 点赞数
    helpful_count = Column(Integer, default=0, comment="有帮助数")

    # 作者回复
    author_reply = Column(String, comment="作者回复")
    author_reply_at = Column(DateTime, comment="回复时间")

    # 状态
    is_visible = Column(Boolean, default=True, comment="是否可见")

    # 时间戳
    created_at = Column(DateTime, default=datetime.now, comment="评论时间")
    updated_at = Column(DateTime, default=datetime.now, onupdate=datetime.now, comment="更新时间")

    __table_args__ = (
        # 确保用户对同一插件只有一条评论
        {'sqlite_autoincrement': True}
    )
