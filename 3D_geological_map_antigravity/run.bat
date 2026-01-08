@echo off
REM Run 3D Geological Visualization
echo ========================================
echo 3D Geological Map Visualization
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8 or higher
    pause
    exit /b 1
)

REM Check if required packages are installed
python -c "import numpy, matplotlib, scipy, pandas, ezdxf" >nul 2>&1
if errorlevel 1 (
    echo ERROR: Required packages are not installed
    echo Please run install.bat first
    pause
    exit /b 1
)

echo Running visualization...
echo.
py -3.12 run.py

if errorlevel 1 (
    echo.
    echo ERROR: Visualization failed
    pause
    exit /b 1
)

echo.
echo Visualization completed successfully!
pause
