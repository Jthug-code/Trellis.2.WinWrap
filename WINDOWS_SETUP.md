# TRELLIS.2 Windows Setup Guide

TRELLIS.2 is officially designed for Linux, but this guide provides a complete Windows setup with wrapper scripts.

## Prerequisites

### 1. Install CUDA Toolkit 12.4+
TRELLIS.2 requires CUDA for GPU acceleration.

✅ **CUDA 13.2 detected** - You already have this installed!

If you need to install or verify:
```powershell
# Verify CUDA installation
"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.2\bin\nvcc.exe" --version
```

### 2. Install Python 3.10-3.12 (REQUIRED)
**⚠️ IMPORTANT: Python 3.14 is NOT supported!**

TRELLIS.2 and its CUDA dependencies (flash-attn, nvdiffrast, CuMesh, etc.) require Python 3.10, 3.11, or 3.12.

1. Download Python 3.12 from [python.org](https://www.python.org/downloads/)
2. **Check "Add Python to PATH"** during installation
3. Verify:
   ```powershell
   python3.12 --version
   ```

### 3. Install Git
If not already installed:
```powershell
winget install Git.Git
```

### 4. Install Visual Studio Build Tools
Required for compiling CUDA/C++ packages:

1. Download [Visual Studio Build Tools](https://visualstudio.microsoft.com/visual-cpp-build-tools/)
2. Select **"Desktop development with C++"** workload
3. Ensure these components are checked:
   - MSVC v143 - VS 2022 C++ x64/x86 build tools
   - Windows 11 SDK
   - C++ CMake tools for Windows

## Quick Start

### Option A: Automated Setup (Recommended)
```powershell
cd TRELLIS.2
.\setup.bat
```

### Option B: Manual Setup

```powershell
# 1. Create virtual environment
cd TRELLIS.2
python -m venv trellis2_env
.\trellis2_env\Scripts\activate.bat

# 2. Install PyTorch with CUDA 12.4
pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cu124

# 3. Install core dependencies
pip install imageio imageio-ffmpeg tqdm easydict opencv-python-headless ninja trimesh transformers gradio==6.0.1 tensorboard pandas lpips zstandard kornia timm pillow-simd

# 4. Install utils3d
pip install git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8

# 5. Install CUDA-accelerated packages (requires CUDA Toolkit + Build Tools)
# flash-attn
pip install flash-attn==2.7.3

# CuMesh
git clone --recursive https://github.com/JeffreyXiang/CuMesh.git tmp\CuMesh
pip install tmp\CuMesh --no-build-isolation

# FlexGEMM
git clone --recursive https://github.com/JeffreyXiang/FlexGEMM.git tmp\FlexGEMM
pip install tmp\FlexGEMM --no-build-isolation

# nvdiffrast
git clone -b v0.4.0 https://github.com/NVlabs/nvdiffrast.git tmp\nvdiffrast
pip install tmp\nvdiffrast --no-build-isolation

# nvdiffrec
git clone -b renderutils https://github.com/JeffreyXiang/nvdiffrec.git tmp\nvdiffrec
pip install tmp\nvdiffrec --no-build-isolation

# o-voxel
pip install o-voxel --no-build-isolation
```

## Running TRELLIS.2

### Run Example (Image to 3D)
```powershell
.\run_example.bat
```

### Run Web Demo
```powershell
.\run_app.bat
```

### Run Texturing Web Demo
```powershell
.\run_app_texturing.bat
```

### Manual Run
```powershell
.\trellis2_env\Scripts\activate.bat
set OPENCV_IO_ENABLE_OPENEXR=1
set PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True
python example.py
```

## Troubleshooting

### CUDA Compilation Errors
- Ensure Visual Studio Build Tools with C++ workload is installed
- Set `CUDA_HOME` environment variable to your CUDA installation path
- Try compiling packages one at a time to identify the failing package

### "Module not found" Errors
- Ensure you've activated the virtual environment: `.\trellis2_env\Scripts\activate.bat`
- Re-run: `pip install -r requirements.txt`

### GPU Memory Errors
- TRELLIS.2 requires **at least 24GB VRAM** (RTX 3090/4090, A100, H100)
- Reduce resolution in the example script if you have less VRAM
- Use `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True` to reduce fragmentation

### Flash Attention Not Working
```powershell
# Check if flash-attn is available
python -c "import flash_attn; print('Flash attention available!')"

# If not, try installing xformers as fallback
pip install xformers
# Then set: set ATTN_BACKEND=xformers
```

### o-voxel Compilation Fails
- Ensure Eigen is present: `o-voxel\third_party\eigen` should exist
- Try installing Eigen separately if missing:
  ```powershell
  cd o-voxel\third_party
  git submodule update --init eigen
  ```

### Python Version Compatibility
- **Do not use Python 3.13+** - CUDA packages don't support it yet
- If you have multiple Python versions, specify the exact one:
  ```powershell
  python3.12 -m venv trellis2_env
  ```

### Path Issues with Long Paths
Windows has a 260-character path limit. If you encounter path errors:
```powershell
# Enable long paths
reg add "HKLM\SYSTEM\CurrentControlSet\Control\FileSystem" /v LongPathsEnabled /t REG_DWORD /d 1 /f
```

## Performance Notes

| Resolution | Approx. Time (RTX 3090) | VRAM Required |
|------------|------------------------|---------------|
| 512³       | ~10s                   | ~18GB         |
| 1024³      | ~30s                   | ~22GB         |
| 1536³      | ~90s                   | ~24GB+        |

*Times are approximate and vary by GPU model.*

## Related Links

- [Original Repository](https://github.com/microsoft/TRELLIS.2)
- [Hugging Face Model](https://huggingface.co/microsoft/TRELLIS.2-4B)
- [Project Page](https://microsoft.github.io/TRELLIS.2)
- [CUDA Toolkit Archive](https://developer.nvidia.com/cuda-toolkit-archive)
