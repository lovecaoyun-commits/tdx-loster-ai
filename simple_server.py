"""
直接启动脚本 - 不使用 uvicorn.run()
"""

import asyncio
from fastapi import FastAPI

app = FastAPI(title="Test")

@app.get("/test")
def test():
    return {"status": "ok"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("simple_server:app", host="127.0.0.1", port=8000)
