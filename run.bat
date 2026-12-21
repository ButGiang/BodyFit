@echo off
cd /d %~dp0
if not exist .venv (
  echo [1/2] Tao moi truong ao...
  python -m venv .venv || goto :err
  call .venv\Scripts\activate
  python -m pip install --upgrade pip
) else (
  call .venv\Scripts\activate
)
echo [1/2] Kiem tra thu vien...
pip install -q -r requirements.txt || goto :err
echo [2/2] Dang chay app. Mo http://localhost:8501
echo Dien thoai cung Wi-Fi: dung dia chi "Network URL" ben duoi.
streamlit run app.py --server.address 0.0.0.0 --server.headless true --browser.gatherUsageStats false
pause
exit /b

:err
echo Loi! Kiem tra da cai Python 3.10+ va tick "Add Python to PATH" chua.
pause
