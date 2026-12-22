@echo off
setlocal EnableExtensions
cd /d "%~dp0"
title AllinOneFlow

if /i "%~1"=="--kontrol" goto :kontrol

echo [1/4] Gerekli araclar kontrol ediliyor...
call :ensure_node || goto :fail
call :ensure_bun || goto :fail

echo [2/4] JavaScript bagimliliklari...
if exist "node_modules" goto :deps_ok
call bun install --frozen-lockfile
if errorlevel 1 goto :fail
:deps_ok
if exist "electron\node_modules\electron\dist\electron.exe" goto :electron_ok
echo Electron indiriliyor...
if not defined ELECTRON_MIRROR set "ELECTRON_MIRROR=https://npmmirror.com/mirrors/electron/"
pushd electron
call bun node_modules\electron\install.js
popd
if not exist "electron\node_modules\electron\dist\electron.exe" goto :fail
:electron_ok

echo [3/4] Python ortami...
call :ensure_uv || goto :fail
if exist ".venv\Scripts\python.exe" goto :api_ok
call bun run setup:api
if errorlevel 1 goto :fail
:api_ok

echo [4/4] AllinOneFlow baslatiliyor...
call bun run --cwd electron dev
exit /b %errorlevel%

:ensure_node
where.exe node >nul 2>nul
if not errorlevel 1 exit /b 0
echo Node.js bulunamadi, kuruluyor...
where.exe winget >nul 2>nul
if not errorlevel 1 call winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
set "PATH=%ProgramFiles%\nodejs;%PATH%"
where.exe node >nul 2>nul
if errorlevel 1 exit /b 1
exit /b 0

:ensure_bun
where.exe bun >nul 2>nul
if not errorlevel 1 exit /b 0
echo Bun bulunamadi, kuruluyor...
powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://bun.sh/install.ps1 | iex"
set "PATH=%USERPROFILE%\.bun\bin;%PATH%"
where.exe bun >nul 2>nul
if errorlevel 1 exit /b 1
exit /b 0

:ensure_uv
where.exe uv >nul 2>nul
if not errorlevel 1 exit /b 0
echo uv bulunamadi, kuruluyor...
where.exe pip >nul 2>nul
if not errorlevel 1 call pip install --user uv >nul 2>&1
where.exe uv >nul 2>nul
if errorlevel 1 powershell -NoProfile -ExecutionPolicy Bypass -Command "irm https://astral.sh/uv/install.ps1 | iex"
set "PATH=%USERPROFILE%\.local\bin;%PATH%"
where.exe uv >nul 2>nul
if errorlevel 1 exit /b 1
exit /b 0

:kontrol
echo Calisma klasoru: %CD%
where.exe node >nul 2>nul && (echo Node.js: bulundu) || (echo Node.js: EKSIK - normal baslatmada kurulur)
where.exe bun >nul 2>nul && (echo Bun: bulundu) || (echo Bun: EKSIK - normal baslatmada kurulur)
where.exe uv >nul 2>nul && (echo uv: bulundu) || (echo uv: EKSIK - normal baslatmada kurulur)
if exist "node_modules" (echo JavaScript paketleri: hazir) else (echo JavaScript paketleri: EKSIK - ilk baslatmada kurulur)
if exist "electron\node_modules\electron\dist\electron.exe" (echo Electron: hazir) else (echo Electron: EKSIK - ilk baslatmada indirilir)
if exist ".venv\Scripts\python.exe" (echo Python ortami: hazir) else (echo Python ortami: EKSIK - ilk baslatmada kurulur)
exit /b 0

:fail
echo.
echo Baslatma basarisiz oldu. Ayrintilar icin yukaridaki mesajlara bak.
echo Gerekirse elle kur: Node.js https://nodejs.org , Bun https://bun.sh/docs/installation , uv https://docs.astral.sh/uv/
if not defined AIO_NO_PAUSE pause
exit /b 1
