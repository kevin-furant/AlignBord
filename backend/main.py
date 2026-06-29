from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
import uvicorn

from db.init_db import init_db
from db.database import check_db_health
from routers import upload, query, auth


@asynccontextmanager
async def lifespan(app: FastAPI):
    ok = init_db()
    if not ok:
        print("\n⚠️  ⚠️  ⚠️  数据库未就绪  ⚠️  ⚠️  ⚠️")
        print("   GET /health  查看状态")
        print("   修复后请重启服务\n")
    yield


app = FastAPI(title="AlignBord — 测序数据管理服务", lifespan=lifespan)

# ---- CORS（部署到同一域名时不需要，这里保留用于开发） ----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---- API 路由 ----
app.include_router(upload.router)
app.include_router(query.router)
app.include_router(auth.router)


@app.get("/health")
def health():
    db = check_db_health()
    all_ok = db["status"] == "ok"
    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={"status": "ok" if all_ok else "degraded", "database": db},
    )


# ---- 托管前端静态文件（生产部署用） ----
frontend_dist = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if frontend_dist.exists():
    # 先挂载静态资源
    app.mount("/assets", StaticFiles(directory=str(frontend_dist / "assets")), name="assets")

    # 处理 ICE / favicon 等静态文件
    @app.get("/{filename:path}")
    def serve_frontend(filename: str):
        file_path = frontend_dist / filename
        if file_path.is_file():
            return FileResponse(str(file_path))
        # SPA 回退：所有非 API 请求返回 index.html
        if not filename.startswith("api/"):
            return FileResponse(str(frontend_dist / "index.html"))
        return JSONResponse(status_code=404, content={"detail": "Not found"})

    print(f"[server] 前端静态文件已加载: {frontend_dist}")
else:
    print("[server] 未找到前端构建产物（前端开发模式下请使用 localhost:5173）")

    @app.get("/")
    def root():
        health = check_db_health()
        if health["status"] == "ok":
            return {"msg": "AlignBord API is running", "database": "connected"}
        return {"msg": "AlignBord API is running (degraded mode)", "database": "disconnected", "hint": "GET /health 查看详情"}


if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
