@echo off
cd /d "%~dp0"
title Kanban - HTTPS tunnel (experimental)

echo.
echo Starting free Cloudflare HTTPS tunnel...
echo NOTE: on this network it failed with error 1033.
echo The public address will be saved into tunnel_url.txt
echo.

if not exist cloudflared.exe (
  echo cloudflared.exe not found. Download it from:
  echo https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
  echo and put it into this folder.
  pause
  exit /b 1
)

if exist tunnel_url.txt del tunnel_url.txt
start "Kanban tunnel" /min cloudflared.exe tunnel --no-autoupdate --protocol http2 --url http://127.0.0.1:8000 > tunnel-run.log 2>&1

:wait
powershell -NoProfile -Command "$m = Select-String -Path 'tunnel-run.log' -Pattern 'https://[a-z0-9-]+\.trycloudflare\.com' -ErrorAction SilentlyContinue | Select-Object -First 1; if ($m) { $m.Matches[0].Value | Set-Content 'tunnel_url.txt' -Encoding UTF8 }"
if not exist tunnel_url.txt (
  timeout /t 2 /nobreak >nul
  goto wait
)

set /p URL=<tunnel_url.txt
echo.
echo Public URL: %URL%
echo Saved to tunnel_url.txt
echo Log: tunnel-run.log
echo.
start "" "%URL%"
pause
