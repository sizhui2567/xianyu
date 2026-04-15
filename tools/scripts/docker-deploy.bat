@echo off
chcp 65001 >nul
setlocal enabledelayedexpansion

REM 闂查奔绠＄悊绯荤粺 Docker 閮ㄧ讲鑴氭湰 (Windows鐗堟湰)
REM 鏀寔蹇€熼儴缃插拰绠＄悊

title 闂查奔绠＄悊绯荤粺 Docker 閮ㄧ讲

REM 脚本已移动到 tools/scripts，先切回仓库根目录
set "SCRIPT_DIR=%~dp0"
for %%I in ("%SCRIPT_DIR%..\..") do set "REPO_ROOT=%%~fI"
cd /d "%REPO_ROOT%"


REM 椤圭洰閰嶇疆
set PROJECT_NAME=xianyu-auto-reply-fix
set COMPOSE_FILE=docker-compose.yml
set "COMPOSE_CMD=docker-compose"

set "COMPOSE_FILE=%COMPOSE_FILE%"

REM 棰滆壊瀹氫箟锛圵indows CMD涓嶆敮鎸丄NSI棰滆壊锛屼娇鐢╡cho浠ｆ浛锛?
set "INFO_PREFIX=[INFO]"
set "SUCCESS_PREFIX=[SUCCESS]"
set "WARNING_PREFIX=[WARNING]"
set "ERROR_PREFIX=[ERROR]"

REM 妫€鏌ヤ緷璧?
echo %INFO_PREFIX% 妫€鏌ョ郴缁熶緷璧?..

where docker >nul 2>&1
if %errorlevel% neq 0 (
    echo %ERROR_PREFIX% Docker 鏈畨瑁咃紝璇峰厛瀹夎 Docker Desktop
    echo 涓嬭浇鍦板潃: https://www.docker.com/products/docker-desktop
    pause
    exit /b 1
)

where docker-compose >nul 2>&1
if %errorlevel% neq 0 (
    docker compose version >nul 2>&1
    if %errorlevel% neq 0 (
        echo %ERROR_PREFIX% Docker Compose 鏈畨瑁咃紝璇峰厛瀹夎 Docker Compose
        pause
        exit /b 1
    ) else (
        set "COMPOSE_CMD=docker compose"
    )
)

echo %SUCCESS_PREFIX% 绯荤粺渚濊禆妫€鏌ラ€氳繃

REM 鍒濆鍖栭厤缃?
echo %INFO_PREFIX% 鍒濆鍖栭厤缃枃浠?..

REM 妫€鏌ュ叧閿枃浠?
if not exist "entrypoint.sh" (
    echo %ERROR_PREFIX% entrypoint.sh 鏂囦欢涓嶅瓨鍦紝Docker瀹瑰櫒灏嗘棤娉曞惎鍔?
    echo %INFO_PREFIX% 璇风‘淇濋」鐩枃浠跺畬鏁?
    pause
    exit /b 1
) else (
    echo %SUCCESS_PREFIX% entrypoint.sh 鏂囦欢宸插瓨鍦?
)

if not exist "global_config.yml" (
    echo %ERROR_PREFIX% global_config.yml 閰嶇疆鏂囦欢涓嶅瓨鍦?
    echo %INFO_PREFIX% 璇风‘淇濋厤缃枃浠跺瓨鍦?
    pause
    exit /b 1
) else (
    echo %SUCCESS_PREFIX% global_config.yml 閰嶇疆鏂囦欢宸插瓨鍦?
)

REM 鍒涘缓蹇呰鐨勭洰褰?
if not exist "data" mkdir data
if not exist "logs" mkdir logs
if not exist "backups" mkdir backups
if not exist "static\uploads\images" mkdir static\uploads\images
echo %SUCCESS_PREFIX% 宸插垱寤哄繀瑕佺殑鐩綍

REM 澶勭悊鍛戒护琛屽弬鏁?
if "%1"=="" goto quick_deploy
if "%1"=="help" goto show_help
if "%1"=="start" goto start_services
if "%1"=="stop" goto stop_services
if "%1"=="restart" goto restart_services
if "%1"=="status" goto show_status
if "%1"=="logs" goto show_logs
if "%1"=="build" goto build_image
if "%1"=="cleanup" goto cleanup
goto unknown_command

:quick_deploy
echo %INFO_PREFIX% 蹇€熼儴缃叉ā寮?
goto build_and_start

:build_image
echo %INFO_PREFIX% 鏋勫缓 Docker 闀滃儚...
set /p use_cn="鏄惁浣跨敤鍥藉唴闀滃儚婧愶紵(y/n): "
if /i "!use_cn!"=="y" (
    set "COMPOSE_FILE=docker-compose-cn.yml"
) else (
    set "COMPOSE_FILE=docker-compose.yml"
)
%COMPOSE_CMD% -f %COMPOSE_FILE% build --no-cache
if %errorlevel% neq 0 (
    echo %ERROR_PREFIX% 闀滃儚鏋勫缓澶辫触
    pause
    exit /b 1
)
echo %SUCCESS_PREFIX% 闀滃儚鏋勫缓瀹屾垚
goto end

:build_and_start
call :build_image
if %errorlevel% neq 0 exit /b 1

:start_services
echo %INFO_PREFIX% 鍚姩鏈嶅姟...
%COMPOSE_CMD% -f %COMPOSE_FILE% up -d
if %errorlevel% neq 0 (
    echo %ERROR_PREFIX% 鏈嶅姟鍚姩澶辫触
    %COMPOSE_CMD% -f %COMPOSE_FILE% logs
    pause
    exit /b 1
)

echo %SUCCESS_PREFIX% 鏈嶅姟鍚姩瀹屾垚

REM 绛夊緟鏈嶅姟灏辩华
echo %INFO_PREFIX% 绛夊緟鏈嶅姟灏辩华...
timeout /t 10 /nobreak >nul

REM 妫€鏌ユ湇鍔＄姸鎬?
%COMPOSE_CMD% -f %COMPOSE_FILE% ps | findstr "Up" >nul
if %errorlevel% equ 0 (
    echo %SUCCESS_PREFIX% 鏈嶅姟杩愯姝ｅ父
    call :show_access_info
) else (
    echo %ERROR_PREFIX% 鏈嶅姟鍚姩澶辫触
    %COMPOSE_CMD% -f %COMPOSE_FILE% logs
    pause
    exit /b 1
)
goto end

:stop_services
echo %INFO_PREFIX% 鍋滄鏈嶅姟...
%COMPOSE_CMD% -f %COMPOSE_FILE% down
echo %SUCCESS_PREFIX% 鏈嶅姟宸插仠姝?
goto end

:restart_services
echo %INFO_PREFIX% 閲嶅惎鏈嶅姟...
%COMPOSE_CMD% -f %COMPOSE_FILE% restart
echo %SUCCESS_PREFIX% 鏈嶅姟宸查噸鍚?
goto end

:show_status
echo %INFO_PREFIX% 鏈嶅姟鐘舵€?
%COMPOSE_CMD% -f %COMPOSE_FILE% ps
echo.
echo %INFO_PREFIX% 璧勬簮浣跨敤:
for /f "tokens=*" %%i in ('%COMPOSE_CMD% -f %COMPOSE_FILE% ps -q') do (
    docker stats --no-stream %%i
)
goto end

:show_logs
if "%2"=="" (
    %COMPOSE_CMD% -f %COMPOSE_FILE% logs -f
) else (
    %COMPOSE_CMD% -f %COMPOSE_FILE% logs -f %2
)
goto end

:cleanup
echo %WARNING_PREFIX% 杩欏皢鍒犻櫎鎵€鏈夊鍣ㄣ€侀暅鍍忓拰鏁版嵁锛岀‘瀹氳缁х画鍚楋紵
set /p confirm="璇疯緭鍏?y 纭: "
if /i "!confirm!"=="y" (
    echo %INFO_PREFIX% 娓呯悊鐜...
    %COMPOSE_CMD% -f %COMPOSE_FILE% down -v --rmi all
    rmdir /s /q data logs backups 2>nul
    echo %SUCCESS_PREFIX% 鐜娓呯悊瀹屾垚
) else (
    echo %INFO_PREFIX% 鍙栨秷娓呯悊鎿嶄綔
)
goto end

:show_access_info
echo.
echo %SUCCESS_PREFIX% 馃帀 閮ㄧ讲瀹屾垚锛?
echo.
set "WEB_PORT=9000"
if /i "%COMPOSE_FILE%"=="docker-compose-cn.yml" set "WEB_PORT=8000"
echo 馃摫 璁块棶鍦板潃:
echo    HTTP: http://localhost:%WEB_PORT%
echo.
echo 馃攼 榛樿鐧诲綍淇℃伅:
echo    鐢ㄦ埛鍚? admin
echo    瀵嗙爜:   admin123
echo.
echo 馃搳 绠＄悊鍛戒护:
echo    鏌ョ湅鐘舵€? %~nx0 status
echo    鏌ョ湅鏃ュ織: %~nx0 logs
echo    閲嶅惎鏈嶅姟: %~nx0 restart
echo    鍋滄鏈嶅姟: %~nx0 stop
echo.
goto :eof

:show_help
echo 闂查奔绠＄悊绯荤粺 Docker 閮ㄧ讲鑴氭湰 (Windows鐗堟湰)
echo.
echo 鐢ㄦ硶: %~nx0 [鍛戒护]
echo.
echo 鍛戒护:
echo   start     鍚姩鏈嶅姟
echo   stop      鍋滄鏈嶅姟
echo   restart   閲嶅惎鏈嶅姟
echo   status    鏌ョ湅鏈嶅姟鐘舵€?
echo   logs      鏌ョ湅鏃ュ織
echo   build     鏋勫缓闀滃儚
echo   cleanup   娓呯悊鐜
echo   help      鏄剧ず甯姪淇℃伅
echo.
echo 绀轰緥:
echo   %~nx0         # 蹇€熼儴缃?
echo   %~nx0 start   # 鍚姩鏈嶅姟
echo   %~nx0 logs    # 鏌ョ湅鏃ュ織
echo.
goto end

:unknown_command
echo %ERROR_PREFIX% 鏈煡鍛戒护: %1
call :show_help
exit /b 1

:end
if "%1"=="" (
    echo.
    echo 鎸変换鎰忛敭閫€鍑?..
    pause >nul
)
