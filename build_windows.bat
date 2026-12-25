@echo off
REM Build AK820 Studio into one Windows exe: dist\AK820Studio.exe
setlocal
where python >nul 2>nul || (echo Python 3.10+ is required & exit /b 1)
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
python -m PyInstaller --noconfirm --clean ak820_studio.spec
if errorlevel 1 (echo Build failed & exit /b 1)
echo.
echo Built: dist\AK820Studio.exe
echo The exe is unsigned, so SmartScreen shows "More info" -^> "Run anyway".
endlocal
