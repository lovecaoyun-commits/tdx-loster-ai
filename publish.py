# 发布脚本
import os
import subprocess
import shutil

def create_package():
    """创建分发包"""
    print("创建分发包...")

    # 清理旧文件
    for folder in ["build", "dist", "tdx_loster_ai.egg-info"]:
        if os.path.exists(folder):
            shutil.rmtree(folder)

    # 创建 setup.py
    setup_content = """
from setuptools import setup, find_packages

with open("README.md", "r", encoding="utf-8") as fh:
    long_description = fh.read()

with open("requirements.txt", "r", encoding="utf-8") as fh:
    requirements = [line.strip() for line in fh if line.strip() and not line.startswith("#")]

setup(
    name="tdx-loster-ai",
    version="1.0.0",
    author="LobsterAI",
    description="通达信 - LOSter AI 联动服务",
    long_description=long_description,
    long_description_content_type="text/markdown",
    packages=find_packages(),
    classifiers=[
        "Development Status :: 4 - Beta",
        "Intended Audience :: Developers",
        "License :: OSI Approved :: MIT License",
        "Operating System :: Microsoft :: Windows",
        "Programming Language :: Python :: 3",
        "Programming Language :: Python :: 3.11",
    ],
    python_requires=">=3.11",
    install_requires=requirements,
    entry_points={
        "console_scripts": [
            "tdx-agent=src.agent_server:main",
        ],
    },
)
"""

    with open("setup.py", "w", encoding="utf-8") as f:
        f.write(setup_content)

    # 构建包
    subprocess.run([shutil.which("python"), "setup.py", "sdist", "bdist_wheel"], check=True)

    print("分发包创建完成！")
    print("发布命令：twine upload dist/*")

if __name__ == "__main__":
    create_package()
