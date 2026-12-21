@echo off
cd /d "%~dp0"
title Kanban - Internet access launcher
set "LOG=%~dp0internet_setup.log"
echo. > "%LOG%"

net session >nul 2>&1
if %errorlevel% neq 0 (
  echo [non-elevated] requesting UAC >> "%LOG%"
  powershell -NoProfile -Command "Start-Process -FilePath '%~f0' -Verb RunAs"
  exit /b
)

echo [elevated] admin rights OK >> "%LOG%"

powershell -NoProfile -Command "if (-not (Get-NetFirewallRule -DisplayName 'Kanban 8000' -ErrorAction SilentlyContinue)) { New-NetFirewallRule -DisplayName 'Kanban 8000' -Direction Inbound -Protocol TCP -LocalPort 8000 -Action Allow -Profile Any | Out-Null; Write-Host 'Firewall rule Kanban 8000 added' } else { Write-Host 'Firewall rule Kanban 8000 already exists' }" >> "%LOG%" 2>&1

powershell -NoProfile -Command "if (-not (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue)) { Start-Process -FilePath 'python' -ArgumentList '-m','uvicorn','main:app','--host','0.0.0.0','--port','8000','--proxy-headers','--forwarded-allow-ips=*' -WorkingDirectory '%~dp0' -WindowStyle Hidden; Start-Sleep -Seconds 3 }; if (Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue) { Write-Host 'Server listening on 0.0.0.0:8000' } else { Write-Host 'WARNING: server did not start' }" >> "%LOG%" 2>&1

powershell -NoProfile -Command "try { (Invoke-WebRequest -Uri 'https://api.ipify.org' -UseBasicParsing -TimeoutSec 10).Content } catch { '' }" > "%~dp0public_ip.txt" 2>nul
set /p PUBLIC_IP=<"%~dp0public_ip.txt"
set "LAN_IP="
for /f "usebackq delims=" %%I in (`powershell -NoProfile -Command "$s = New-Object Net.Sockets.UdpClient; try { $s.Connect('8.8.8.8', 80); ($s.Client.LocalEndPoint.Address).IPAddressToString } catch { '' } finally { $s.Close() }"`) do set "LAN_IP=%%I"
if not defined LAN_IP set "LAN_IP=127.0.0.1"

echo.
echo Local:    http://127.0.0.1:8000
echo LAN:      http://%LAN_IP%:8000
echo Internet: http://%PUBLIC_IP%:8000
echo Public HTTPS (recommended): run SERVEO.bat, URL is saved to public_url.txt
echo.
echo See install.txt for Serveo HTTPS tunnel and local connection.
echo See DOSTUP_IZ_INTERNETA.txt for port forwarding and other options.
echo.
type "%LOG%"
echo.
pause
