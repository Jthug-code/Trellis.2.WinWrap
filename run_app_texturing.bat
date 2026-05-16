@echo off
setlocal enabledelayedexpansion

:: TRELLIS.2 PBR Texturing Web Demo Launcher

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

echo ========================================
echo   TRELLIS.2 Web Demo (PBR Texturing)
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

:: Run the texturing web demo
echo [INFO] Starting texturing web demo...
echo [INFO] Open your browser to the URL shown below.
echo.
python app_texturing.py

endlocal
