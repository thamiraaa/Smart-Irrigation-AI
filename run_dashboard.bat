@echo off
title Smart Irrigation Launcher
echo Starting AI Smart Irrigation System...
cd /d %~dp0
python setup_db.py
python app.py
pause