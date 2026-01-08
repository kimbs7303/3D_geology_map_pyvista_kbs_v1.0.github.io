@echo off
REM Install packages for 3D Geological Visualization
echo ========================================
echo Installing Required Packages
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

echo Python found:
python --version
echo.

REM Upgrade pip
echo Upgrading pip...
python -m pip install --upgrade pip
echo.

REM Install required packages
echo Installing required packages...
python -m pip install numpy>=1.24.0
python -m pip install matplotlib>=3.7.0
python -m pip install scipy>=1.10.0
python -m pip install pandas>=2.0.0
python -m pip install ezdxf>=1.0.0
python -m pip install scikit-gstat>=0.7.0
python -m pip install pykrige>=1.7.0

echo.
echo ========================================
echo Installation completed!
echo ========================================
pause
