@echo off
chcp 65001 >nul
rem Double-click installer: checks the environment, installs for Codex and/or Claude Code (Install-Codex.ps1) and keeps the window open.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Codex.ps1" -Pause
