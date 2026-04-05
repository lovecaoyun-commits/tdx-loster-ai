"""
分布式部署支持模块
支持多节点部署、任务分发和负载均衡
"""

import logging
import asyncio
import hashlib
import json
import socket
import time
from typing import Dict, List, Optional, Any, Callable
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import redis
import uuid

logger = logging.getLogger(__name__)


class NodeStatus(Enum):
    """节点状态"""
    ONLINE = "online"  # 在线
    OFFLINE = "offline"  # 离线
    BUSY = "busy"  # 忙碌
    MAINTENANCE = "maintenance"  # 维护中


class TaskStatus(Enum):
    """任务状态"""
    PENDING = "pending"  # 等待中
    RUNNING = "running"  # 运行中
    COMPLETED = "completed"  # 已完成
    FAILED = "failed"  # 失败
    TIMEOUT = "timeout"  # 超时


class TaskPriority(Enum):
    """任务优先级"""
    LOW = 0  # 低优先级
    NORMAL = 1  # 普通优先级
    HIGH = 2  # 高优先级
    URGENT = 3  # 紧急优先级


@dataclass
class NodeInfo:
    """节点信息"""
    node_id: str  # 节点 ID
    host: str  # 主机地址
    port: int  # 端口
    status: NodeStatus  # 状态
    cpu_usage: float = 0.0  # CPU 使用率
    memory_usage: float = 0.0  # 内存使用率
    active_tasks: int = 0  # 活跃任务数
    max_tasks: int = 10  # 最大任务数
    last_heartbeat: str = ""  # 最后心跳时间
    version: str = "1.0.0"  # 节点版本


@dataclass
class Task:
    """任务定义"""
    task_id: str  # 任务 ID
    task_type: str  # 任务类型
    params: Dict[str, Any]  # 任务参数
    priority: TaskPriority = TaskPriority.NORMAL  # 优先级
    status: TaskStatus = TaskStatus.PENDING  # 状态
    node_id: str = ""  # 分配给的节点 ID
    created_at: str = ""  # 创建时间
    started_at: str = ""  # 开始时间
    completed_at: str = ""  # 完成时间
    result: Any = None  # 任务结果
    error: str = ""  # 错误信息
    retry_count: int = 0  # 重试次数
    max_retries: int = 3  # 最大重试次数
    timeout: int = 300  # 超时时间 (秒)


class DistributedNode:
    """分布式节点"""

    def __init__(
        self,
        node_id: str = None,
        host: str = None,
        port: int = 8001,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_password: str = None,
        max_tasks: int = 10
    ):
        """
        初始化分布式节点

        Args:
            node_id: 节点 ID，为空则自动生成
            host: 节点主机地址
            port: 节点端口
            redis_host: Redis 主机地址
            redis_port: Redis 端口
            redis_password: Redis 密码
            max_tasks: 最大并发任务数
        """
        self.node_id = node_id or self._generate_node_id()
        self.host = host or socket.gethostbyname(socket.gethostname())
        self.port = port
        self.max_tasks = max_tasks

        # Redis 连接
        self.redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            password=redis_password,
            decode_responses=True
        )

        self.status = NodeStatus.ONLINE
        self.active_tasks: Dict[str, Task] = {}
        self.task_handlers: Dict[str, Callable] = {}
        self._running = False

        logger.info(f"分布式节点已初始化：{self.node_id} @ {self.host}:{self.port}")

    def _generate_node_id(self) -> str:
        """生成节点 ID"""
        hostname = socket.gethostname()
        timestamp = str(int(time.time()))
        unique_id = f"{hostname}-{timestamp}-{uuid.uuid4().hex[:8]}"
        return hashlib.md5(unique_id.encode()).hexdigest()[:16]

    def register_handler(self, task_type: str, handler: Callable):
        """注册任务处理器"""
        self.task_handlers[task_type] = handler
        logger.info(f"已注册任务处理器：{task_type}")

    def start(self):
        """启动节点"""
        self._running = True
        self.status = NodeStatus.ONLINE

        # 注册节点
        self._register_node()

        # 启动心跳线程
        import threading
        heartbeat_thread = threading.Thread(target=self._heartbeat_loop, daemon=True)
        heartbeat_thread.start()

        # 启动任务监听
        self._listen_tasks()

    def stop(self):
        """停止节点"""
        self._running = False
        self.status = NodeStatus.OFFLINE

        # 注销节点
        self._unregister_node()

        logger.info(f"节点已停止：{self.node_id}")

    def _register_node(self):
        """注册节点到 Redis"""
        node_data = {
            "node_id": self.node_id,
            "host": self.host,
            "port": self.port,
            "status": self.status.value,
            "max_tasks": self.max_tasks,
            "version": "1.0.0",
            "registered_at": datetime.now().isoformat()
        }

        self.redis_client.hset(f"node:{self.node_id}", mapping=node_data)
        self.redis_client.sadd("nodes:active", self.node_id)
        self.redis_client.expire(f"node:{self.node_id}", 60)  # 60 秒过期

        logger.info(f"节点已注册：{self.node_id}")

    def _unregister_node(self):
        """注销节点"""
        self.redis_client.delete(f"node:{self.node_id}")
        self.redis_client.srem("nodes:active", self.node_id)
        logger.info(f"节点已注销：{self.node_id}")

    def _heartbeat_loop(self):
        """心跳循环"""
        while self._running:
            try:
                # 更新节点状态
                self.redis_client.hset(f"node:{self.node_id}", mapping={
                    "status": self.status.value,
                    "cpu_usage": self._get_cpu_usage(),
                    "memory_usage": self._get_memory_usage(),
                    "active_tasks": len(self.active_tasks),
                    "last_heartbeat": datetime.now().isoformat()
                })
                self.redis_client.expire(f"node:{self.node_id}", 60)
            except Exception as e:
                logger.error(f"心跳更新失败：{e}")

            time.sleep(10)  # 10 秒心跳

    def _get_cpu_usage(self) -> float:
        """获取 CPU 使用率"""
        try:
            import psutil
            return psutil.cpu_percent()
        except:
            return 0.0

    def _get_memory_usage(self) -> float:
        """获取内存使用率"""
        try:
            import psutil
            return psutil.virtual_memory().percent
        except:
            return 0.0

    def _listen_tasks(self):
        """监听任务队列"""
        logger.info(f"开始监听任务队列...")

        while self._running:
            try:
                # 检查是否有容量
                if len(self.active_tasks) >= self.max_tasks:
                    self.status = NodeStatus.BUSY
                    time.sleep(1)
                    continue

                self.status = NodeStatus.ONLINE

                # 从队列获取任务
                task_data = self.redis_client.rpop("task:queue")
                if not task_data:
                    time.sleep(0.5)
                    continue

                # 解析任务
                task_dict = json.loads(task_data)
                task = Task(**task_dict)

                # 检查任务类型是否有处理器
                if task.task_type not in self.task_handlers:
                    logger.warning(f"未找到任务处理器：{task.task_type}")
                    continue

                # 执行任务
                self._execute_task(task)

            except Exception as e:
                logger.error(f"任务监听异常：{e}")
                time.sleep(1)

    def _execute_task(self, task: Task):
        """执行任务"""
        try:
            logger.info(f"开始执行任务：{task.task_id} ({task.task_type})")

            task.status = TaskStatus.RUNNING
            task.node_id = self.node_id
            task.started_at = datetime.now().isoformat()
            self.active_tasks[task.task_id] = task

            # 更新任务状态
            self._update_task_status(task)

            # 执行处理器
            handler = self.task_handlers[task.task_type]
            result = handler(**task.params)

            # 任务完成
            task.status = TaskStatus.COMPLETED
            task.result = result
            task.completed_at = datetime.now().isoformat()

            logger.info(f"任务完成：{task.task_id}")

        except Exception as e:
            logger.error(f"任务执行失败 {task.task_id}: {e}")
            task.status = TaskStatus.FAILED
            task.error = str(e)
            task.retry_count += 1

            # 重试逻辑
            if task.retry_count < task.max_retries:
                logger.info(f"任务重试：{task.task_id} ({task.retry_count}/{task.max_retries})")
                task.status = TaskStatus.PENDING
                self.redis_client.lpush("task:queue", json.dumps(task.__dict__))
            else:
                self._update_task_status(task)

        finally:
            # 移除活跃任务
            if task.task_id in self.active_tasks:
                del self.active_tasks[task.task_id]

    def _update_task_status(self, task: Task):
        """更新任务状态"""
        task_key = f"task:{task.task_id}"
        task_data = {
            "task_id": task.task_id,
            "status": task.status.value,
            "node_id": task.node_id,
            "created_at": task.created_at,
            "started_at": task.started_at,
            "completed_at": task.completed_at,
            "error": task.error,
            "retry_count": task.retry_count
        }

        # 存储任务状态
        self.redis_client.hset(task_key, mapping=task_data)
        self.redis_client.expire(task_key, 3600)  # 1 小时过期

        # 发布状态更新
        self.redis_client.publish("task:update", json.dumps(task_data))


class DistributedScheduler:
    """分布式任务调度器"""

    def __init__(
        self,
        redis_host: str = "localhost",
        redis_port: int = 6379,
        redis_password: str = None
    ):
        """
        初始化调度器

        Args:
            redis_host: Redis 主机地址
            redis_port: Redis 端口
            redis_password: Redis 密码
        """
        self.redis_client = redis.Redis(
            host=redis_host,
            port=redis_port,
            password=redis_password,
            decode_responses=True
        )

        logger.info("分布式调度器已初始化")

    def submit_task(
        self,
        task_type: str,
        params: Dict[str, Any],
        priority: TaskPriority = TaskPriority.NORMAL,
        timeout: int = 300,
        max_retries: int = 3
    ) -> str:
        """
        提交任务

        Args:
            task_type: 任务类型
            params: 任务参数
            priority: 优先级
            timeout: 超时时间
            max_retries: 最大重试次数

        Returns:
            任务 ID
        """
        task_id = self._generate_task_id()

        task = Task(
            task_id=task_id,
            task_type=task_type,
            params=params,
            priority=priority,
            timeout=timeout,
            max_retries=max_retries,
            created_at=datetime.now().isoformat()
        )

        # 根据优先级插入队列
        if priority == TaskPriority.URGENT:
            self.redis_client.lpush("task:queue", json.dumps(task.__dict__))
        elif priority == TaskPriority.HIGH:
            self.redis_client.lpush("task:queue:high", json.dumps(task.__dict__))
            self.redis_client.rpoplpush("task:queue:high", "task:queue")
        else:
            self.redis_client.lpush("task:queue", json.dumps(task.__dict__))

        # 存储任务信息
        self.redis_client.hset(f"task:{task_id}", mapping={
            "task_id": task_id,
            "task_type": task_type,
            "priority": priority.value,
            "status": TaskStatus.PENDING.value,
            "created_at": task.created_at
        })
        self.redis_client.expire(f"task:{task_id}", 3600)

        logger.info(f"任务已提交：{task_id} ({task_type})")
        return task_id

    def _generate_task_id(self) -> str:
        """生成任务 ID"""
        timestamp = str(int(time.time() * 1000))
        unique_id = f"{timestamp}-{uuid.uuid4().hex[:8]}"
        return hashlib.md5(unique_id.encode()).hexdigest()[:16]

    def get_task_status(self, task_id: str) -> Optional[Dict]:
        """获取任务状态"""
        task_data = self.redis_client.hgetall(f"task:{task_id}")
        if not task_data:
            return None

        # 获取结果
        result = self.redis_client.get(f"task:{task_id}:result")
        if result:
            task_data["result"] = json.loads(result)

        return task_data

    def get_active_nodes(self) -> List[NodeInfo]:
        """获取活跃节点"""
        node_ids = self.redis_client.smembers("nodes:active")
        nodes = []

        for node_id in node_ids:
            node_data = self.redis_client.hgetall(f"node:{node_id}")
            if node_data:
                # 检查是否过期
                ttl = self.redis_client.ttl(f"node:{node_id}")
                if ttl < 0:
                    continue

                node = NodeInfo(
                    node_id=node_data.get("node_id"),
                    host=node_data.get("host"),
                    port=int(node_data.get("port")),
                    status=NodeStatus(node_data.get("status", "offline")),
                    cpu_usage=float(node_data.get("cpu_usage", 0)),
                    memory_usage=float(node_data.get("memory_usage", 0)),
                    active_tasks=int(node_data.get("active_tasks", 0)),
                    max_tasks=int(node_data.get("max_tasks", 10)),
                    last_heartbeat=node_data.get("last_heartbeat", ""),
                    version=node_data.get("version", "1.0.0")
                )
                nodes.append(node)

        return nodes

    def get_queue_stats(self) -> Dict:
        """获取队列统计"""
        queue_length = self.redis_client.llen("task:queue")
        queue_high = self.redis_client.llen("task:queue:high")

        active_nodes = len(self.get_active_nodes())

        return {
            "pending_tasks": queue_length + queue_high,
            "high_priority_tasks": queue_high,
            "active_nodes": active_nodes,
            "timestamp": datetime.now().isoformat()
        }

    def wait_for_task(self, task_id: str, timeout: int = 60) -> Optional[Dict]:
        """等待任务完成"""
        start_time = time.time()

        while time.time() - start_time < timeout:
            status = self.get_task_status(task_id)
            if not status:
                return None

            current_status = status.get("status")
            if current_status in [TaskStatus.COMPLETED.value, TaskStatus.FAILED.value]:
                return status

            time.sleep(1)

        return None


class DistributedTaskExecutor:
    """分布式任务执行器"""

    def __init__(
        self,
        node_id: str = None,
        redis_config: Dict = None,
        max_tasks: int = 10
    ):
        """
        初始化任务执行器

        Args:
            node_id: 节点 ID
            redis_config: Redis 配置
            max_tasks: 最大并发任务数
        """
        redis_config = redis_config or {}
        self.node = DistributedNode(
            node_id=node_id,
            max_tasks=max_tasks,
            **redis_config
        )

        # 注册默认任务处理器
        self._register_default_handlers()

    def _register_default_handlers(self):
        """注册默认任务处理器"""
        # 回测任务
        self.node.register_handler("backtest", self._handle_backtest)

        # 选股任务
        self.node.register_handler("stock_screen", self._handle_stock_screen)

        # 资金流分析任务
        self.node.register_handler("flow_analysis", self._handle_flow_analysis)

        logger.info("默认任务处理器已注册")

    def _handle_backtest(self, **params) -> Dict:
        """处理回测任务"""
        logger.info(f"执行回测任务：{params}")
        # TODO: 调用回测框架
        return {"status": "success", "result": {}}

    def _handle_stock_screen(self, **params) -> Dict:
        """处理选股任务"""
        logger.info(f"执行选股任务：{params}")
        # TODO: 调用 AI 选股模块
        return {"status": "success", "result": {}}

    def _handle_flow_analysis(self, **params) -> Dict:
        """处理资金流分析任务"""
        logger.info(f"执行资金流分析任务：{params}")
        # TODO: 调用资金流分析模块
        return {"status": "success", "result": {}}

    def start(self):
        """启动执行器"""
        logger.info("启动分布式任务执行器...")
        self.node.start()

    def stop(self):
        """停止执行器"""
        self.node.stop()
        logger.info("分布式任务执行器已停止")


# ============== 便捷函数 ==============

def create_executor(
    node_id: str = None,
    redis_host: str = "localhost",
    redis_port: int = 6379,
    redis_password: str = None,
    max_tasks: int = 10
) -> DistributedTaskExecutor:
    """创建任务执行器"""
    return DistributedTaskExecutor(
        node_id=node_id,
        redis_config={
            "redis_host": redis_host,
            "redis_port": redis_port,
            "redis_password": redis_password
        },
        max_tasks=max_tasks
    )


def create_scheduler(
    redis_host: str = "localhost",
    redis_port: int = 6379,
    redis_password: str = None
) -> DistributedScheduler:
    """创建任务调度器"""
    return DistributedScheduler(
        redis_host=redis_host,
        redis_port=redis_port,
        redis_password=redis_password
    )


# ============== 命令行入口 ==============

def main():
    """命令行入口"""
    import argparse

    parser = argparse.ArgumentParser(description="分布式任务执行器")
    parser.add_argument("--node-id", type=str, help="节点 ID")
    parser.add_argument("--redis-host", type=str, default="localhost", help="Redis 主机")
    parser.add_argument("--redis-port", type=int, default=6379, help="Redis 端口")
    parser.add_argument("--max-tasks", type=int, default=10, help="最大并发任务数")

    args = parser.parse_args()

    executor = create_executor(
        node_id=args.node_id,
        redis_host=args.redis_host,
        redis_port=args.redis_port,
        max_tasks=args.max_tasks
    )

    try:
        executor.start()
    except KeyboardInterrupt:
        executor.stop()


if __name__ == "__main__":
    main()
