@echo off
title EduMetrics - Student Performance Analyzer
echo ========================================================
echo   Starting EduMetrics - Student Performance Analyzer...
echo ========================================================
echo.
cd /d "%~dp0"
python -m streamlit run app.py
pause
