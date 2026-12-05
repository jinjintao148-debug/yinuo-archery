@echo off
rem Yinuo Archery 本地站点自启脚本 (开机自动跑 server.py 8000)
cd /d C:\Users\Lenovo\.nxnosv5-staff\1c87e9980\workspace\foreign-site
rem 如果 8000 已经在跑就不重复启动
netstat -ano | findstr ":8000 " | findstr LISTENING >nul
if not errorlevel 1 exit /b 0
start "" /min python server.py 8000
