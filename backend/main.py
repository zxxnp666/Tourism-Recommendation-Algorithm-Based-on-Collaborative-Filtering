from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.db.database import import_all_models
from backend.api import auth, poi, preference, route, monitor

# 确保所有 ORM 模型在启动时注册到 SQLAlchemy
import_all_models()

app = FastAPI(
    title="个性化旅游路线生成系统",
    description="基于协同过滤的个性化旅游路线推荐 API",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(poi.router)
app.include_router(preference.router)
app.include_router(route.router)
app.include_router(monitor.router)


@app.get("/")
def root():
    return {"message": "旅游路线推荐系统 API 运行中"}
