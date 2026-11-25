@echo off
chcp 65001 >nul
rem Double-click installer: installs the skill for Codex, upgrades an older copy and keeps the window open.
rem Personal records are only touched when a workspace is named: add -Workspace "D:\your folder" when running Install-Codex.ps1 yourself.
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Codex.ps1" -Pause %*
