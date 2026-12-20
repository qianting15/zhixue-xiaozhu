@echo off
chcp 65001 >nul
cd /d "%~dp0"
title 鲸音学园 - AI 课程学习助手

if not exist ".venv\Scripts\python.exe" (
  echo [1/4] 正在创建 Python 虚拟环境...
  python -m venv .venv || goto :err
  echo [2/4] 正在安装后端依赖...
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple || goto :err
)

if not exist "frontend\dist\index.html" (
  echo [3/4] 正在构建前端页面...
  pushd frontend
  call npm install --no-audit --no-fund || (popd & goto :err)
  call npm run build || (popd & goto :err)
  popd
)

echo [4/4] 正在打开鲸音学园桌面窗口...
start "" ".venv\Scripts\pythonw.exe" desktop.py
goto :eof

:err
echo.
echo 启动失败：请确认已安装 Python 3.10+ 与 Node.js 18+，然后重新运行本脚本。
pause
