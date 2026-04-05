"""
快速启动脚本
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import uvicorn

if __name__ == "__main__":
    uvicorn.run(
        "src.agent_server:app",
        host="0.0.0.0",
        port=8000,
        reload=False,
        log_level="info"
    )
