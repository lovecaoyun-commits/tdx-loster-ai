"""
启动通达信 Agent Server
"""
import sys
import os

# 添加项目根目录到 Python 路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.agent_server import main

if __name__ == "__main__":
    main()
