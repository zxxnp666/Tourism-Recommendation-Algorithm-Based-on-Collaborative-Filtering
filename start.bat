@echo off
echo 启动后端服务...
start cmd /k "cd /d %~dp0 && xtgl\Scripts\python.exe -m uvicorn backend.main:app --reload --port 8000"
timeout /t 2
echo 启动前端服务...
start cmd /k "cd /d %~dp0frontend && npm run dev"
echo.
echo 服务已启动：
echo   后端 API: http://localhost:8000
echo   前端页面: http://localhost:5173
echo   API 文档: http://localhost:8000/docs
pause
