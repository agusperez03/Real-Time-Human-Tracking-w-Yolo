import os
import subprocess
import sys
import re
import platform

CUDA_URLS = {
    "12.1": "https://download.pytorch.org/whl/cu121",
    "12.0": "https://download.pytorch.org/whl/cu120",
    "11.8": "https://download.pytorch.org/whl/cu118",
    "11.7": "https://download.pytorch.org/whl/cu117",
}

def detect_cuda_version():
    # Try nvcc
    try:
        nvcc_out = subprocess.check_output(["nvcc", "--version"], stderr=subprocess.STDOUT, text=True)
        match = re.search(r"release ([0-9]+\.[0-9]+)", nvcc_out)
        if match:
            return match.group(1)
    except Exception:
        pass
    # Try nvidia-smi
    try:
        smi_out = subprocess.check_output(["nvidia-smi"], stderr=subprocess.STDOUT, text=True)
        match = re.search(r"CUDA Version: ([0-9]+\.[0-9]+)", smi_out)
        if match:
            return match.group(1)
    except Exception:
        pass
    return None

def install_torch(cuda_version):
    is_windows = platform.system() == "Windows"
    if cuda_version is None:
        print("No se detectó CUDA. Instalando torch CPU...")
        if is_windows:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "torch==2.2.2", "torchvision==0.17.2"])
        else:
            subprocess.check_call([sys.executable, "-m", "pip", "install", "torch==2.2.2", "torchvision==0.17.2", "torchaudio==2.2.2"])
        return
    # Elegir la versión más cercana soportada
    for ver in CUDA_URLS:
        if cuda_version.startswith(ver):
            url = CUDA_URLS[ver]
            print(f"Instalando torch para CUDA {ver}...")
            if is_windows:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install",
                    f"torch==2.2.2+cu{ver.replace('.', '')}",
                    f"torchvision==0.17.2+cu{ver.replace('.', '')}",
                    "--index-url", url
                ])
            else:
                subprocess.check_call([
                    sys.executable, "-m", "pip", "install",
                    f"torch==2.2.2+cu{ver.replace('.', '')}",
                    f"torchvision==0.17.2+cu{ver.replace('.', '')}",
                    f"torchaudio==2.2.2+cu{ver.replace('.', '')}",
                    "--index-url", url
                ])
            return
    print(f"CUDA {cuda_version} detectada, pero no hay build oficial. Instalando torch CPU...")
    if is_windows:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "torch==2.2.2", "torchvision==0.17.2"])
    else:
        subprocess.check_call([sys.executable, "-m", "pip", "install", "torch==2.2.2", "torchvision==0.17.2", "torchaudio==2.2.2"])

def main():
    print("Detectando versión de CUDA...")
    cuda_version = detect_cuda_version()
    if cuda_version:
        print(f"CUDA detectada: {cuda_version}")
    else:
        print("No se detectó CUDA.")
    install_torch(cuda_version)

if __name__ == "__main__":
    main()
