import os
import subprocess
import sys
import shutil
import site
from pathlib import Path
import datetime
import torch
import torchvision

def check_virtual_env():
    """Verifica si se está ejecutando en un entorno virtual"""
    return hasattr(sys, 'real_prefix') or (hasattr(sys, 'base_prefix') and sys.base_prefix != sys.prefix)

def create_executable():
    """
    Crea un ejecutable a partir del script app_launcher.py y organiza todos los archivos
    en una estructura de carpetas clara para facilitar la distribución.
    """
    print("🔧 Configurando el entorno para crear el ejecutable...")
    
    # Verificar si estamos en un entorno virtual
    if not check_virtual_env():
        print("⚠️  No estás en un entorno virtual.")
        print("1. Crea un entorno virtual: python3 -m venv venv")
        print("2. Actívalo: source venv/bin/activate (Linux/Mac) o venv\\Scripts\\activate (Windows)")
        print("3. Instala las dependencias: pip install -r backend/requirements.txt")
        print("4. Instala PyInstaller: pip install pyinstaller")
        print("5. Ejecuta este script nuevamente.")
        return
    print("✅ Entorno virtual detectado")
    
    # Instalar PyInstaller si no está instalado
    try:
        import PyInstaller
        print("✅ PyInstaller ya está instalado")
    except ImportError:
        print("📦 Instalando PyInstaller...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "pyinstaller"])
    
    # Verificar FFmpeg
    try:
        ffmpeg_result = subprocess.run(['ffmpeg', '-version'], 
                                     stdout=subprocess.PIPE, 
                                     stderr=subprocess.PIPE)
        if ffmpeg_result.returncode == 0:
            print("✅ FFmpeg detectado en el sistema")
        else:
            print("⚠️ FFmpeg no está instalado o no está en el PATH")
    except FileNotFoundError:
        print("⚠️ FFmpeg no encontrado. Asegúrate de instalarlo y tenerlo en el PATH")
    
    # Determinar la plataforma
    is_windows = sys.platform.startswith('win')
    is_mac = sys.platform.startswith('darwin')
    is_linux = sys.platform.startswith('linux')
    
    # Nombre del archivo ejecutable según la plataforma
    exe_name = "TrackerApp.exe" if is_windows else "TrackerApp"
    
    # Crear carpeta principal para la distribución
    main_dir = Path("TrackerApp_demo")
    if main_dir.exists():
        # Si ya existe la carpeta, añadimos un timestamp para evitar sobrescribirla
        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        main_dir = Path(f"TrackerApp_{timestamp}")
    
    main_dir.mkdir(exist_ok=True)
    print(f"📁 Creada carpeta principal de distribución: {main_dir}")
    
    # Crear carpetas para build y dist dentro de la carpeta principal
    build_dir = main_dir / "build"
    dist_dir = main_dir / "dist"
    
    build_dir.mkdir(exist_ok=True)
    dist_dir.mkdir(exist_ok=True)
    
    # Copiar modelo YOLO a directorio actual y al directorio backend
    yolo_model_path = Path("backend/yolov8n.pt")
    if yolo_model_path.exists():
        # Copiar a la carpeta principal
        shutil.copy2(yolo_model_path, main_dir)
        # Copiar directamente al backend también
        backend_folder = main_dir / "backend"
        backend_folder.mkdir(exist_ok=True)
        shutil.copy2(yolo_model_path, backend_folder)
        print(f"📄 Copiado modelo YOLO: {yolo_model_path} → {main_dir / yolo_model_path.name}")
        print(f"📄 Copiado modelo YOLO: {yolo_model_path} → {backend_folder / yolo_model_path.name}")
    else:
        print(f"⚠️ Modelo YOLO no encontrado en: {yolo_model_path}")
        
    # Asegurarse de que el directorio backend/inputs y backend/outputs existan
    inputs_dir = Path("backend/inputs")
    outputs_dir = Path("backend/outputs")
    if not inputs_dir.exists():
        inputs_dir.mkdir(parents=True, exist_ok=True)
        print(f"📁 Creado directorio inputs: {inputs_dir}")
    if not outputs_dir.exists():
        outputs_dir.mkdir(parents=True, exist_ok=True)
        print(f"📁 Creado directorio outputs: {outputs_dir}")
    
    # Obtener las rutas de torch y torchvision
    torch_path = os.path.dirname(torch.__file__)
    torchvision_path = os.path.dirname(torchvision.__file__)
    
    # Obtener las rutas específicas de PyTorch que necesitamos incluir
    torch_lib_path = os.path.join(os.path.dirname(torch.__file__), 'lib')
    additional_data = []
    
    # Verificar si existen y añadirlos
    if os.path.exists(torch_lib_path):
        additional_data.append((torch_lib_path, 'torch/lib'))
    
    # También incluir CUDA si está disponible
    torch_cuda_path = None
    for p in site.getsitepackages():
        cuda_candidates = [
            os.path.join(p, 'torch', 'cuda'),
            os.path.join(p, 'torch', 'bin')
        ]
        for candidate in cuda_candidates:
            if os.path.exists(candidate):
                torch_cuda_path = candidate
                additional_data.append((torch_cuda_path, os.path.join('torch', os.path.basename(candidate))))
    
    # Verificar paquetes instalados antes de incluirlos en hiddenimports
    installed_packages = subprocess.check_output([sys.executable, "-m", "pip", "freeze"]).decode()
    installed_packages = [pkg.split("==")[0].lower() for pkg in installed_packages.split()]
    
    # Función para verificar si un paquete está instalado
    def is_package_installed(package_name):
        return any(package_name.lower() == pkg.lower() for pkg in installed_packages)
    
    # Preparar lista de hiddenimports filtrada
    hiddenimports = []
    
    # ===== IMPORTS CRÍTICOS PARA FASTAPI =====
    critical_fastapi_imports = [
        'fastapi',
        'fastapi.applications',
        'fastapi.routing',
        'fastapi.staticfiles',
        'fastapi.middleware',
        'fastapi.middleware.cors',  # ← Este era el que faltaba!
        'fastapi.middleware.trustedhost',
        'fastapi.middleware.httpsredirect',
        'fastapi.middleware.gzip',
        'fastapi.responses',
        'fastapi.params',
        'fastapi.datastructures',
        'fastapi.encoders',
        'fastapi.exceptions',
        'fastapi.background',
        'fastapi.security',
        'fastapi.utils',
        'fastapi.openapi',
        'fastapi.openapi.docs',
        'fastapi.openapi.models',
        'fastapi.openapi.utils',
        'starlette',
        'starlette.applications',
        'starlette.routing',
        'starlette.middleware',
        'starlette.middleware.cors',
        'starlette.middleware.base',
        'starlette.middleware.errors',
        'starlette.middleware.sessions',
        'starlette.middleware.trustedhost',
        'starlette.middleware.httpsredirect',
        'starlette.middleware.gzip',
        'starlette.responses',
        'starlette.requests',
        'starlette.staticfiles',
        'starlette.background',
        'starlette.datastructures',
        'starlette.exceptions',
        'starlette.status',
        'starlette.types',
        'starlette.convertors',
        'starlette.concurrency',
        'starlette.formparsers',
        'starlette.websockets',
    ]
    
    # ===== IMPORTS CRÍTICOS PARA UVICORN =====
    critical_uvicorn_imports = [
        'uvicorn',
        'uvicorn.main',
        'uvicorn.server',
        'uvicorn.config',
        'uvicorn.logging',
        'uvicorn.protocols',
        'uvicorn.protocols.http',
        'uvicorn.protocols.http.h11_impl',
        'uvicorn.protocols.http.httptools_impl',
        'uvicorn.protocols.websockets',
        'uvicorn.protocols.websockets.websockets_impl',
        'uvicorn.protocols.websockets.wsproto_impl',
        'uvicorn.lifespan',
        'uvicorn.lifespan.on',
        'uvicorn.lifespan.off',
        'uvicorn.workers',
        'uvicorn.importer',
        'uvicorn.middleware',
        'uvicorn.middleware.proxy_headers',
        'uvicorn.middleware.wsgi',
        'uvicorn.middleware.asgi2',
        'uvicorn.middleware.message_logger',
        'uvicorn.supervisors',
        'uvicorn.supervisors.basereload',
        'uvicorn.supervisors.statreload',
        'uvicorn.supervisors.watchgodreload',
    ]
    
    # ===== IMPORTS PARA PYDANTIC =====
    pydantic_imports = [
        'pydantic',
        'pydantic.main',
        'pydantic.fields',
        'pydantic.types',
        'pydantic.typing',
        'pydantic.utils',
        'pydantic.validators',
        'pydantic.json',
        'pydantic.schema',
        'pydantic.config',
        'pydantic.error_wrappers',
        'pydantic.errors',
        'pydantic.parse',
        'pydantic.class_validators',
        'pydantic.functional_validators',
        'pydantic_core',
        'pydantic_core._pydantic_core',
    ]
    
    # Agregar todos los imports críticos
    hiddenimports.extend(critical_fastapi_imports)
    hiddenimports.extend(critical_uvicorn_imports)
    hiddenimports.extend(pydantic_imports)
    
    # Paquetes principales y siempre necesarios
    required_imports = [
        'PIL._tkinter_finder',
        'websockets', 'httptools', 'watchfiles',
        'torch', 'torch.nn', 'torch.utils', 'torch.nn.functional',
        'torch.backends.cudnn', 'torch.backends.cuda', 'torch.jit',
        'torch._C', 'torch.cuda', 'torch.backends.cudnn',
        'torch.distributed', 'torch.optim', 'torch.autograd',
        'torch._jit_internal', 'torch.cuda.amp', 'torch.nn.modules.utils',
        'torch.distributions', 'torch.distributions.constraints',
        'torch.distributions.utils', 'torch.distributions.transforms',
        'torch.autograd.function', 'torch.autograd.functional',
        'torch.jit._script', 'torch.jit._trace',
        'torch._dynamo', 'torch._inductor', 'torch.fx',
        'torch.utils.data', 'torch.distributed.optim',
        'torch._dynamo.config', 'torch._dynamo.utils', 'torch._dynamo.variables',
        'torch._subclasses', 'torch.utils._pytree',
        'torchvision', 'torchvision.transforms', 'torchvision.models',
        'torchvision.transforms.functional', 'torchvision.io',
        'torchvision.transforms._functional_pil',
        'cv2', 'numpy', 'matplotlib', 'matplotlib.backends.backend_agg',
        'pandas', 'scipy',
        'asyncio', 'concurrent.futures',
        'PIL.Image', 'PIL.ImageDraw', 'PIL.ImageFont',
        'PIL.ImageTk',
    ]
    
    hiddenimports.extend(required_imports)
    
    # Hiddenimports adicionales basados en tus dependencias
    additional_imports = [
        'triton', 'triton.runtime',
        'nvtx', 'nvidia.cuda_nvrtc', 'nvidia.cublas', 'nvidia.cudnn',
        'nvidia.cufft', 'nvidia.curand', 'nvidia.cusolver', 'nvidia.cusparse',
        'filelock', 'glob2', 'jinja2', 'mpmath', 'networkx', 'sympy',
        'python_multipart', 'python_dotenv',
        'uvloop', 'uvloop.loop',
        'opencv-python', 'cv2.cv2'
    ]
    
    hiddenimports.extend(additional_imports)
    
    # Mejorar detección de CUDA
    if torch.cuda.is_available():
        cuda_libs = [
            'nvidia.cublas', 'nvidia.cudnn', 'nvidia.cufft', 
            'nvidia.curand', 'nvidia.cusolver', 'nvidia.cusparse',
            'nvidia.nvtx', 'nvidia.nvrtc'
        ]
        hiddenimports.extend(cuda_libs)
        print("✅ CUDA detectado y agregado a hiddenimports")
    
    # Verificar paquetes opcionales
    optional_packages = {
        'pystray._backend_gtk': 'pystray',
        'ultralytics': 'ultralytics',
        'ultralytics.nn.tasks': 'ultralytics',
        'ultralytics.cfg': 'ultralytics',
        'ultralytics.nn': 'ultralytics',
        'ultralytics.engine.model': 'ultralytics',
        'ultralytics.engine.results': 'ultralytics',
        'ultralytics.engine.predictor': 'ultralytics',
        'ultralytics.engine.trainer': 'ultralytics',
        'ultralytics.utils': 'ultralytics',
        'ultralytics.utils.checks': 'ultralytics',
        'ultralytics.trackers': 'ultralytics',
        'ultralytics.nn.autobackend': 'ultralytics',
        'ultralytics.nn.modules': 'ultralytics',
        'psutil': 'psutil',
        'safetensors': 'safetensors',
        'sklearn': 'scikit-learn',
        'thop': 'thop',
        'tqdm': 'tqdm',
        'seaborn': 'seaborn',
        'ffmpeg': 'ffmpeg-python',
        'ffmpeg.video': 'ffmpeg-python'
    }
    
    for import_name, package_name in optional_packages.items():
        if is_package_installed(package_name):
            hiddenimports.append(import_name)
    
    # Verificar la versión de ultralytics para usar las rutas correctas
    if is_package_installed('ultralytics'):
        try:
            ultralytics_version_check = subprocess.check_output([sys.executable, "-c", 
                                                               "import ultralytics; print(ultralytics.__version__)"]).decode().strip()
            print(f"Versión de ultralytics detectada: {ultralytics_version_check}")
            
            # Verificar empíricamente qué módulos están disponibles
            try:
                import ultralytics.yolo
                hiddenimports.append('ultralytics.yolo')
                
                # Verificar submódulos
                for submodule in ['data', 'engine', 'utils', 'v8', 'v8.detect']:
                    try:
                        __import__(f'ultralytics.yolo.{submodule}')
                        hiddenimports.append(f'ultralytics.yolo.{submodule}')
                    except ImportError:
                        print(f"⚠️ Submódulo ultralytics.yolo.{submodule} no encontrado, se excluirá")
            except ImportError:
                print("⚠️ Módulo ultralytics.yolo no encontrado, se excluirá")
                
            # Verificar que el modelo de YOLO funcione correctamente
            try:
                print("🔍 Verificando modelo YOLO...")
                import_check = subprocess.run(
                    [sys.executable, "-c", "from ultralytics import YOLO; model = YOLO('yolov8n.pt'); print('✅ Modelo YOLO verificado')"],
                    capture_output=True,
                    text=True
                )
                if "✅ Modelo YOLO verificado" in import_check.stdout:
                    print("✅ El modelo YOLO funciona correctamente")
                else:
                    print(f"⚠️ Advertencia al verificar el modelo YOLO: {import_check.stderr}")
            except Exception as e:
                print(f"⚠️ Error al verificar el modelo YOLO: {e}")
                
        except Exception as e:
            print(f"⚠️ Error al verificar la versión de ultralytics: {e}")
    
    # Crear un archivo spec personalizado para PyInstaller con las rutas actualizadas
    spec_content = f"""
# -- mode: python ; coding: utf-8 --
import os
import glob  # Añadido el import de glob que faltaba
block_cipher = None

# Definir las rutas de salida personalizadas
dist_path = r'{dist_dir}'
build_path = r'{build_dir / "TrackerApp"}'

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
"""
    
    # Añadir las rutas adicionales si existen
    for src, dest in additional_data:
        spec_content += f"        (r'{src}', r'{dest}'),\n"
    
    spec_content += """    ],
    hiddenimports=[
"""
    
    # Agregar cada importación en una línea separada
    for imp in hiddenimports:
        spec_content += f"        '{imp}',\n"
    
    spec_content += """    ],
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
"""
    # Guardar el spec en la carpeta principal
    spec_file = main_dir / "TrackerApp.spec"
    spec_file.write_text(spec_content)
    print("✅ Archivo spec de PyInstaller creado en la carpeta principal")
    
    # Copiar archivos necesarios a la carpeta principal para la compilación
    required_files = [
        Path("app_launcher.py"),
    ]
    
    # Si existe un icono, copiarlo también
    icon_file = Path("app_icon.ico")
    if icon_file.exists():
        required_files.append(icon_file)
    
    # Copiar las carpetas de código fuente necesarias
    source_dirs = [
        Path("backend"),
        Path("pwa-react-video/dist")
    ]
    
    # Copiar archivos individuales
    for file in required_files:
        if file.exists():
            shutil.copy2(file, main_dir)
            print(f"📄 Copiado: {file} → {main_dir / file.name}")
        else:
            print(f"⚠️ Archivo no encontrado: {file}")
    
    # Copiar directorios completos
    for source_dir in source_dirs:
        if source_dir.exists():
            dest_dir = main_dir / source_dir
            if dest_dir.exists():
                shutil.rmtree(dest_dir)
            shutil.copytree(source_dir, dest_dir)
            print(f"📁 Copiado directorio: {source_dir} → {dest_dir}")
        else:
            print(f"⚠️ Directorio no encontrado: {source_dir}")
    
    # Cambiar al directorio principal para ejecutar PyInstaller
    original_dir = os.getcwd()
    os.chdir(main_dir)
    
    try:
        # Ejecutar PyInstaller desde la carpeta principal
        print("🚀 Ejecutando PyInstaller para crear el ejecutable...")
        subprocess.check_call([
            sys.executable, "-m", "PyInstaller", 
            "--clean", "--noconfirm", 
            "TrackerApp.spec"
        ])
        
        # Verificar si el ejecutable se creó correctamente
        exe_path = Path(f"dist/TrackerApp/{exe_name}")
        if exe_path.exists():
            print(f"✅ Ejecutable creado con éxito en: {main_dir}/{exe_path}")
            print(f"🎯 Estructura final de distribución en: {main_dir}")
            print("📦 Esta carpeta contiene todo lo necesario para distribuir tu aplicación.")
            print("   Puedes comprimir esta carpeta en un archivo .zip y compartirla.")
            print("⚠️ NOTA: Asegúrate de que todas las dependencias de YOLO estén incluidas en el directorio 'backend'")
        else:
            print(f"❌ Error al crear el ejecutable. No se encontró en: {exe_path}")
            print("Revisa el directorio 'dist' para ver si se generó algún archivo ejecutable con otro nombre.")
            
            # Mostrar los archivos en el directorio dist para ayudar a depurar
            if Path("dist").exists():
                print("📁 Contenido del directorio 'dist':")
                for file in Path("dist").iterdir():
                    print(f"  - {file.name}")
    
    finally:
        # Volver al directorio original
        os.chdir(original_dir)
        
    # Crear un archivo README con instrucciones
    readme_content = f"""# Tracker App

## Instrucciones de instalación

1. Descomprime este archivo en la ubicación deseada.
2. Ejecuta `{exe_name}` ubicado en la carpeta `dist/TrackerApp`.

## Requisitos del sistema
- Sistema operativo: Windows/Linux/macOS
- Requisitos adicionales: Cámara web o archivos de video para procesar
- FFmpeg debe estar instalado en el sistema para el procesamiento de video

## Resolución de problemas
Si encuentras algún problema al ejecutar la aplicación, asegúrate de:
- Tener instalados los controladores de la cámara web
- Verificar que los permisos de acceso a la cámara estén habilitados
- Comprobar que los archivos de modelos YOLO (yolov8n.pt) estén correctamente ubicados en la carpeta backend
- Revisar el archivo backend_log.txt para ver errores específicos

## Contenido del paquete
- dist/TrackerApp/: Directorio principal con el ejecutable y todos los archivos necesarios
- dist/TrackerApp/backend/: Contiene los scripts y el modelo de IA
- dist/TrackerApp/pwa-react-video/dist/: Contiene el frontend compilado

## Contacto
Para soporte técnico o consultas, contacta con el equipo de desarrollo.
"""
    
    readme_file = main_dir / "README.md"
    readme_file.write_text(readme_content)
    print("📝 Creado archivo README.md con instrucciones de uso")
    
    # Crear log del proceso de compilación
    log_content = f"""
# Registro de compilación
Fecha: {datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Sistema: {sys.platform}
Python: {sys.version}
PyTorch: {torch.__version__}
CUDA disponible: {torch.cuda.is_available()}
Dependencias principales: ultralytics, fastapi, uvicorn, torch, torchvision
"""
    log_file = main_dir / "build_log.txt"
    log_file.write_text(log_content)
    print("📝 Creado archivo build_log.txt con información de la compilación")

if __name__ == "__main__":
    create_executable()