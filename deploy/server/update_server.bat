@echo off
rem Update the server from the latest D:\webapps\followup\releases\followup_*.zip (Run as administrator)
rem Test system:  update_server.bat -Service Python-FollowUpTest
rem Rollback:     update_server.bat -Zip "D:\webapps\followup\releases\backup_YYYYMMDD_HHMM.zip"
chcp 65001 >nul
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0update_server.ps1" %*
pause
