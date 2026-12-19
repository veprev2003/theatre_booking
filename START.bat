@echo off
chcp 65001 >nul
set PYTHONIOENCODING=utf-8
cd /d "%~dp0"
set SITELOG=%~dp0site_log.txt
echo.>> "%SITELOG%"
echo ===== %date% %time% Запуск сайта>> "%SITELOG%"
echo Запуск сайта «Театр». Первый запуск может занять до 10 минут. Не закрывайте это окно.

rem ---------- 1. Python ----------
set PY=
py -3 --version >nul 2>&1
if not errorlevel 1 set PY=py -3
if defined PY goto have_py
python --version >nul 2>&1
if not errorlevel 1 set PY=python
if defined PY goto have_py
echo Python не найден. Установите Python с сайта python.org, поставьте галочку Add Python to PATH, затем запустите этот файл снова.
pause
exit /b 1
:have_py

rem ---------- 2. Окружение и библиотеки ----------
if exist .venv\Scripts\python.exe goto have_venv
echo Создаю окружение...
%PY% -m venv .venv >> "%SITELOG%" 2>&1
if errorlevel 1 goto fail
:have_venv
set VPY=.venv\Scripts\python.exe
if exist .venv\.installed goto have_libs
echo Устанавливаю библиотеки. Нужен интернет...
%VPY% -m pip install -r requirements.txt >> "%SITELOG%" 2>&1
if errorlevel 1 goto fail
echo ok> .venv\.installed
:have_libs

rem ---------- 3. База данных MariaDB (MySQL), порт 3307 ----------
set LOG=%~dp0start_log.txt
echo.>> "%LOG%"
echo ===== %date% %time% Запуск базы данных>> "%LOG%"
set MDB=%~dp0mariadb
set MDBVER=10.11.10
if exist "%MDB%\bin\mysqld.exe" goto mdb_ready
if exist "%MDB%" rmdir /s /q "%MDB%" >> "%LOG%" 2>&1
if exist mariadb_tmp rmdir /s /q mariadb_tmp >> "%LOG%" 2>&1
set RETRY=0
if exist mariadb.zip goto mdb_unpack
:mdb_download
echo Скачиваю MariaDB, около 100 мегабайт...
echo Шаг: скачивание через curl>> "%LOG%"
curl.exe -sS -L -f -o mariadb.zip "https://archive.mariadb.org/mariadb-%MDBVER%/winx64-packages/mariadb-%MDBVER%-winx64.zip" >> "%LOG%" 2>&1
if not errorlevel 1 goto mdb_unpack
del mariadb.zip >nul 2>&1
echo Шаг: скачивание через PowerShell>> "%LOG%"
powershell -NoProfile -Command "$ProgressPreference='SilentlyContinue'; [Net.ServicePointManager]::SecurityProtocol=[Net.SecurityProtocolType]::Tls12; try { Invoke-WebRequest -UseBasicParsing -Uri 'https://archive.mariadb.org/mariadb-%MDBVER%/winx64-packages/mariadb-%MDBVER%-winx64.zip' -OutFile 'mariadb.zip' } catch { Write-Output $_.Exception.Message; exit 1 }" >> "%LOG%" 2>&1
if errorlevel 1 goto mdb_failed
:mdb_unpack
echo Распаковываю...
echo Шаг: распаковка>> "%LOG%"
%VPY% -c "import zipfile; zipfile.ZipFile('mariadb.zip').extractall('mariadb_tmp')" >> "%LOG%" 2>&1
if not errorlevel 1 goto mdb_copy
echo Файл mariadb.zip не является архивом. Его размер и начало:>> "%LOG%"
for %%F in (mariadb.zip) do echo %%~zF байт>> "%LOG%"
%VPY% -c "print(open('mariadb.zip','rb').read(200))" >> "%LOG%" 2>&1
del mariadb.zip >> "%LOG%" 2>&1
if exist mariadb_tmp rmdir /s /q mariadb_tmp >> "%LOG%" 2>&1
if "%RETRY%"=="1" goto mdb_failed
set RETRY=1
echo Скачиваю файл заново>> "%LOG%"
goto mdb_download
:mdb_copy
echo Шаг: копирование папки>> "%LOG%"
robocopy "mariadb_tmp\mariadb-%MDBVER%-winx64" "%MDB%" /E /R:5 /W:3 /NFL /NDL /NJH /NJS >> "%LOG%" 2>&1
if errorlevel 8 goto mdb_failed
rmdir /s /q mariadb_tmp >> "%LOG%" 2>&1
del mariadb.zip >> "%LOG%" 2>&1
if not exist "%MDB%\bin\mysqld.exe" goto mdb_failed
:mdb_ready
if exist "%MDB%\data\mysql" goto mdb_start
echo Готовлю базу данных...
echo Шаг: подготовка базы>> "%LOG%"
"%MDB%\bin\mysql_install_db.exe" --datadir="%MDB%\data" >> "%LOG%" 2>&1
if errorlevel 1 goto mdb_failed
:mdb_start
"%MDB%\bin\mysqladmin.exe" -h 127.0.0.1 -P 3307 -u root ping >nul 2>&1
if not errorlevel 1 goto mdb_up
echo Запускаю MariaDB...
echo Шаг: запуск сервера>> "%LOG%"
start "" /B "%MDB%\bin\mysqld.exe" --datadir="%MDB%\data" --port=3307 --bind-address=127.0.0.1 --console >> "%LOG%" 2>&1
set /a TRIES=0
:wait_loop
"%MDB%\bin\mysqladmin.exe" -h 127.0.0.1 -P 3307 -u root ping >nul 2>&1
if not errorlevel 1 goto mdb_up
set /a TRIES+=1
if %TRIES% GEQ 40 goto mdb_failed
ping -n 2 127.0.0.1 >nul
goto wait_loop
:mdb_up
echo Шаг: создание базы>> "%LOG%"
"%MDB%\bin\mysql.exe" -h 127.0.0.1 -P 3307 -u root -e "CREATE DATABASE IF NOT EXISTS theatre DEFAULT CHARACTER SET utf8mb4;" >> "%LOG%" 2>&1
if errorlevel 1 goto mdb_failed
(
echo SECRET_KEY=change_me_please
echo DATABASE_URL=mysql+pymysql://root:@127.0.0.1:3307/theatre?charset=utf8mb4
) > .env
echo База данных: MySQL, то есть MariaDB.
echo MariaDB запущена успешно>> "%LOG%"
goto run_app

:mdb_failed
echo Не удалось запустить MariaDB. Открываю журнал start_log.txt.
start "" notepad "%LOG%"
:use_sqlite
echo Использую SQLite: сайт всё равно будет работать.
(
echo SECRET_KEY=change_me_please
echo DATABASE_URL=sqlite:///theatre.db
) > .env

rem ---------- 4. Заполнение базы и запуск сайта ----------
:run_app
%VPY% backend\seed.py >> "%SITELOG%" 2>&1
if errorlevel 1 goto fail
echo.
echo Сайт запущен: http://127.0.0.1:5000/
echo Логин admin123, пароль Admin123!
echo Чтобы остановить сайт, закройте это окно.
set HOST=0.0.0.0
del ADDRESS.txt >nul 2>&1
echo Адреса для телефона. Телефон и компьютер должны быть в одной сети. Пробуйте по очереди:> ADDRESS.txt
for /f "tokens=2 delims=:" %%a in ('ipconfig ^| findstr /c:"IPv4"') do call :addip %%a
echo Логин: admin123>> ADDRESS.txt
echo Пароль: Admin123!>> ADDRESS.txt
start "" notepad ADDRESS.txt
goto after_ip
:addip
set IPX=%1
if "%IPX:~0,8%"=="169.254." goto :eof
echo http://%IPX%:5000/>> ADDRESS.txt
goto :eof
:after_ip
start "" /B powershell -NoProfile -Command "Start-Sleep 4; Start-Process 'http://127.0.0.1:5000/'"
%VPY% backend\app.py >> "%SITELOG%" 2>&1
start "" notepad "%SITELOG%"
pause
exit /b 0

:fail
echo.
echo Произошла ошибка. Открываю журнал site_log.txt.
start "" notepad "%SITELOG%"
pause
exit /b 1
