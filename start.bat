@echo off
setlocal
chcp 65001 >nul
title Hotel - Docker
pushd "%~dp0" || exit /b 1

echo [1/4] Запускаю тесты...
if not exist ".venv\Scripts\python.exe" (
    echo Не найдено виртуальное окружение. В корне проекта выполни:
    echo py -m venv .venv
    echo .venv\Scripts\python.exe -m pip install -r tests\requirements.txt
    goto error
)
".venv\Scripts\python.exe" -m pytest -v tests
if errorlevel 1 (
    echo Тесты не прошли или не запустились. Запуск Docker отменён.
    goto error
)

if not exist "docker-compose.yaml" (
    echo Рядом со start.bat должен быть docker-compose.yaml.
    goto error
)
if not exist ".env" (
    echo Создай файл .env по образцу .env.example и заполни настройки.
    goto error
)
docker.exe --version >nul 2>&1
if errorlevel 1 (
    echo Docker не найден. Проверь установку Docker Desktop и PATH.
    goto error
)
docker.exe compose config --quiet
if errorlevel 1 goto error

echo [2/4] Проверяю Docker...
docker.exe info >nul 2>&1
if errorlevel 1 (
    echo Запускаю Docker Desktop...
    docker.exe desktop start --timeout 120
    if errorlevel 1 goto error
)

echo [3/4] Запускаю PostgreSQL и приложение...
docker.exe compose up --build --wait --wait-timeout 120
if errorlevel 1 goto error

echo [4/4] Жду готовности API...
for /L %%i in (1,1,30) do (
    curl.exe --noproxy "*" --fail --silent --max-time 2 http://127.0.0.1:8000/openapi.json >nul
    if not errorlevel 1 goto ready
    timeout.exe /t 2 /nobreak >nul
)
echo API не ответил. Последние сообщения контейнеров:
docker.exe compose logs --tail 25 app db
goto error

:ready
echo Готово. Swagger: http://127.0.0.1:8000/docs
echo Открываю браузер...
start "" "http://127.0.0.1:8000/docs"
timeout /t 3 >nul
popd
exit /b 0

:error
echo Не удалось запустить Hotel. Проверь сообщения выше.
pause
popd
exit /b 1

