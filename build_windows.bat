@echo off
REM Budowanie PROLAB PDF dla Windows (wymaga Python 3.10+ z python.org)
cd /d "%~dp0"
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm prolab_pdf.spec
if errorlevel 1 goto err
echo.
echo Program zbudowany: dist\ProlabPDF\ProlabPDF.exe
set ISCC="%ProgramFiles(x86)%\Inno Setup 6\ISCC.exe"
if exist %ISCC% (
  %ISCC% installer.iss
  echo Instalator: dist\PROLAB_PDF_Setup_1.0.0.exe
) else (
  echo Aby zbudowac instalator, zainstaluj Inno Setup 6: https://jrsoftware.org/isdl.php
)
pause
goto :eof
:err
echo BLAD budowania!
pause
