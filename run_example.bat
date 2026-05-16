@echo off
setlocal enabledelayedexpansion

:: TRELLIS.2 Example Runner
:: This script runs the TRELLIS.2 example with proper Windows configuration

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

echo ========================================
echo   TRELLIS.2 Example Runner
echo ========================================
echo.

:: Check if virtual environment exists
if not exist "trellis2_env\Scripts\activate.bat" (
    echo [ERROR] Virtual environment not found.
    echo Please run setup.bat first.
    exit /b 1
)

:: Activate environment
call trellis2_env\Scripts\activate.bat

:: Set Windows-specific environment variables
set OPENCV_IO_ENABLE_OPENEXR=1
set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True

:: Check if model weights exist
if not exist "checkpoints" (
    echo [INFO] Model weights not found. They will be downloaded automatically on first run.
    echo This may take a while depending on your internet connection.
    echo.
)

:: Run the example
echo [INFO] Running example.py ...
echo.
python example.py

endlocal
