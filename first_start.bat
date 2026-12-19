@echo off
setlocal
chcp 65001 >nul
title Hotel - First start
pushd "%~dp0" || exit /b 1
set "PY=.venv\Scripts\python.exe"

echo [1/7] Проверяю окружение...
docker.exe --version >nul 2>&1
if errorlevel 1 (
    echo Установите Docker Desktop и проверьте PATH.
    goto error
)
if not exist "%PY%" (
    py -3.11 -m venv .venv
    if errorlevel 1 (
        echo Для создания .venv установите Python 3.11 и Python Launcher.
        goto error
    )
)
"%PY%" -m pip install -q -r tests\requirements.txt
if errorlevel 1 goto error

echo [2/7] Запускаю тесты...
"%PY%" -m pytest -v tests
if errorlevel 1 goto error

echo [3/7] Проверяю конфигурацию...
if not exist ".env" (
    "%PY%" -c "from pathlib import Path; import secrets; template = Path('.env.example').read_text(encoding='utf-8'); config = template.replace('change_me', secrets.token_urlsafe(24)).replace('replace_with_generated_secret', secrets.token_urlsafe(32)); Path('.env').open('x', encoding='utf-8').write(config)"
    if errorlevel 1 goto error
    echo Создан локальный .env со случайным паролем БД и ключом сессии.
)
docker.exe compose config --quiet
if errorlevel 1 goto error

echo [4/7] Запускаю Docker, PostgreSQL и приложение...
docker.exe info >nul 2>&1
if errorlevel 1 (
    docker.exe desktop start --timeout 120
    if errorlevel 1 goto error
)
docker.exe compose up --build --wait --wait-timeout 120
if errorlevel 1 goto error

echo [5/7] Жду готовности API и таблиц...
for /L %%i in (1,1,30) do (
    curl.exe --noproxy "*" --fail --silent --max-time 2 http://127.0.0.1:8000/openapi.json >nul
    if not errorlevel 1 goto ready
    timeout.exe /t 2 /nobreak >nul
)
docker.exe compose logs --tail 25 app db
goto error

:ready
echo [6/7] Загружаю отели, категории, цены и доступность...
docker.exe compose exec -T app python -m scripts.seed
if errorlevel 1 goto error

echo [7/7] Создаю демоаккаунты и назначаю менеджера...
docker.exe compose exec -T app python -m scripts.seed_users
if errorlevel 1 goto error

echo.
echo Сайт готов. Для последующих запусков используйте start.bat.
start "" "http://127.0.0.1:8000/"
pause
popd
exit /b 0

:error
echo Первый запуск прерван. Проверьте сообщения выше.
pause
popd
exit /b 1
