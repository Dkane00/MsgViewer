@echo off
rem Installs or updates MsgViewer from the files in this folder.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0install.ps1"
pause
