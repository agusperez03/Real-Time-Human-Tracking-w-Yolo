
# -- mode: python ; coding: utf-8 --
import os
import glob  # Añadido el import de glob que faltaba
block_cipher = None

# Definir las rutas de salida personalizadas
dist_path = 'TrackerApp_demo\dist'
build_path = 'TrackerApp_demo\build\TrackerApp'

# Obtener las rutas de torch y torchvision
import torch
import torchvision
torch_path = os.path.dirname(torch.__file__)
torchvision_path = os.path.dirname(torchvision.__file__)

a = Analysis(
    ['app_launcher.py'],
    pathex=[],
    binaries=[],
    datas=[
        ('backend', 'backend'),  # Incluye todo el directorio del backend
        ('pwa-react-video/dist', 'pwa-react-video/dist'),  # Incluye los archivos compilados del frontend
        ('yolov8n.pt', 'backend'),  # Incluye el modelo YOLO en el directorio backend
        ('yolov8n.pt', '.'),
        (torch_path, 'torch'),  # Incluye todo el directorio de torch
        (torchvision_path, 'torchvision'),  # Incluye todo el directorio de torchvision
        ('backend/inputs', 'backend/inputs'),
        ('backend/outputs', 'backend/outputs'),
        (r'C:\Users\drone\OneDrive\Escritorio\Uni\Ing_de_Software_Tracking\real-time-human-tracking\venv\lib\site-packages\torch\lib', r'torch/lib'),
        (r'C:\Users\drone\OneDrive\Escritorio\Uni\Ing_de_Software_Tracking\real-time-human-tracking\venv\lib\site-packages\torch\cuda', r'torch\cuda'),
        (r'C:\Users\drone\OneDrive\Escritorio\Uni\Ing_de_Software_Tracking\real-time-human-tracking\venv\lib\site-packages\torch\bin', r'torch\bin'),
    ],
    hiddenimports=[
        'uvicorn.logging',
        'uvicorn.protocols',
        'uvicorn.lifespan',
        'uvicorn.protocols.http',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.websockets_impl',
        'PIL._tkinter_finder',
        'fastapi',
        'fastapi.staticfiles',
        'fastapi.middleware',
        'starlette',
        'starlette.routing',
        'starlette.middleware',
        'starlette.middleware.cors',
        'starlette.staticfiles',
        'pydantic',
        'pydantic.json',
        'pydantic_core',
        'pydantic.functional_validators',
        'pydantic_core._pydantic_core',
        'websockets',
        'httptools',
        'watchfiles',
        'torch',
        'torch.nn',
        'torch.utils',
        'torch.nn.functional',
        'torch.backends.cudnn',
        'torch.backends.cuda',
        'torch.jit',
        'torch._C',
        'torch.cuda',
        'torch.backends.cudnn',
        'torch.distributed',
        'torch.optim',
        'torch.autograd',
        'torch._jit_internal',
        'torch.cuda.amp',
        'torch.nn.modules.utils',
        'torch.distributions',
        'torch.distributions.constraints',
        'torch.distributions.utils',
        'torch.distributions.transforms',
        'torch.autograd.function',
        'torch.autograd.functional',
        'torch.jit._script',
        'torch.jit._trace',
        'torch._dynamo',
        'torch._inductor',
        'torch.fx',
        'torch.utils.data',
        'torch.distributed.optim',
        'torch._dynamo.config',
        'torch._dynamo.utils',
        'torch._dynamo.variables',
        'torch._subclasses',
        'torch.utils._pytree',
        'torchvision',
        'torchvision.transforms',
        'torchvision.models',
        'torchvision.transforms.functional',
        'torchvision.io',
        'torchvision.transforms._functional_pil',
        'cv2',
        'numpy',
        'matplotlib',
        'matplotlib.backends.backend_agg',
        'pandas',
        'scipy',
        'asyncio',
        'concurrent.futures',
        'PIL.Image',
        'PIL.ImageDraw',
        'PIL.ImageFont',
        'PIL.ImageTk',
        'Xlib',
        'Xlib.protocol',
        'Xlib.display',
        'triton',
        'triton.runtime',
        'nvtx',
        'nvidia.cuda_nvrtc',
        'nvidia.cublas',
        'nvidia.cudnn',
        'nvidia.cufft',
        'nvidia.curand',
        'nvidia.cusolver',
        'nvidia.cusparse',
        'filelock',
        'glob2',
        'jinja2',
        'mpmath',
        'networkx',
        'sympy',
        'python_multipart',
        'python_dotenv',
        'uvloop',
        'uvloop.loop',
        'opencv-python',
        'cv2.cv2',
        'pystray._backend_gtk',
        'ultralytics',
        'ultralytics.nn.tasks',
        'ultralytics.cfg',
        'ultralytics.nn',
        'ultralytics.engine.model',
        'ultralytics.engine.results',
        'ultralytics.engine.predictor',
        'ultralytics.engine.trainer',
        'ultralytics.utils',
        'ultralytics.utils.checks',
        'ultralytics.trackers',
        'ultralytics.nn.autobackend',
        'ultralytics.nn.modules',
        'psutil',
        'tqdm',
    ],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
)

# Asegurarse de que YOLO se copie correctamente
yolo_datas = [(f, 'backend/' + os.path.basename(f), 'DATA') 
              for f in glob.glob('./backend/*.pt') + glob.glob('./*.pt')]
a.datas.extend(yolo_datas)

# Agregar archivos YAML de configuración si existen
yaml_datas = [(f, 'backend/' + os.path.basename(f), 'DATA') 
              for f in glob.glob('./backend/*.yaml')]
a.datas.extend(yaml_datas)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)
exe = EXE(
    pyz,
    a.scripts,
    [],
    exclude_binaries=True,  # Cambiado a True para separar binarios
    name='TrackerApp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon='app_icon.ico' if os.path.exists('app_icon.ico') else None,
)

# Usar COLLECT para crear una estructura de carpetas
coll = COLLECT(
    exe,
    a.binaries,
    a.zipfiles,
    a.datas,
    strip=False,
    upx=True,
    upx_exclude=[],
    name='TrackerApp',
)
