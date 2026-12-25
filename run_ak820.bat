@echo off
REM Run AK820 Studio from source.
setlocal
python -m pip install -r requirements.txt
python ak820_studio.py
endlocal
