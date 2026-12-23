@echo off
cd /d "%~dp0"
title Hyundai Gen5 Easy KOR to MES Converter
python hyundai_gui.py
if errorlevel 1 (
    echo.
    echo [!] Make sure Python 3.8+ is installed and added to PATH.
    pause
)
