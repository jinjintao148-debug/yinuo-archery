@echo off
if "%1"=="username" (echo x-access-token)
if not "%1"=="username" (echo %GH_TOKEN%)
