@echo off
setlocal enabledelayedexpansion

:: TRELLIS.2 Windows Setup Script
:: This script sets up TRELLIS.2 on Windows with all dependencies

set "SCRIPT_DIR=%~dp0"
cd /d "%SCRIPT_DIR%"

echo ========================================
echo   TRELLIS.2 Windows Setup
echo ========================================
echo.

:: Check Python version - MUST be 3.10-3.12
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python 3.10-3.12 is required but not found.
    echo Please install Python 3.12 from https://www.python.org/downloads/
    echo Make sure to check "Add Python to PATH" during installation.
    exit /b 1
)

for /f "tokens=*" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo [INFO] Python version: !PYTHON_VERSION!

:: Check if Python version is compatible (3.10-3.12)
for /f "tokens=1-3 delims=." %%a in ("!PYTHON_VERSION!") do set PY_MAJOR=%%a & set PY_MINOR=%%b
if !PY_MAJOR!==3 (
    if !PY_MINOR! GEQ 10 if !PY_MINOR! LEQ 12 (
        echo [OK] Python version is compatible
    ) else (
        echo [ERROR] Python !PY_MAJOR!.!PY_MINOR! is not supported!
        echo TRELLIS.2 requires Python 3.10, 3.11, or 3.12.
        echo Please install Python 3.12 and add it to PATH.
        exit /b 1
    )
) else (
    echo [ERROR] Python !PY_MAJOR!.!PY_MINOR! is not supported!
    echo TRELLIS.2 requires Python 3.10, 3.11, or 3.12.
    echo Please install Python 3.12 and add it to PATH.
    exit /b 1
)

:: Check CUDA
set CUDA_AVAILABLE=0
if defined CUDA_PATH (
    if exist "%CUDA_PATH%\bin\nvcc.exe" (
        set CUDA_AVAILABLE=1
        echo [INFO] CUDA Toolkit found at: !CUDA_PATH!
    )
)

:: Check GPU
echo [INFO] Checking GPU...
for /f "tokens=*" %%i in ('nvidia-smi --query-gpu=name,memory.total --format=csv,noheader 2^>nul') do set GPU_INFO=%%i
if defined GPU_INFO (
    echo [INFO] GPU: !GPU_INFO!
) else (
    echo [WARNING] No NVIDIA GPU detected. Some features will not work.
)

echo.
echo Select setup mode:
echo   1 - Full setup (recommended, installs everything)
echo   2 - Basic setup (core dependencies only)
echo   3 - Skip to manual install
echo.
set /p SETUP_MODE="Enter choice (1/2/3): "

if "!SETUP_MODE!"=="1" (
    echo.
    echo [STEP 1/6] Creating virtual environment...
    python -m venv trellis2_env
    if %errorlevel% neq 0 (
        echo [ERROR] Failed to create virtual environment.
        exit /b 1
    )
    echo [STEP 2/6] Activating environment...
    call trellis2_env\Scripts\activate.bat
    
    echo [STEP 3/6] Installing PyTorch with CUDA support...
    pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
    if %errorlevel% neq 0 (
        echo [WARNING] PyTorch install failed. Trying CPU-only version...
        pip install torch==2.6.0 torchvision==0.21.0
    )
    
    echo [STEP 4/6] Installing core dependencies...
    pip install imageio imageio-ffmpeg tqdm easydict opencv-python-headless ninja trimesh transformers gradio==6.0.1 tensorboard pandas lpips zstandard kornia timm pillow-simd
    
    echo [STEP 5/6] Installing utils3d...
    pip install git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8
    
    if !CUDA_AVAILABLE! equ 1 (
        echo [STEP 6/6] Installing CUDA-accelerated packages...
        
        echo   - Installing flash-attn...
        pip install flash-attn==2.7.3
        
        echo   - Installing CuMesh...
        mkdir -p tmp_extensions
        if not exist "tmp_extensions\CuMesh" (
            git clone --recursive https://github.com/JeffreyXiang/CuMesh.git tmp_extensions\CuMesh
        )
        pip install tmp_extensions\CuMesh --no-build-isolation
        
        echo   - Installing FlexGEMM...
        if not exist "tmp_extensions\FlexGEMM" (
            git clone --recursive https://github.com/JeffreyXiang/FlexGEMM.git tmp_extensions\FlexGEMM
        )
        pip install tmp_extensions\FlexGEMM --no-build-isolation
        
        echo   - Installing nvdiffrast...
        if not exist "tmp_extensions\nvdiffrast" (
            git clone -b v0.4.0 https://github.com/NVlabs/nvdiffrast.git tmp_extensions\nvdiffrast
        )
        pip install tmp_extensions\nvdiffrast --no-build-isolation
        
        echo   - Installing nvdiffrec...
        if not exist "tmp_extensions\nvdiffrec" (
            git clone -b renderutils https://github.com/JeffreyXiang/nvdiffrec.git tmp_extensions\nvdiffrec
        )
        pip install tmp_extensions\nvdiffrec --no-build-isolation
        
        echo   - Installing o-voxel...
        pip install o-voxel --no-build-isolation
        
        echo.
        echo [SUCCESS] All CUDA-accelerated packages installed!
    ) else (
        echo [WARNING] CUDA Toolkit not found. Skipping CUDA-accelerated packages.
        echo Install CUDA Toolkit 12.4+ from https://developer.nvidia.com/cuda-toolkit-archive
        echo Then re-run this script to install accelerated packages.
        
        echo [STEP 6/6] Installing o-voxel (CPU fallback)...
        pip install o-voxel
    )
    
    echo.
    echo ========================================
    echo   Setup Complete!
    echo ========================================
    echo.
    echo To activate the environment, run:
    echo   trellis2_env\Scripts\activate.bat
    echo.
    echo To run an example:
    echo   run_example.bat
    echo.
    echo To run the web demo:
    echo   python app.py
    echo.
) else if "!SETUP_MODE!"=="2" (
    echo.
    echo [STEP 1/3] Creating virtual environment...
    python -m venv trellis2_env
    call trellis2_env\Scripts\activate.bat
    
    echo [STEP 2/3] Installing PyTorch...
    pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124
    
    echo [STEP 3/3] Installing core dependencies...
    pip install imageio imageio-ffmpeg tqdm easydict opencv-python-headless ninja trimesh transformers gradio==6.0.1 tensorboard pandas lpips zstandard kornia timm pillow-simd
    pip install git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8
    
    echo.
    echo ========================================
    echo   Basic Setup Complete!
    echo ========================================
    echo.
    echo To activate: trellis2_env\Scripts\activate.bat
    echo To install CUDA packages: Re-run and choose option 1
) else (
    echo.
    echo Manual installation mode. See WINDOWS_SETUP.md for detailed instructions.
)

endlocal
