@echo off
REM Double-click to set up and train (Windows + NVIDIA GPU). See training\README.md.
REM Extra arguments go to train.py, e.g.  TRAIN.bat --epochs 150 --model yolov8m.pt
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0setup_and_train.ps1" %*
echo.
pause
