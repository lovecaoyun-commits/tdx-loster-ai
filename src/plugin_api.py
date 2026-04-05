"""
插件市场 API
提供插件上传/下载、评分、评论、热门排行等功能
"""

import os
import hashlib
import shutil
from datetime import datetime
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, status, UploadFile, File, Form, Query
from fastapi.responses import FileResponse, JSONResponse
from sqlalchemy.orm import Session
from pydantic import BaseModel

from .database import get_db
from .auth import get_current_user, User
from .models import Plugin, PluginVersion, PluginRating


router = APIRouter(prefix="/plugins", tags=["插件市场"])

# 插件存储目录
PLUGIN_UPLOAD_DIR = "plugins/upload"
os.makedirs(PLUGIN_UPLOAD_DIR, exist_ok=True)


# ==================== Pydantic 模型 ====================

class PluginCreate(BaseModel):
    """创建插件请求"""
    name: str
    slug: str
    description: str
    long_description: Optional[str] = ""
    category: str = "tool"
    tags: List[str] = []


class PluginUpdate(BaseModel):
    """更新插件请求"""
    name: Optional[str] = None
    description: Optional[str] = None
    long_description: Optional[str] = None
    tags: Optional[List[str]] = None


class PluginVersionCreate(BaseModel):
    """创建插件版本请求"""
    version: str
    changelog: Optional[str] = ""
    min_server_version: Optional[str] = "1.0.0"
    python_version: Optional[str] = ">=3.8"
    dependencies: List[str] = []


class PluginRatingCreate(BaseModel):
    """创建评分请求"""
    rating: int  # 1-5
    title: Optional[str] = ""
    content: Optional[str] = ""


class PluginListResponse(BaseModel):
    """插件列表响应"""
    id: int
    name: str
    slug: str
    description: str
    category: str
    tags: List[str]
    author_name: str
    downloads: int
    avg_rating: float
    total_ratings: int
    latest_version: str
    created_at: datetime

    class Config:
        from_attributes = True


class PluginDetailResponse(PluginListResponse):
    """插件详情响应"""
    long_description: str
    author_id: int
    status: str
    total_comments: int
    created_at: datetime
    updated_at: datetime
    versions: List[dict] = []
    recent_ratings: List[dict] = []


class PluginUploadResponse(BaseModel):
    """插件上传响应"""
    success: bool
    plugin_id: int
    version_id: int
    message: str


# ==================== 辅助函数 ====================

def calculate_file_hash(file_path: str) -> str:
    """计算文件 SHA256 哈希"""
    sha256_hash = hashlib.sha256()
    with open(file_path, "rb") as f:
        for byte_block in iter(lambda: f.read(4096), b""):
            sha256_hash.update(byte_block)
    return sha256_hash.hexdigest()


def get_file_size(file_path: str) -> int:
    """获取文件大小"""
    return os.path.getsize(file_path)


# ==================== 插件管理 API ====================

@router.post("/", response_model=PluginDetailResponse, status_code=status.HTTP_201_CREATED)
async def create_plugin(
    plugin_data: PluginCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建新插件

    - 需要登录
    - 自动设置为草稿状态
    """
    # 检查 slug 是否已存在
    existing = db.query(Plugin).filter(Plugin.slug == plugin_data.slug).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="插件标识符已存在"
        )

    # 创建插件
    plugin = Plugin(
        **plugin_data.model_dump(),
        author_id=current_user.id,
        author_name=current_user.username,
        status="draft"
    )
    db.add(plugin)
    db.commit()
    db.refresh(plugin)

    return plugin


@router.put("/{plugin_id}", response_model=PluginDetailResponse)
async def update_plugin(
    plugin_id: int,
    plugin_data: PluginUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    更新插件信息

    - 只能更新自己的插件
    - 草稿和已发布状态均可编辑
    """
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查：只有作者或管理员可以编辑
    if plugin.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限编辑此插件"
        )

    # 更新字段
    update_data = plugin_data.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(plugin, field, value)

    db.commit()
    db.refresh(plugin)
    return plugin


@router.delete("/{plugin_id}")
async def delete_plugin(
    plugin_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    删除插件

    - 只能删除自己的插件
    - 需要没有下载记录（或管理员可强制删除）
    """
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查
    if plugin.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限删除此插件"
        )

    # 检查是否有下载（非管理员不允许删除有下载的插件）
    if plugin.downloads > 0 and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="插件已有下载记录，无法删除"
        )

    # 删除插件目录
    plugin_dir = os.path.join(PLUGIN_UPLOAD_DIR, str(plugin_id))
    if os.path.exists(plugin_dir):
        shutil.rmtree(plugin_dir)

    # 删除数据库记录（级联删除版本和评分）
    db.delete(plugin)
    db.commit()

    return {"success": True, "message": "插件已删除"}


@router.post("/{plugin_id}/publish")
async def publish_plugin(
    plugin_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    发布插件

    - 需要至少有一个版本
    - 发布后公开可见
    """
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查
    if plugin.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限发布此插件"
        )

    # 检查是否有版本
    version_count = db.query(PluginVersion).filter(
        PluginVersion.plugin_id == plugin_id
    ).count()

    if version_count == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="插件没有版本，无法发布"
        )

    # 更新状态
    plugin.status = "published"
    plugin.published_at = datetime.now()
    db.commit()

    return {"success": True, "message": "插件已发布"}


# ==================== 版本管理 API ====================

@router.post("/{plugin_id}/versions", response_model=dict)
async def upload_version(
    plugin_id: int,
    version: str = Form(...),
    changelog: str = Form(""),
    min_server_version: str = Form("1.0.0"),
    python_version: str = Form(">=3.8"),
    dependencies: str = Form("[]"),
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    上传插件版本

    - 上传 .py 或 .zip 文件
    - 自动计算文件哈希和大小
    """
    import json

    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查
    if plugin.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限上传版本"
        )

    # 验证文件类型
    allowed_extensions = [".py", ".zip"]
    file_ext = os.path.splitext(file.filename)[1].lower()
    if file_ext not in allowed_extensions:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"只允许上传 {'/'.join(allowed_extensions)} 文件"
        )

    # 创建插件目录
    plugin_dir = os.path.join(PLUGIN_UPLOAD_DIR, str(plugin_id))
    os.makedirs(plugin_dir, exist_ok=True)

    # 保存文件
    safe_filename = f"v{version.replace('.', '_')}{file_ext}"
    file_path = os.path.join(plugin_dir, safe_filename)

    with open(file_path, "wb") as buffer:
        shutil.copyfileobj(file.file, buffer)

    # 计算文件信息
    file_hash = calculate_file_hash(file_path)
    file_size = get_file_size(file_path)

    # 解析依赖
    try:
        deps = json.loads(dependencies) if dependencies else []
    except json.JSONDecodeError:
        deps = []

    # 创建版本记录
    plugin_version = PluginVersion(
        plugin_id=plugin_id,
        version=version,
        file_path=file_path,
        file_size=file_size,
        file_hash=file_hash,
        changelog=changelog,
        min_server_version=min_server_version,
        python_version=python_version,
        dependencies=deps,
        is_active=True
    )

    db.add(plugin_version)

    # 更新插件最新版本号
    plugin.latest_version = version
    plugin.updated_at = datetime.now()

    db.commit()
    db.refresh(plugin_version)

    return {
        "success": True,
        "version_id": plugin_version.id,
        "file_size": file_size,
        "file_hash": file_hash,
        "message": f"版本 {version} 上传成功"
    }


@router.get("/{plugin_id}/versions")
async def list_versions(
    plugin_id: int,
    db: Session = Depends(get_db)
):
    """获取插件所有版本"""
    versions = db.query(PluginVersion).filter(
        PluginVersion.plugin_id == plugin_id,
        PluginVersion.is_active == True
    ).order_by(PluginVersion.created_at.desc()).all()

    return [
        {
            "id": v.id,
            "version": v.version,
            "changelog": v.changelog,
            "file_size": v.file_size,
            "file_hash": v.file_hash,
            "min_server_version": v.min_server_version,
            "python_version": v.python_version,
            "dependencies": v.dependencies,
            "created_at": v.created_at,
            "downloaded_at": v.downloaded_at
        }
        for v in versions
    ]


@router.get("/{plugin_id}/versions/{version_id}/download")
async def download_version(
    plugin_id: int,
    version_id: int,
    db: Session = Depends(get_db)
):
    """
    下载插件版本

    - 自动增加下载计数
    """
    version = db.query(PluginVersion).filter(
        PluginVersion.id == version_id,
        PluginVersion.plugin_id == plugin_id,
        PluginVersion.is_active == True
    ).first()

    if not version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="版本不存在"
        )

    # 检查文件是否存在
    if not os.path.exists(version.file_path):
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件文件已丢失"
        )

    # 增加下载计数
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if plugin:
        plugin.downloads += 1
        version.downloaded_at = datetime.now()
        db.commit()

    # 返回文件
    return FileResponse(
        version.file_path,
        filename=os.path.basename(version.file_path),
        media_type="application/zip" if version.file_path.endswith(".zip") else "text/x-python"
    )


# ==================== 插件列表和搜索 ====================

@router.get("", response_model=List[PluginListResponse])
async def list_plugins(
    category: Optional[str] = Query(None, description="分类筛选"),
    tag: Optional[str] = Query(None, description="标签筛选"),
    status: Optional[str] = Query("published", description="状态筛选"),
    sort_by: Optional[str] = Query("downloads", description="排序字段：downloads/rating/created_at"),
    order: Optional[str] = Query("desc", description="排序方向：asc/desc"),
    limit: Optional[int] = Query(20, ge=1, le=100, description="返回数量限制"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    获取插件列表

    - 默认只返回已发布插件
    - 作者可查看自己的草稿
    - 支持分类/标签筛选和排序
    """
    query = db.query(Plugin)

    # 状态筛选
    if status:
        if status == "all" and current_user.role == "admin":
            pass  # 管理员查看全部
        else:
            query = query.filter(Plugin.status == status)

    # 分类筛选
    if category:
        query = query.filter(Plugin.category == category)

    # 标签筛选
    if tag:
        query = query.filter(Plugin.tags.contains([tag]))

    # 作者可查看自己的草稿
    if current_user and status != "all":
        from sqlalchemy import or_
        query = query.filter(
            or_(
                Plugin.status == status,
                Plugin.author_id == current_user.id
            )
        )

    # 排序
    sort_field = getattr(Plugin, sort_by, Plugin.downloads)
    if order == "desc":
        query = query.order_by(sort_field.desc())
    else:
        query = query.order_by(sort_field.asc())

    # 限制数量
    query = query.limit(limit)

    plugins = query.all()

    return [
        PluginListResponse(
            id=p.id,
            name=p.name,
            slug=p.slug,
            description=p.description,
            category=p.category,
            tags=p.tags,
            author_name=p.author_name,
            downloads=p.downloads,
            avg_rating=p.avg_rating,
            total_ratings=p.total_ratings,
            latest_version=p.latest_version,
            created_at=p.created_at
        )
        for p in plugins
    ]


@router.get("/{plugin_id}", response_model=PluginDetailResponse)
async def get_plugin_detail(
    plugin_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """获取插件详情"""
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查：草稿只有作者可见
    if plugin.status == "draft":
        if plugin.author_id != current_user.id and current_user.role != "admin":
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="插件未公开"
            )

    # 增加浏览量
    plugin.views += 1
    db.commit()

    # 获取版本列表
    versions = db.query(PluginVersion).filter(
        PluginVersion.plugin_id == plugin_id,
        PluginVersion.is_active == True
    ).order_by(PluginVersion.created_at.desc()).limit(5).all()

    # 获取最新评分
    ratings = db.query(PluginRating).filter(
        PluginRating.plugin_id == plugin_id,
        PluginRating.is_visible == True
    ).order_by(PluginRating.created_at.desc()).limit(5).all()

    return PluginDetailResponse(
        id=plugin.id,
        name=plugin.name,
        slug=plugin.slug,
        description=plugin.description,
        long_description=plugin.long_description,
        category=plugin.category,
        tags=plugin.tags,
        author_name=plugin.author_name,
        author_id=plugin.author_id,
        downloads=plugin.downloads,
        avg_rating=plugin.avg_rating,
        total_ratings=plugin.total_ratings,
        total_comments=plugin.total_comments,
        latest_version=plugin.latest_version,
        status=plugin.status,
        created_at=plugin.created_at,
        updated_at=plugin.updated_at,
        versions=[
            {
                "id": v.id,
                "version": v.version,
                "file_size": v.file_size,
                "changelog": v.changelog,
                "created_at": v.created_at
            }
            for v in versions
        ],
        recent_ratings=[
            {
                "id": r.id,
                "user_id": r.user_id,
                "rating": r.rating,
                "title": r.title,
                "content": r.content,
                "helpful_count": r.helpful_count,
                "created_at": r.created_at
            }
            for r in ratings
        ]
    )


@router.get("/search")
async def search_plugins(
    q: str = Query(..., description="搜索关键词"),
    category: Optional[str] = Query(None, description="分类筛选"),
    limit: Optional[int] = Query(20, ge=1, le=100, description="返回数量限制"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    搜索插件

    - 支持名称、描述、标签搜索
    """
    from sqlalchemy import or_

    query = db.query(Plugin).filter(
        Plugin.status == "published"
    )

    # 关键词搜索
    search_pattern = f"%{q}%"
    query = query.filter(
        or_(
            Plugin.name.like(search_pattern),
            Plugin.description.like(search_pattern),
            Plugin.long_description.like(search_pattern)
        )
    )

    # 分类筛选
    if category:
        query = query.filter(Plugin.category == category)

    # 排序：按相关性和热度
    query = query.order_by(
        Plugin.downloads.desc(),
        Plugin.avg_rating.desc()
    )

    query = query.limit(limit)
    plugins = query.all()

    return [
        {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "category": p.category,
            "tags": p.tags,
            "author_name": p.author_name,
            "downloads": p.downloads,
            "avg_rating": p.avg_rating,
            "latest_version": p.latest_version
        }
        for p in plugins
    ]


# ==================== 评分和评论 ====================

@router.post("/{plugin_id}/ratings", response_model=dict)
async def create_rating(
    plugin_id: int,
    rating_data: PluginRatingCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    创建评分/评论

    - 评分范围 1-5
    - 每个用户对同一插件只能有一条评分
    """
    # 检查插件是否存在
    plugin = db.query(Plugin).filter(Plugin.id == plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 验证评分范围
    if rating_data.rating < 1 or rating_data.rating > 5:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="评分必须在 1-5 之间"
        )

    # 检查是否已有评分
    existing = db.query(PluginRating).filter(
        PluginRating.plugin_id == plugin_id,
        PluginRating.user_id == current_user.id
    ).first()

    if existing:
        # 更新现有评分
        existing.rating = rating_data.rating
        existing.title = rating_data.title
        existing.content = rating_data.content
        existing.updated_at = datetime.now()
        db.commit()
        db.refresh(existing)

        # 重新计算平均分
        ratings = db.query(PluginRating).filter(
            PluginRating.plugin_id == plugin_id,
            PluginRating.is_visible == True
        ).all()

        if ratings:
            avg_rating = sum(r.rating for r in ratings) / len(ratings)
            plugin.avg_rating = avg_rating
            plugin.total_ratings = len(ratings)
            plugin.total_comments = sum(1 for r in ratings if r.content)
        db.commit()

        return {
            "success": True,
            "message": "评分已更新",
            "rating_id": existing.id
        }

    # 创建新评分
    new_rating = PluginRating(
        plugin_id=plugin_id,
        user_id=current_user.id,
        rating=rating_data.rating,
        title=rating_data.title,
        content=rating_data.content,
        is_visible=True
    )

    db.add(new_rating)
    db.commit()
    db.refresh(new_rating)

    # 更新插件统计
    ratings = db.query(PluginRating).filter(
        PluginRating.plugin_id == plugin_id,
        PluginRating.is_visible == True
    ).all()

    if ratings:
        avg_rating = sum(r.rating for r in ratings) / len(ratings)
        plugin.avg_rating = avg_rating
        plugin.total_ratings = len(ratings)
        plugin.total_comments = sum(1 for r in ratings if r.content)
    db.commit()

    return {
        "success": True,
        "message": "评分成功",
        "rating_id": new_rating.id
    }


@router.put("/ratings/{rating_id}/reply")
async def reply_to_rating(
    rating_id: int,
    reply: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    作者回复评论

    - 只有插件作者可以回复
    """
    rating = db.query(PluginRating).filter(PluginRating.id == rating_id).first()
    if not rating:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )

    plugin = db.query(Plugin).filter(Plugin.id == rating.plugin_id).first()
    if not plugin:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="插件不存在"
        )

    # 权限检查
    if plugin.author_id != current_user.id and current_user.role != "admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="无权限回复此评论"
        )

    rating.author_reply = reply
    rating.author_reply_at = datetime.now()
    db.commit()

    return {"success": True, "message": "回复成功"}


@router.put("/ratings/{rating_id}/helpful")
async def mark_helpful(
    rating_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """标记评论有帮助"""
    rating = db.query(PluginRating).filter(PluginRating.id == rating_id).first()
    if not rating:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="评论不存在"
        )

    rating.helpful_count += 1
    db.commit()

    return {"success": True, "helpful_count": rating.helpful_count}


# ==================== 热门排行 ====================

@router.get("/stats/hot")
async def get_hot_plugins(
    limit: Optional[int] = Query(10, ge=1, le=100, description="返回数量"),
    db: Session = Depends(get_db)
):
    """
    热门插件排行

    - 综合下载量、评分、浏览量计算
    """
    # 按热度排序：下载量 * 0.5 + 评分 * 10 + 浏览量 * 0.1
    plugins = db.query(Plugin).filter(
        Plugin.status == "published"
    ).order_by(
        Plugin.downloads.desc(),
        Plugin.avg_rating.desc(),
        Plugin.views.desc()
    ).limit(limit).all()

    return [
        {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "category": p.category,
            "author_name": p.author_name,
            "downloads": p.downloads,
            "avg_rating": p.avg_rating,
            "views": p.views,
            "hot_score": p.downloads * 0.5 + p.avg_rating * 10 + p.views * 0.1
        }
        for p in plugins
    ]


@router.get("/stats/new")
async def get_new_plugins(
    limit: Optional[int] = Query(10, ge=1, le=100, description="返回数量"),
    db: Session = Depends(get_db)
):
    """最新插件排行"""
    plugins = db.query(Plugin).filter(
        Plugin.status == "published"
    ).order_by(
        Plugin.published_at.desc()
    ).limit(limit).all()

    return [
        {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "category": p.category,
            "author_name": p.author_name,
            "downloads": p.downloads,
            "avg_rating": p.avg_rating,
            "published_at": p.published_at
        }
        for p in plugins
    ]


@router.get("/stats/top-rated")
async def get_top_rated_plugins(
    limit: Optional[int] = Query(10, ge=1, le=100, description="返回数量"),
    db: Session = Depends(get_db)
):
    """评分最高插件排行"""
    plugins = db.query(Plugin).filter(
        Plugin.status == "published",
        Plugin.total_ratings >= 3  # 至少 3 个评分
    ).order_by(
        Plugin.avg_rating.desc(),
        Plugin.total_ratings.desc()
    ).limit(limit).all()

    return [
        {
            "id": p.id,
            "name": p.name,
            "slug": p.slug,
            "description": p.description,
            "category": p.category,
            "author_name": p.author_name,
            "downloads": p.downloads,
            "avg_rating": p.avg_rating,
            "total_ratings": p.total_ratings
        }
        for p in plugins
    ]
