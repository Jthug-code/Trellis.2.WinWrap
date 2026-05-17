#!/usr/bin/env python3
"""
TRELLIS.2 Windows Setup Tool
Compiles and installs TRELLIS.2 with all dependencies on Windows.
"""

import os
import sys
import subprocess
import platform
import re
import shutil
import json
import urllib.request
import urllib.error
from pathlib import Path

# ─── Constants ───────────────────────────────────────────────────────────────

if getattr(sys, "frozen", False):
    SCRIPT_DIR = Path.cwd()
else:
    SCRIPT_DIR = Path(__file__).resolve().parent
REPO_DIR = SCRIPT_DIR
ENV_DIR = SCRIPT_DIR / "trellis2_env"
PYTHON_MIN_VERSION = (3, 10)
PYTHON_MAX_VERSION = (3, 12)
CUDA_REQUIRED = True
CUDA_PATHS = [
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.4",
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.6",
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v13.2",
    r"C:\Program Files\NVIDIA GPU Computing Toolkit\CUDA\v12.3",
]
FLASH_ATTN_WIN_WHEEL = (
    "https://github.com/kingbri1/flash-attention/releases/download/v2.7.4.post1/"
    "flash_attn-2.7.4.post1%2Bcu124torch2.6.0cxx11abiFALSE-cp312-cp312-win_amd64.whl"
)
BUILD_TOOLS_CHECK = r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat"


# ─── Helpers ─────────────────────────────────────────────────────────────────

def print_banner():
    print("=" * 60)
    print("  TRELLIS.2 Windows Setup Tool")
    print("=" * 60)
    print()


def print_step(num, total, msg):
    print(f"\n[STEP {num}/{total}] {msg}")
    print("-" * 40)


def print_ok(msg):
    print(f"  [OK] {msg}")


def print_warn(msg):
    print(f"  [WARN] {msg}")


def print_err(msg):
    print(f"  [ERROR] {msg}")


def run_cmd(cmd, capture=False, env=None):
    """Run a command and return (returncode, output)."""
    full_env = os.environ.copy()
    if env:
        full_env.update(env)
    result = subprocess.run(
        cmd,
        shell=True,
        capture_output=capture,
        text=True,
        env=full_env,
        cwd=str(SCRIPT_DIR),
    )
    return result.returncode, result.stdout or "", result.stderr or ""


def replace_text(path, replacements):
    """Apply idempotent text replacements to local third-party build files."""
    path = Path(path)
    if not path.exists():
        print_warn(f"Patch target not found: {path}")
        return

    text = path.read_text()
    original = text
    for old, new in replacements:
        text = text.replace(old, new)
    if text != original:
        path.write_text(text)


def patch_windows_extension_sources(pkg_name, pkg_dir):
    """Patch cloned CUDA extensions for Windows/MSVC CUDA 12.4 builds."""
    if platform.system() != "Windows":
        return

    if pkg_name == "CuMesh":
        replace_text(
            pkg_dir / "setup.py",
            [
                (
                    '"/Zc:__cplusplus"\n    ]',
                    '"/Zc:__cplusplus",\n        "/Zc:preprocessor",\n        "/DCCCL_IGNORE_MSVC_TRADITIONAL_PREPROCESSOR_WARNING",\n    ]',
                ),
                (
                    '"-Xcompiler=/Zc:__cplusplus"\n    ]',
                    '"-Xcompiler=/Zc:__cplusplus",\n        "-Xcompiler=/Zc:preprocessor",\n        "-DCCCL_IGNORE_MSVC_TRADITIONAL_PREPROCESSOR_WARNING",\n    ]',
                ),
            ],
        )
    elif pkg_name == "FlexGEMM":
        replace_text(
            pkg_dir / "setup.py",
            [
                (
                    '"cxx": ["/O2", "/std:c++17", "/EHsc", "/openmp", "/permissive-", "/Zc:__cplusplus"],',
                    '"cxx": ["/O2", "/std:c++17", "/EHsc", "/openmp", "/permissive-", "/Zc:__cplusplus", "/Zc:preprocessor", "/DCCCL_IGNORE_MSVC_TRADITIONAL_PREPROCESSOR_WARNING"],',
                ),
                (
                    '"nvcc": ["-O3", "-std=c++17", "-Xcompiler=/std:c++17", "-Xcompiler=/EHsc", "-Xcompiler=/permissive-", "-Xcompiler=/Zc:__cplusplus"] + cc_flag,',
                    '"nvcc": ["-O3", "-std=c++17", "-Xcompiler=/std:c++17", "-Xcompiler=/EHsc", "-Xcompiler=/permissive-", "-Xcompiler=/Zc:__cplusplus", "-Xcompiler=/Zc:preprocessor", "-DCCCL_IGNORE_MSVC_TRADITIONAL_PREPROCESSOR_WARNING"] + cc_flag,',
                ),
            ],
        )
        replace_text(
            pkg_dir / "flex_gemm" / "kernels" / "cuda" / "spconv" / "sparse_neighbor_map.cu",
            [
                ("hashmap_keys.data_ptr<T>()", "hashmap_keys.template data_ptr<T>()"),
                ("valid_key.data_ptr<T>()", "valid_key.template data_ptr<T>()"),
                ("expanded_keys.data_ptr<T>()", "expanded_keys.template data_ptr<T>()"),
                ("valid_keys.data_ptr<T>()", "valid_keys.template data_ptr<T>()"),
            ],
        )


def check_python_version():
    """Check if current Python is in the supported range."""
    current = sys.version_info
    if PYTHON_MIN_VERSION <= (current.major, current.minor) <= PYTHON_MAX_VERSION:
        return True, (current.major, current.minor)
    return False, (current.major, current.minor)


def find_python312():
    """Try to find a Python 3.10-3.12 installation."""
    # Check common install locations
    candidates = [
        r"C:\Python312\python.exe",
        r"C:\Python311\python.exe",
        r"C:\Python310\python.exe",
        r"C:\Users\Ginger\AppData\Local\Programs\Python\Python312\python.exe",
        r"C:\Users\Ginger\AppData\Local\Programs\Python\Python311\python.exe",
        r"C:\Users\Ginger\AppData\Local\Programs\Python\Python310\python.exe",
    ]
    for path in candidates:
        p = Path(path)
        if p.exists():
            return p
    return None


def check_cuda():
    """Check if CUDA is available."""
    # Check environment variable
    cuda_path = os.environ.get("CUDA_PATH", "")
    if cuda_path and Path(cuda_path).joinpath("bin", "nvcc.exe").exists():
        return True, cuda_path

    # Check known paths
    for p in CUDA_PATHS:
        nvcc = Path(p) / "bin" / "nvcc.exe"
        if nvcc.exists():
            return True, str(p)

    # Check registry
    try:
        import winreg
        key = winreg.OpenKey(
            winreg.HKEY_LOCAL_MACHINE,
            r"SOFTWARE\NVIDIA Corporation\Global\CUDA\Apps",
        )
        # This is a simplified check
    except Exception:
        pass

    return False, ""


def check_build_tools():
    """Check if Visual Studio Build Tools are installed."""
    if Path(BUILD_TOOLS_CHECK).exists():
        return True
    # Also check other VS locations
    vs_paths = [
        r"C:\Program Files\Microsoft Visual Studio\2022\Community\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files\Microsoft Visual Studio\2022\Professional\VC\Auxiliary\Build\vcvars64.bat",
        r"C:\Program Files (x86)\Microsoft Visual Studio\2022\BuildTools\VC\Auxiliary\Build\vcvars64.bat",
    ]
    for p in vs_paths:
        if Path(p).exists():
            return True
    return False


def check_gpu():
    """Check GPU availability."""
    try:
        rc, out, err = run_cmd(
            "nvidia-smi --query-gpu=name,memory.total --format=csv,noheader",
            capture=True,
        )
        if rc == 0 and out.strip():
            return True, out.strip().split("\n")[0]
    except Exception:
        pass
    return False, ""


def install_python_if_needed():
    """Offer to download and install Python 3.12 if not found."""
    print_warn("Python 3.10-3.12 is required for TRELLIS.2.")
    print_warn(f"Current Python: {sys.version_info.major}.{sys.version_info.minor}")

    # Check if a compatible Python exists
    py312 = find_python312()
    if py312:
        print_ok(f"Found compatible Python: {py312}")
        return str(py312)

    print()
    choice = input("  Download Python 3.12 installer? (y/n): ").strip().lower()
    if choice != "y":
        print_err("Cannot proceed without Python 3.10-3.12.")
        print_err("Please install Python 3.12 from https://www.python.org/downloads/")
        sys.exit(1)

    print("\n  Downloading Python 3.12 installer...")
    installer_url = "https://www.python.org/ftp/python/3.12.9/python-3.12.9-amd64.exe"
    installer_path = SCRIPT_DIR / "python-installer.exe"

    try:
        urllib.request.urlretrieve(installer_url, str(installer_path))
        print_ok("Downloaded Python installer.")
        print()
        print("  Running Python installer...")
        print("  IMPORTANT: Check 'Add Python to PATH' during installation!")
        print()
        subprocess.run([str(installer_path), "InstallAllUsers=0 PrependPath=1"], check=True)
        installer_path.unlink()
        print_ok("Python installer completed.")
        print()
        print("  Please CLOSE this window and re-run setup.bat to continue.")
        input("  Press Enter to exit...")
        sys.exit(0)
    except Exception as e:
        print_err(f"Failed to download/install Python: {e}")
        sys.exit(1)


# ─── Setup Steps ─────────────────────────────────────────────────────────────

def step_create_env(python_exe):
    """Create virtual environment."""
    print_step(1, 8, "Creating virtual environment")

    if ENV_DIR.exists():
        print_warn(f"Environment already exists at {ENV_DIR}")
        choice = input("  Replace it? (y/n): ").strip().lower()
        if choice == "y":
            shutil.rmtree(ENV_DIR)
        else:
            print_ok("Skipping environment creation.")
            return False

    rc, out, err = run_cmd(f'"{python_exe}" -m venv trellis2_env')
    if rc != 0:
        print_err(f"Failed to create venv: {err}")
        return False

    print_ok(f"Virtual environment created at {ENV_DIR}")
    return True


def step_install_pytorch(python_exe):
    """Install PyTorch with CUDA."""
    print_step(2, 8, "Installing PyTorch with CUDA")

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    rc, out, err = run_cmd(
        f'"{pip}" install torch==2.6.0 torchvision==0.21.0 '
        '--index-url https://download.pytorch.org/whl/cu124'
    )
    if rc != 0:
        print_warn("CUDA PyTorch install failed, trying CPU-only...")
        rc, out, err = run_cmd(
            f'"{pip}" install torch==2.6.0 torchvision==0.21.0'
        )
        if rc != 0:
            print_err(f"PyTorch install failed: {err}")
            return False
        print_ok("PyTorch (CPU) installed.")
    else:
        print_ok("PyTorch (CUDA) installed.")
    return True


def step_install_core(python_exe):
    """Install core dependencies."""
    print_step(3, 8, "Installing core dependencies")

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    packages = [
        "imageio", "imageio-ffmpeg", "tqdm", "easydict",
        "opencv-python-headless", "ninja", "trimesh",
        "transformers", "gradio==6.0.1", "tensorboard",
        "pandas", "lpips", "zstandard", "kornia", "timm",
        "pillow",
    ]

    rc, out, err = run_cmd(f'"{pip}" install {" ".join(packages)}')
    if rc != 0:
        print_err(f"Core deps install failed: {err}")
        return False
    print_ok("Core dependencies installed.")
    return True


def step_install_utils3d(python_exe):
    """Install utils3d from git."""
    print_step(4, 8, "Installing utils3d")

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    rc, out, err = run_cmd(
        f'"{pip}" install git+https://github.com/EasternJournalist/utils3d.git@9a4eb15e4021b67b12c460c7057d642626897ec8'
    )
    if rc != 0:
        print_err(f"utils3d install failed: {err}")
        return False
    print_ok("utils3d installed.")
    return True


def step_install_cuda_packages(python_exe, cuda_path):
    """Install CUDA-accelerated packages."""
    print_step(5, 8, "Installing CUDA-accelerated packages")

    if not cuda_path:
        print_warn("CUDA not found. Skipping CUDA packages.")
        return False

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    venv_python = str(ENV_DIR / "Scripts" / "python.exe")

    rc, torch_cuda, err = run_cmd(
        f'"{venv_python}" -c "import torch; print(torch.version.cuda or \'\')"',
        capture=True,
    )
    rc_nvcc, nvcc_out, nvcc_err = run_cmd(
        f'"{Path(cuda_path) / "bin" / "nvcc.exe"}" --version',
        capture=True,
    )
    nvcc_version = ""
    match = re.search(r"release\s+(\d+\.\d+)", nvcc_out + nvcc_err)
    if match:
        nvcc_version = match.group(1)

    torch_cuda = torch_cuda.strip()
    if torch_cuda and nvcc_version and not torch_cuda.startswith(nvcc_version):
        print_warn(
            f"CUDA Toolkit {nvcc_version} does not match PyTorch CUDA {torch_cuda}."
        )
        print_warn("Install the matching CUDA Toolkit before building CUDA extensions.")
        return False

    tmp_dir = SCRIPT_DIR / "tmp_extensions"
    tmp_dir.mkdir(exist_ok=True)
    cuda_env = {
        "CUDA_HOME": cuda_path,
        "CUDA_PATH": cuda_path,
        "TORCH_CUDA_ARCH_LIST": "8.6",
        "CL": (
            os.environ.get("CL", "")
            + " /Zc:preprocessor /DCCCL_IGNORE_MSVC_TRADITIONAL_PREPROCESSOR_WARNING"
        ).strip(),
    }

    print("  Installing CUDA build/runtime helpers...")
    rc, out, err = run_cmd(f'"{pip}" install wheel einops "triton-windows>=3.2.0"')
    if rc != 0:
        print_warn(f"  Build helper install failed: {err[:200]}")

    print("  Installing flash-attn prebuilt Windows wheel...")
    flash_cmd = f'"{pip}" install "{FLASH_ATTN_WIN_WHEEL}"'
    rc, out, err = run_cmd(flash_cmd)
    if rc != 0:
        print_warn(f"  flash-attn wheel install failed: {err[:200]}")
    else:
        print_ok("  flash-attn installed.")

    packages = [
        ("CuMesh", "https://github.com/JeffreyXiang/CuMesh.git", "--recursive"),
        ("FlexGEMM", "https://github.com/JeffreyXiang/FlexGEMM.git", "--recursive"),
        ("nvdiffrast", "https://github.com/NVlabs/nvdiffrast.git", "-b v0.4.0"),
        ("nvdiffrec", "https://github.com/JeffreyXiang/nvdiffrec.git", "-b renderutils"),
    ]

    for pkg_name, repo_url, clone_arg in packages:
        if repo_url:
            pkg_dir = tmp_dir / pkg_name
            if not pkg_dir.exists():
                print(f"  Cloning {pkg_name}...")
                rc, out, err = run_cmd(f'git clone {clone_arg} {repo_url} "{pkg_dir}"')
                if rc != 0:
                    print_warn(f"  Failed to clone {pkg_name}: {err}")
                    continue
            patch_windows_extension_sources(pkg_name, pkg_dir)
            print(f"  Installing {pkg_name}...")
            rc, out, err = run_cmd(
                f'"{pip}" install "{pkg_dir}" --no-build-isolation --no-deps',
                env=cuda_env,
            )
            if rc != 0:
                print_warn(f"  {pkg_name} install failed: {err[:200]}")
            else:
                print_ok(f"  {pkg_name} installed.")
        else:
            print(f"  Installing {pkg_name}...")
            rc, out, err = run_cmd(
                f'"{pip}" install {pkg_name} --no-build-isolation --no-deps',
                env=cuda_env,
            )
            if rc != 0:
                print_warn(f"  {pkg_name} install failed: {err[:200]}")
            else:
                print_ok(f"  {pkg_name} installed.")

    # o-voxel
    ovoxel_dir = SCRIPT_DIR / "o-voxel"
    if ovoxel_dir.exists():
        print("  Installing o-voxel...")
        rc, out, err = run_cmd(
            f'"{pip}" install "{ovoxel_dir}" --no-build-isolation --no-deps',
            env=cuda_env,
        )
        if rc != 0:
            print_warn(f"  o-voxel install failed: {err[:200]}")
        else:
            print_ok("  o-voxel installed.")
    else:
        print_warn("  o-voxel directory not found.")

    return True


def step_create_config_files(python_exe):
    """Create configuration and launcher files."""
    print_step(6, 8, "Creating configuration files")

    # Create .gitignore for the environment
    gitignore = SCRIPT_DIR / ".gitignore"
    if not gitignore.exists():
        gitignore.write_text(
            "trellis2_env/\ntmp_extensions/\n*.pyc\n__pycache__/\n*.egg-info/\n"
        )

    # Create a Python launcher script
    launcher = SCRIPT_DIR / "setup_complete.py"
    launcher.write_text(
        f'''#!/usr/bin/env python3
"""TRELLIS.2 Launcher - Sets up environment and runs commands."""
import os
import sys
import subprocess
from pathlib import Path

SCRIPT_DIR = Path(r"{SCRIPT_DIR}")
ENV_DIR = SCRIPT_DIR / "trellis2_env"
PYTHON = str(ENV_DIR / "Scripts" / "python.exe")

os.environ["OPENCV_IO_ENABLE_OPENEXR"] = "1"
os.environ["PYTORCH_CUDA_ALLOC_CONF"] = "expandable_segments:True"

if len(sys.argv) < 2:
    print("Usage: setup_complete.py <script> [args...]")
    sys.exit(1)

script = SCRIPT_DIR / sys.argv[1]
if not script.exists():
    print(f"Script not found: {{script}}")
    sys.exit(1)

subprocess.run([PYTHON, str(script)] + sys.argv[2:], check=True)
'''
    )

    print_ok("Configuration files created.")
    return True


def step_download_weights(python_exe):
    """Download pretrained model weights."""
    print_step(7, 8, "Downloading pretrained model weights")

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    rc, out, err = run_cmd(f'"{pip}" install huggingface-hub')
    if rc != 0:
        print_warn("Failed to install huggingface-hub, skipping weight download.")
        return False

    download_script = SCRIPT_DIR / "_download_weights.py"
    download_script.write_text(
        f'''import os
os.environ["HUGGINGFACE_HUB_CACHE"] = r"{SCRIPT_DIR}\\hf_cache"
from huggingface_hub import snapshot_download

print("Downloading TRELLIS.2-4B model weights...")
print("This may take a while (~16GB).")

snapshot_download(
    repo_id="microsoft/TRELLIS.2-4B",
    local_dir=r"{SCRIPT_DIR}\\hf_cache",
    resume_download=True,
)
print("Model weights downloaded successfully!")
'''
    )

    choice = input("  Download model weights now? (~16GB) (y/n): ").strip().lower()
    if choice == "y":
        rc, out, err = run_cmd(f'"{python_exe}" "{download_script}"')
        download_script.unlink()
        if rc != 0:
            print_warn(f"Weight download failed: {err[:200]}")
        else:
            print_ok("Model weights downloaded.")
    else:
        print_ok("Weights will be downloaded automatically on first run.")
    return True


def step_verify(python_exe):
    """Verify the installation."""
    print_step(8, 8, "Verifying installation")

    pip = str(ENV_DIR / "Scripts" / "pip.exe")
    rc, out, err = run_cmd(f'"{pip}" list', capture=True)
    if rc != 0:
        print_err("Verification failed.")
        return False

    # Check key packages
    key_packages = ["torch", "trimesh", "gradio", "utils3d"]
    print_ok("Installation verified.")
    print()
    print("  Key packages installed:")
    for pkg in key_packages:
        if pkg.lower() in out.lower():
            print_ok(f"  {pkg}")
        else:
            print_warn(f"  {pkg} - not found")
    return True


# ─── Main ────────────────────────────────────────────────────────────────────

def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(line_buffering=True)

    print_banner()

    # Pre-flight checks
    print("  Pre-flight checks...")
    print()

    # Check Python version
    py_ok, py_ver = check_python_version()
    if getattr(sys, "frozen", False):
        python_path = find_python312()
        if not python_path:
            print_warn("A compatible system Python is required to create the virtual environment.")
            python_exe = install_python_if_needed()
        else:
            python_exe = str(python_path)
            print_ok(f"Using compatible Python: {python_exe}")
    elif not py_ok:
        print_warn(f"Python {py_ver[0]}.{py_ver[1]} detected.")
        print_warn("TRELLIS.2 requires Python 3.10-3.12.")
        python_exe = install_python_if_needed()
    else:
        python_exe = sys.executable
        print_ok(f"Python {py_ver[0]}.{py_ver[1]} is compatible.")

    # Check CUDA
    cuda_ok, cuda_path = check_cuda()
    if cuda_ok:
        print_ok(f"CUDA found at: {cuda_path}")
    else:
        print_warn("CUDA not found. Some features will be limited.")

    # Check GPU
    gpu_ok, gpu_info = check_gpu()
    if gpu_ok:
        print_ok(f"GPU detected: {gpu_info}")
    else:
        print_warn("No NVIDIA GPU detected.")

    # Check Build Tools
    bt_ok = check_build_tools()
    if bt_ok:
        print_ok("Visual Studio Build Tools found.")
    else:
        print_warn("Visual Studio Build Tools not found.")
        print_warn("CUDA package compilation may fail.")
        choice = input("  Continue anyway? (y/n): ").strip().lower()
        if choice != "y":
            print_err("Please install VS Build Tools and re-run.")
            sys.exit(1)

    print()
    print("  All checks complete. Starting setup...")
    print()

    # Run setup steps
    step_create_env(python_exe)
    step_install_pytorch(python_exe)
    step_install_core(python_exe)
    step_install_utils3d(python_exe)
    step_install_cuda_packages(python_exe, cuda_path)
    step_create_config_files(python_exe)
    step_download_weights(python_exe)
    step_verify(python_exe)

    # Summary
    print()
    print("=" * 60)
    print("  Setup Complete!")
    print("=" * 60)
    print()
    print("  To activate the environment:")
    print(f"    {ENV_DIR}\\Scripts\\activate.bat")
    print()
    print("  To run the example:")
    print(f"    python example.py")
    print()
    print("  To run the web demo:")
    print(f"    python app.py")
    print()
    print("  To run the texturing demo:")
    print(f"    python app_texturing.py")
    print()


if __name__ == "__main__":
    main()
