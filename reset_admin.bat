@echo off
title EduMetrics - Reset Admin Password
echo ========================================================
echo   Resetting Teacher & Admin Password to 'admin123'...
echo ========================================================
echo.
cd /d "%~dp0"
python reset_password.py teacher admin123
python reset_password.py admin admin123
echo.
echo Done! Teacher password is now 'admin123'.
pause
