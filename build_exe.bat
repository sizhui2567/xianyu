@echo off
setlocal

cd /d "%~dp0"

set "APP_NAME=XianyuAutoReply"
set "DIST_DIR=%CD%\dist\%APP_NAME%"
set "PLAYWRIGHT_BROWSERS_PATH=%CD%\playwright"

echo [1/6] Upgrading pip...
python -m pip install --upgrade pip
if errorlevel 1 goto :error

echo [2/6] Installing project dependencies...
python -m pip install -r requirements.txt
if errorlevel 1 goto :error

echo [3/6] Installing PyInstaller...
python -m pip install pyinstaller
if errorlevel 1 goto :error

echo [4/6] Preparing Playwright browser files...
if not exist "%PLAYWRIGHT_BROWSERS_PATH%" mkdir "%PLAYWRIGHT_BROWSERS_PATH%"
python -m playwright install chromium
if errorlevel 1 goto :error

echo [5/6] Building the executable bundle...
if exist "build" rmdir /s /q "build"
if exist "%DIST_DIR%" rmdir /s /q "%DIST_DIR%"

python -m PyInstaller ^
  --noconfirm ^
  --clean ^
  --name "%APP_NAME%" ^
  --icon "static\favicon.png" ^
  --onedir ^
  --console ^
  --collect-submodules app ^
  --collect-submodules utils ^
  --collect-all uvicorn ^
  --collect-all playwright ^
  --collect-all DrissionPage ^
  --hidden-import reply_server ^
  --hidden-import XianyuAutoAsync ^
  --hidden-import uvicorn.logging ^
  --hidden-import uvicorn.loops.auto ^
  --hidden-import uvicorn.protocols.http.auto ^
  --hidden-import uvicorn.protocols.websockets.auto ^
  --hidden-import uvicorn.lifespan.on ^
  Start.py
if errorlevel 1 goto :error

echo [6/6] Copying runtime assets...
xcopy "static" "%DIST_DIR%\static" /E /I /Y >nul
if errorlevel 1 goto :error

copy /Y "global_config.yml" "%DIST_DIR%\global_config.yml" >nul
if errorlevel 1 goto :error

copy /Y "captcha_control.html" "%DIST_DIR%\captcha_control.html" >nul
if errorlevel 1 goto :error

if not exist "%DIST_DIR%\utils" mkdir "%DIST_DIR%\utils"
copy /Y "utils\publish_selectors.yaml" "%DIST_DIR%\utils\publish_selectors.yaml" >nul
if errorlevel 1 goto :error

xcopy "playwright" "%DIST_DIR%\playwright" /E /I /Y >nul
if errorlevel 1 goto :error

if not exist "%DIST_DIR%\data" mkdir "%DIST_DIR%\data"
if not exist "%DIST_DIR%\logs" mkdir "%DIST_DIR%\logs"
if not exist "%DIST_DIR%\backups" mkdir "%DIST_DIR%\backups"
if not exist "%DIST_DIR%\static\uploads\images" mkdir "%DIST_DIR%\static\uploads\images"

echo.
echo Build completed successfully.
echo Output: %DIST_DIR%
echo Run: "%DIST_DIR%\%APP_NAME%.exe"

where node >nul 2>nul
if errorlevel 1 (
  echo.
  echo NOTE: node.exe was not found in PATH.
  echo This project uses PyExecJS, so install Node.js on the target machine if needed.
)

exit /b 0

:error
echo.
echo Build failed.
exit /b 1
