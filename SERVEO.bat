@echo off
cd /d "%~dp0"
title Kanban - Serveo HTTPS tunnel (auto-reconnect)

echo.
echo Kanban via Serveo (HTTPS, no account needed)
echo The tunnel auto-reconnects if the connection drops.
echo Close this window to stop.
echo.

powershell -NoProfile -Command "if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) { Start-Process -FilePath 'python' -ArgumentList '-m','uvicorn','main:app','--host','0.0.0.0','--port','8000','--proxy-headers','--forwarded-allow-ips=*' -WorkingDirectory '%~dp0' -WindowStyle Hidden; Start-Sleep -Seconds 3 }; if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { Write-Host 'Local server: OK' } else { Write-Host 'WARNING: local server not running' }"

:loop
if exist "%~dp0serveo.log" del "%~dp0serveo.log"
if exist "%~dp0serveo.out.log" del "%~dp0serveo.out.log"
if exist "%~dp0public_url.txt" del "%~dp0public_url.txt"
> "%TEMP%\serveo_in.txt" echo.
>> "%TEMP%\serveo_in.txt" echo.
start "Kanban Serveo" /min /D "%~dp0" cmd /c "ssh -v -o ConnectTimeout=10 -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o PreferredAuthentications=keyboard-interactive -o NumberOfPasswordPrompts=1 -o ServerAliveInterval=15 -o ExitOnForwardFailure=yes -p 443 -R 80:127.0.0.1:8000 serveo@serveo.net < %TEMP%\serveo_in.txt > serveo.log 2>&1"

set /a WAIT_TRIES=0
:waiturl
powershell -NoProfile -Command "$m = Select-String -Path 'serveo.log' -Pattern 'https://[a-z0-9-]+\.serveousercontent\.com' -ErrorAction SilentlyContinue | Select-Object -First 1; if ($m) { $m.Matches[0].Value | Set-Content 'public_url.txt' -Encoding ASCII }"
if exist "%~dp0public_url.txt" goto urlready
set /a WAIT_TRIES+=1
if %WAIT_TRIES% GEQ 20 goto restart
timeout /t 2 /nobreak >nul
goto waiturl

:urlready
set /p URL=<"%~dp0public_url.txt"
echo.
echo Public URL: %URL%
echo Saved to public_url.txt
echo First visit: click "Continue to Site" on the Serveo warning page.
echo.

python "%~dp0update_public_link.py" >> "%~dp0link_update.log" 2>&1

:waitdrop
powershell -NoProfile -Command "if (Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'ssh.exe' -and $_.CommandLine -match 'serveo' }) { exit 1 } else { exit 0 }"
if errorlevel 1 (
  timeout /t 3 /nobreak >nul
  goto waitdrop
)

echo Tunnel disconnected. Restarting in 3 seconds...
:restart
powershell -NoProfile -Command "Get-CimInstance Win32_Process | Where-Object { $_.Name -eq 'ssh.exe' -and $_.CommandLine -match 'serveo' } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }" >nul 2>&1
timeout /t 3 /nobreak >nul
goto loop
