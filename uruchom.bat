@echo off
REM Uruchomienie bez budowania (wymaga Pythona)
cd /d "%~dp0"
python -m pip install -r requirements.txt
start "" pythonw prolab_pdf.py %*
