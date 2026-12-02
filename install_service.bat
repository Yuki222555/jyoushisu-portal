@echo off
:: NSMMを使ってIT PortalをWindowsサービスとして登録する
:: 事前にNSSM(https://nssm.cc)をダウンロードして同フォルダに置くこと
:: 管理者権限で実行すること

set SERVICE_NAME=ITPortal
set APP_DIR=%~dp0
set PYTHON_PATH=python

echo [1/3] サービスを登録します...
nssm install %SERVICE_NAME% "%PYTHON_PATH%" "%APP_DIR%wsgi.py"
nssm set %SERVICE_NAME% AppDirectory "%APP_DIR%"
nssm set %SERVICE_NAME% DisplayName "IT Portal Server"
nssm set %SERVICE_NAME% Description "情シス ITポータル（Flask+SQLite）"
nssm set %SERVICE_NAME% Start SERVICE_AUTO_START

echo [2/3] 再起動時の自動リカバリを設定します...
nssm set %SERVICE_NAME% AppRestartDelay 5000

echo [3/3] サービスを開始します...
nssm start %SERVICE_NAME%

echo.
echo 完了しました。サービス名: %SERVICE_NAME%
echo 管理: sc stop %SERVICE_NAME% / sc start %SERVICE_NAME%
pause
