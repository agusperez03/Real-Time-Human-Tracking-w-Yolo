import os
import sys
import subprocess
import time
import webbrowser
import signal
import http.server
import socketserver
import threading
import logging
import tkinter as tk
from tkinter import ttk, messagebox
import requests
from pathlib import Path
import platform
import datetime
import shutil
import socket
import multiprocessing
import atexit


# Configurar logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[logging.StreamHandler()]
)
logger = logging.getLogger("TrackerApp")

# Configuración
BACKEND_PORT = 8000
FRONTEND_PORT = 3000
MAX_RETRIES = 30
LOCK_PORT = 56789  # Puerto para el lock de instancia única

# Variable global para el socket de lock
lock_socket = None

# Obtener ruta base (importante para ejecutable)
if getattr(sys, 'frozen', False):
    BASE_DIR = Path(sys._MEIPASS) if hasattr(sys, '_MEIPASS') else Path(os.path.dirname(sys.executable))
    logger.info(f"Ejecutando desde ejecutable PyInstaller. BASE_DIR: {BASE_DIR}")
else:
    BASE_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
    logger.info(f"Ejecutando como script. BASE_DIR: {BASE_DIR}")

# Definir rutas relativas a la base
BACKEND_DIR = BASE_DIR / "backend"
FRONTEND_BUILD_DIR = BASE_DIR / "pwa-react-video" / "dist"
VENV_PATH = BASE_DIR / "venv"

def cleanup_lock():
    """Limpia el socket de lock al salir"""
    global lock_socket
    if lock_socket:
        try:
            lock_socket.close()
            logger.info("Socket de lock cerrado correctamente")
        except:
            pass

def acquire_lock():
    """Intenta adquirir el lock de instancia única"""
    global lock_socket
    try:
        lock_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        lock_socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        lock_socket.bind(("127.0.0.1", LOCK_PORT))
        lock_socket.listen(1)
        
        # Registrar cleanup al salir
        atexit.register(cleanup_lock)
        
        logger.info(f"Lock adquirido en puerto {LOCK_PORT}")
        return True
    except socket.error as e:
        logger.warning(f"No se pudo adquirir el lock: {e}")
        if lock_socket:
            try:
                lock_socket.close()
            except:
                pass
            lock_socket = None
        return False

def is_already_running():
    """Verifica si ya hay otra instancia ejecutándose"""
    try:
        test_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        test_socket.settimeout(1)
        result = test_socket.connect_ex(("127.0.0.1", LOCK_PORT))
        test_socket.close()
        
        if result == 0:
            logger.info("Otra instancia ya está ejecutándose")
            return True
        else:
            logger.info("No se detectó otra instancia")
            return False
    except Exception as e:
        logger.error(f"Error verificando instancia: {e}")
        return False

def show_already_running_message():
    """Muestra mensaje cuando ya hay una instancia corriendo"""
    try:
        # Crear una ventana temporal para mostrar el mensaje
        root = tk.Tk()
        root.withdraw()  # Ocultar la ventana principal
        
        messagebox.showinfo(
            "TrackerApp ya está ejecutándose",
            "TrackerApp ya está ejecutándose en este sistema.\n\n"
            "Si no puedes verla, revisa la barra de tareas o la bandeja del sistema."
        )
        
        root.destroy()
        
        # Intentar abrir el navegador con la aplicación
        try:
            webbrowser.open(f"http://localhost:{FRONTEND_PORT}")
        except:
            pass
            
    except Exception as e:
        logger.error(f"Error mostrando mensaje: {e}")

def find_system_python():
    """Encuentra un intérprete de Python del sistema que tenga las dependencias"""
    python_candidates = []
    
    # IMPORTANTE: NO incluir sys.executable si estamos en un ejecutable PyInstaller
    # porque sería el .exe y no el intérprete Python
    if not getattr(sys, 'frozen', False):
        # Solo si NO estamos en un ejecutable, incluir sys.executable
        python_candidates.append(sys.executable)
    
    # Buscar intérpretes Python del sistema
    python_candidates.extend([
        "python",
        "python3",
        "py",
        shutil.which("python"),
        shutil.which("python3"),
        shutil.which("py")
    ])
    
    # Agregar Python del venv si existe
    if VENV_PATH.exists():
        if os.name == 'nt':
            venv_python = VENV_PATH / "Scripts" / "python.exe"
        else:
            venv_python = VENV_PATH / "bin" / "python"
        
        if venv_python.exists():
            python_candidates.insert(0, str(venv_python))
            logger.info(f"[PYTHON] Venv Python encontrado: {venv_python}")
    
    # Agregar ubicaciones comunes de Python en el sistema
    common_python_paths = []
    if os.name == 'nt':  # Windows
        common_python_paths = [
            r"C:\Python39\python.exe",
            r"C:\Python310\python.exe",
            r"C:\Python311\python.exe",
            r"C:\Python312\python.exe",
            r"C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python39\python.exe",
            r"C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python310\python.exe",
            r"C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python311\python.exe",
            r"C:\Users\%USERNAME%\AppData\Local\Programs\Python\Python312\python.exe",
        ]
        # Expandir variables de entorno
        common_python_paths = [os.path.expandvars(path) for path in common_python_paths]
    else:  # Unix-like
        common_python_paths = [
            "/usr/bin/python3",
            "/usr/bin/python",
            "/usr/local/bin/python3",
            "/usr/local/bin/python",
            "/opt/python3/bin/python3",
        ]
    
    # Agregar rutas que realmente existan
    for path in common_python_paths:
        if os.path.exists(path):
            python_candidates.append(path)
    
    # Probar cada candidato
    for python_exe in python_candidates:
        if not python_exe:
            continue
        
        # VERIFICACIÓN CRÍTICA: Asegurarse de que no sea el propio ejecutable
        if getattr(sys, 'frozen', False) and python_exe == sys.executable:
            logger.warning(f"[PYTHON] Saltando {python_exe} porque es el propio ejecutable")
            continue
            
        try:
            # Verificar que sea un ejecutable válido
            result = subprocess.run(
                [python_exe, "-c", "import sys; print(sys.version)"],
                capture_output=True,
                text=True,
                timeout=10
            )
            
            if result.returncode == 0:
                logger.info(f"[PYTHON] Candidato válido: {python_exe}")
                logger.info(f"[PYTHON] Versión: {result.stdout.strip()}")
                
                # Verificar dependencias críticas
                dep_check = subprocess.run(
                    [python_exe, "-c", "import fastapi, uvicorn, ultralytics; print('OK')"],
                    capture_output=True,
                    text=True,
                    timeout=15
                )
                
                if dep_check.returncode == 0:
                    logger.info(f"[PYTHON] ✅ Python con dependencias encontrado: {python_exe}")
                    return python_exe
                else:
                    logger.warning(f"[PYTHON] ❌ {python_exe} no tiene las dependencias necesarias")
                    logger.warning(f"[PYTHON] Error: {dep_check.stderr}")
                    
        except Exception as e:
            logger.warning(f"[PYTHON] Error probando {python_exe}: {e}")
            continue
    
    logger.error("[PYTHON] ❌ No se encontró un Python válido con las dependencias")
    return None

def create_diagnostic_info(directory):
    """Crea un archivo con información de diagnóstico sobre el entorno"""
    try:
        diagnostic_file = Path(directory) / "diagnostico.txt"
        with open(diagnostic_file, "w", encoding='utf-8') as f:
            f.write(f"Fecha y hora: {datetime.datetime.now()}\n")
            f.write(f"Sistema: {platform.system()} {platform.release()}\n")
            f.write(f"Python: {sys.version}\n")
            f.write(f"Ejecutable: {sys.executable}\n")
            f.write(f"BASE_DIR: {BASE_DIR}\n")
            f.write(f"BACKEND_DIR existe: {BACKEND_DIR.exists()}\n")
            f.write(f"FRONTEND_BUILD_DIR existe: {FRONTEND_BUILD_DIR.exists()}\n\n")
            
            if BACKEND_DIR.exists():
                yolo_model = BACKEND_DIR / "yolov8n.pt"
                f.write(f"Modelo YOLO existe: {yolo_model.exists()}\n")
                if yolo_model.exists():
                    f.write(f"Tamaño del modelo: {yolo_model.stat().st_size} bytes\n")
                
                f.write("\nArchivos en el directorio backend:\n")
                for file in BACKEND_DIR.iterdir():
                    f.write(f"- {file.name} ({file.stat().st_size} bytes)\n")
                    
                input_dir = BACKEND_DIR / "inputs"
                output_dir = BACKEND_DIR / "outputs"
                f.write(f"\nDirectorio inputs existe: {input_dir.exists()}\n")
                f.write(f"Directorio outputs existe: {output_dir.exists()}\n")
        
        return True
    except Exception as e:
        logger.error(f"Error al crear diagnóstico: {e}")
        return False

class ControlWindow:
    """Ventana de control persistente para la aplicación"""
    def __init__(self, backend_process):
        self.backend_process = backend_process
        self.root = tk.Tk()
        self.setup_window()
        
    def setup_window(self):
        """Configura la ventana de control"""
        self.root.title("[CONTROL] TrackerApp Control")
        self.root.geometry("320x180")
        self.root.resizable(False, False)
        self.root.configure(bg="#f2f2f2")

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 320) // 2
        y = (screen_height - 180) // 2
        self.root.geometry(f"320x180+{x}+{y}")

        self.root.protocol("WM_DELETE_WINDOW", self.minimize_to_tray)

        style = ttk.Style(self.root)
        style.theme_use('clam')
        style.configure("TLabel", font=("Segoe UI", 10), background="#f2f2f2")
        style.configure("Title.TLabel", font=("Segoe UI", 12, "bold"), foreground="#333333", background="#f2f2f2")
        style.configure("TButton", font=("Segoe UI", 10), padding=6)
        style.map("TButton", background=[("active", "#d9d9d9")])

        ttk.Label(self.root, text="TrackerApp en ejecucion", style="Title.TLabel").pack(pady=(15, 5))

        status_frame = ttk.Frame(self.root, style="TFrame")
        status_frame.pack(fill=tk.X, padx=20)

        ttk.Label(status_frame, text="[OK] Aplicacion activa").pack(anchor="w")

        button_frame = ttk.Frame(self.root, style="TFrame")
        button_frame.pack(fill=tk.X, padx=20, pady=20)

        ttk.Button(button_frame, text="Abrir aplicacion", command=self.open_app).pack(side=tk.LEFT, expand=True)
        ttk.Button(button_frame, text="Salir", command=self.quit_app).pack(side=tk.RIGHT, expand=True)
        
        # Configurar comportamiento específico por OS
        if os.name == 'posix':
            self.root.bind("<Unmap>", lambda event: self.handle_minimize())
    
    def show_window(self):
        """Muestra la ventana"""
        self.root.deiconify()
        self.root.lift()
        self.root.focus_force()
        self.root.attributes('-topmost', True)  # Forzar que aparezca encima
        self.root.after(100, lambda: self.root.attributes('-topmost', False))  # Quitar topmost después
    
    def minimize_to_tray(self):
        """Minimiza la ventana en lugar de cerrarla"""
        self.root.withdraw()
    
    def handle_minimize(self):
        """Gestiona el evento de minimizar la ventana en Linux"""
        pass
    
    def open_app(self):
        """Abre la aplicación en el navegador"""
        webbrowser.open(f"http://localhost:{FRONTEND_PORT}")
    
    def quit_app(self):
        """Cierra la aplicación completamente"""
        try:
            if self.backend_process:
                logger.info("Terminando proceso backend...")
                try:
                    self.backend_process.terminate()
                    self.backend_process.wait(timeout=5)
                except subprocess.TimeoutExpired:
                    logger.warning("El proceso backend no terminó correctamente, forzando terminación...")
                    if os.name == 'nt':
                        subprocess.call(['taskkill', '/F', '/T', '/PID', str(self.backend_process.pid)])
                    else:
                        try:
                            os.kill(self.backend_process.pid, signal.SIGKILL)
                        except:
                            pass
        except Exception as e:
            logger.error(f"Error al terminar el proceso backend: {e}")
        
        logger.info("Cerrando aplicación...")
        cleanup_lock()  # Limpiar el lock antes de salir
        self.root.quit()
        os._exit(0)
    
    def run(self):
        """Ejecuta el bucle principal de la interfaz"""
        self.root.mainloop()

class LoadingScreen:
    def __init__(self, root):
        self.root = root
        self.destroyed = False
        self.root.title("Iniciando TrackerApp")
        self.root.geometry("450x200")
        self.root.resizable(False, False)
        self.root.configure(bg="#1e1e2f")

        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width - 450) // 2
        y = (screen_height - 200) // 2
        self.root.geometry(f"450x200+{x}+{y}")

        self.style = ttk.Style()
        self.style.theme_use("clam")
        self.style.configure("TLabel",
                             background="#1e1e2f",
                             foreground="#f0f0f0",
                             font=("Segoe UI", 11))
        self.style.configure("Title.TLabel",
                             font=("Segoe UI Semibold", 16),
                             foreground="#4FC3F7",
                             background="#1e1e2f")
        self.style.configure("TProgressbar",
                             thickness=10,
                             troughcolor="#2c2c3a",
                             background="#4FC3F7",
                             bordercolor="#2c2c3a",
                             lightcolor="#4FC3F7",
                             darkcolor="#4FC3F7")

        self.title_label = ttk.Label(root, text="Iniciando TrackerApp", style="Title.TLabel", anchor="center")
        self.title_label.pack(pady=(20, 10))

        self.progress = ttk.Progressbar(root, orient="horizontal", length=320, mode="indeterminate", style="TProgressbar")
        self.progress.pack(pady=(5, 10))
        self.progress.start(10)

        self.progress_label = ttk.Label(root, text="Esperando al servidor backend...")
        self.progress_label.pack()

    def update_status(self, message):
        if not self.destroyed:
            try:
                self.progress_label.config(text=message)
                self.root.update()
                logger.info(message)
            except tk.TclError:
                self.destroyed = True

    def complete_and_close(self):
        if not self.destroyed:
            try:
                self.progress.stop()
                self.progress.config(mode="determinate", value=100)
                self.title_label.config(text="Todo listo!")
                self.progress_label.config(text="Abriendo la aplicacion...")
                self.root.update()
                time.sleep(1.5)
            except tk.TclError:
                pass
            finally:
                self.destroyed = True
                self.root.destroy()

def is_port_in_use(port):
    """Verifica si un puerto está en uso"""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(1)
            result = s.connect_ex(('127.0.0.1', port))
            is_used = result == 0
            logger.info(f"[PORT CHECK] Puerto {port}: {'EN USO' if is_used else 'LIBRE'}")
            return is_used
    except Exception as e:
        logger.error(f"Error verificando puerto {port}: {e}")
        return False

def serve_frontend():
    """Servidor HTTP simple para servir los archivos estáticos del frontend."""
    class Handler(http.server.SimpleHTTPRequestHandler):
        def __init__(self, *args, **kwargs):
            super().__init__(*args, directory=FRONTEND_BUILD_DIR, **kwargs)
        
        def end_headers(self):
            self.send_header('Access-Control-Allow-Origin', '*')
            super().end_headers()
        
        def log_message(self, format, *args):
            pass

    try:
        if not FRONTEND_BUILD_DIR.exists():
            logger.error(f"El directorio frontend no existe: {FRONTEND_BUILD_DIR}")
            return
        
        file_count = len(list(FRONTEND_BUILD_DIR.iterdir()))
        logger.info(f"Frontend - Archivos encontrados: {file_count}")
        
        index_file = FRONTEND_BUILD_DIR / "index.html"
        if not index_file.exists():
            logger.error(f"No se encontró index.html en {FRONTEND_BUILD_DIR}")
            return
            
        with socketserver.TCPServer(("localhost", FRONTEND_PORT), Handler) as httpd:
            logger.info(f"[OK] Frontend disponible en http://localhost:{FRONTEND_PORT}")
            httpd.serve_forever()
    except Exception as e:
        logger.error(f"Error iniciando el servidor frontend: {str(e)}")

def run_backend():
    """Inicia el servidor backend FastAPI."""
    logger.info(f"[DIR] Directorio de backend: {BACKEND_DIR}")
    
    if not BACKEND_DIR.exists():
        logger.error(f"El directorio del backend no existe: {BACKEND_DIR}")
        return None
    
    # Verificar archivos críticos
    main_file = BACKEND_DIR / "main.py"
    if not main_file.exists():
        logger.error(f"[CRITICAL] No se encuentra main.py en {BACKEND_DIR}")
        return None
    
    procesamiento_file = BACKEND_DIR / "procesamiento.py"
    if not procesamiento_file.exists():
        logger.error(f"[CRITICAL] No se encuentra procesamiento.py en {BACKEND_DIR}")
        return None
    
    yolo_model = BACKEND_DIR / "yolov8n.pt"
    if not yolo_model.exists():
        logger.error(f"[CRITICAL] No se encuentra yolov8n.pt en {BACKEND_DIR}")
        return None
    
    logger.info("[OK] Todos los archivos críticos encontrados")
    
    # Crear directorios necesarios
    input_dir = BACKEND_DIR / "inputs"
    output_dir = BACKEND_DIR / "outputs"
    
    for dir_path in [input_dir, output_dir]:
        if not dir_path.exists():
            dir_path.mkdir(parents=True, exist_ok=True)
            logger.info(f"Creado directorio: {dir_path}")
    
    create_diagnostic_info(BASE_DIR)
    
    # Buscar Python del sistema
    logger.info("[PYTHON] Buscando intérprete Python válido...")
    python_exe = find_system_python()
    
    if not python_exe:
        logger.error("[ERROR] No se encontró un Python válido con las dependencias necesarias")
        messagebox.showerror(
            "Error crítico",
            "No se encontró un intérprete de Python válido con FastAPI, Uvicorn y Ultralytics.\n\n"
            "Asegúrate de que están instalados en tu sistema o entorno virtual."
        )
        return None
    
    log_file = BASE_DIR / "backend_log.txt"
    logger.info(f"[LOG] Archivo de log: {log_file}")
    
    env = os.environ.copy()
    
    # Cambiar al directorio backend
    try:
        original_dir = os.getcwd()
        os.chdir(BACKEND_DIR)
        logger.info(f"[OK] Cambiado al directorio: {BACKEND_DIR}")
    except Exception as e:
        logger.error(f"[ERROR] Error al cambiar al directorio backend: {e}")
        return None
    
    try:
        # Script simplificado que usa uvicorn directamente
        script_content = '''
import sys
import os
import time

print("[BACKEND] Iniciando servidor backend...")
print(f"[BACKEND] Python: {sys.executable}")
print(f"[BACKEND] Directorio: {os.getcwd()}")

try:
    import uvicorn
    print("[BACKEND] Uvicorn importado correctamente")
    
    # Verificar que main.py existe y se puede importar
    if not os.path.exists("main.py"):
        print("[ERROR] main.py no encontrado")
        sys.exit(1)
    
    print("[BACKEND] Iniciando uvicorn...")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        log_level="info",
        access_log=True
    )
    
except Exception as e:
    print(f"[ERROR] Error en backend: {e}")
    import traceback
    traceback.print_exc()
    time.sleep(30)  # Mantener para debug
    sys.exit(1)
'''
        
        script_file = Path("run_backend_simple.py")
        with open(script_file, "w", encoding='utf-8') as f:
            f.write(script_content)
        
        logger.info("[OK] Script backend simplificado creado")
        
        # Ejecutar con el Python del sistema
        cmd = [python_exe, str(script_file)]
        logger.info(f"[CMD] Ejecutando: {' '.join(cmd)}")
        
        with open(log_file, "w", encoding='utf-8') as f:
            backend_process = subprocess.Popen(
                cmd,
                env=env,
                stdout=f,
                stderr=subprocess.STDOUT,
                bufsize=1,
                universal_newlines=True,
                cwd=str(BACKEND_DIR)
            )
            logger.info(f"[OK] Proceso backend iniciado con PID: {backend_process.pid}")
            return backend_process
            
    except Exception as e:
        logger.error(f"[ERROR] Error al iniciar el proceso backend: {e}")
        return None
    finally:
        # Volver al directorio original
        os.chdir(original_dir)

def check_backend_ready():
    """Comprueba si el backend ya está listo para recibir conexiones."""
    url = f"http://localhost:{BACKEND_PORT}"
    try:
        response = requests.get(url, timeout=2)
        if response.status_code in [200, 404, 422]:
            return True
    except requests.RequestException:
        pass
    return False

def main():
    """Función principal que inicia todo el sistema."""
    
    # VERIFICACIÓN DE INSTANCIA ÚNICA AL INICIO
    logger.info("Verificando si ya hay una instancia ejecutándose...")
    
    if is_already_running():
        logger.warning("Otra instancia de la aplicación ya está en ejecución.")
        show_already_running_message()
        return
    
    # Intentar adquirir el lock
    if not acquire_lock():
        logger.error("No se pudo adquirir el lock de instancia única")
        show_already_running_message()
        return
    
    logger.info("Lock adquirido correctamente, continuando con el inicio...")
    
    def check_backend_environment():
        """Verifica si el entorno está configurado correctamente."""
        try:
            logger.info("[CHECK] Verificando entorno del backend...")
            
            # Verificar archivos
            main_file = BACKEND_DIR / "main.py"
            if main_file.exists():
                size = main_file.stat().st_size
                logger.info(f"[OK] Archivo principal encontrado: {main_file} ({size} bytes)")
            else:
                logger.error(f"[ERROR] No se encuentra el archivo principal: {main_file}")
                return False
            
            return True
        except Exception as e:
            logger.error(f"[ERROR] Error al verificar el entorno: {str(e)}")
            return False
        
    # Verificar puertos
    logger.info("[PORT] Verificando disponibilidad de puertos...")
    
    backend_port_busy = is_port_in_use(BACKEND_PORT)
    frontend_port_busy = is_port_in_use(FRONTEND_PORT)
    
    if backend_port_busy:
        logger.error(f"[ERROR] El puerto {BACKEND_PORT} (backend) está en uso.")
        messagebox.showerror(
            "Error al iniciar",
            f"El puerto {BACKEND_PORT} está siendo utilizado por otra aplicación.\n\n"
            "Cierre cualquier aplicación que pueda estar usando este puerto y vuelva a intentarlo."
        )
        return
    
    if frontend_port_busy:
        logger.error(f"[ERROR] El puerto {FRONTEND_PORT} (frontend) está en uso.")
        messagebox.showerror(
            "Error al iniciar",
            f"El puerto {FRONTEND_PORT} está siendo utilizado por otra aplicación.\n\n"
            "Cierre cualquier aplicación que pueda estar usando este puerto y vuelva a intentarlo."
        )
        return
    
    logger.info("[PORT] Ambos puertos están disponibles")
    
    # Verificar directorios
    if not BACKEND_DIR.exists():
        logger.error(f"[ERROR] No se encuentra el directorio del backend: {BACKEND_DIR}")
        return
    
    if not FRONTEND_BUILD_DIR.exists():
        logger.error(f"[ERROR] No se encuentra el directorio del frontend: {FRONTEND_BUILD_DIR}")
        return
    
    logger.info("[START] Iniciando la aplicación...")

    # Crear ventana de carga SOLO DESPUÉS de verificar la instancia única
    root = tk.Tk()
    loading_screen = LoadingScreen(root)
    
    loading_screen.update_status("Verificando configuración...")
    if not check_backend_environment():
        loading_screen.update_status("ERROR: Configuración inválida")
        time.sleep(3)
        loading_screen.complete_and_close()
        return
    
    loading_screen.update_status("Iniciando el servidor backend...")
    backend_process = run_backend()
    if not backend_process:
        loading_screen.update_status("ERROR: No se pudo iniciar el backend")
        time.sleep(5)
        loading_screen.complete_and_close()
        return
    
    loading_screen.update_status("Iniciando el servidor frontend...")
    frontend_thread = threading.Thread(target=serve_frontend, daemon=True)
    frontend_thread.start()
    
    # Esperar al backend
    loading_screen.update_status("Esperando que el servidor backend esté listo...")
    retries = 0
    backend_ready = False
    
    while retries < MAX_RETRIES and not backend_ready:
        if check_backend_ready():
            backend_ready = True
            break
        time.sleep(1)
        retries += 1
        loading_screen.update_status(f"Esperando al backend... ({retries}/{MAX_RETRIES})")
    
    if not backend_ready:
        loading_screen.update_status("ADVERTENCIA: Backend no respondió")
        logger.warning("Backend no respondió en el tiempo esperado")
        time.sleep(3)
    
    # Completar y cerrar la pantalla de carga
    loading_screen.complete_and_close()
    
    # Crear ventana de control DESPUÉS de cerrar loading screen
    control_window = ControlWindow(backend_process)
    
    # Abrir en el navegador
    if backend_ready:
        webbrowser.open(f"http://localhost:{FRONTEND_PORT}")
        logger.info("[SUCCESS] Aplicación iniciada correctamente")
    else:
        logger.warning("[WARNING] Aplicación iniciada pero el backend puede no estar funcionando")
    
    logger.info("[INFO] Usa la ventana de control para gestionar la aplicación.")
    
    # Ejecutar el bucle principal de la ventana de control
    try:
        control_window.run()
    finally:
        # Asegurarse de limpiar el lock al salir
        cleanup_lock()

if __name__ == "__main__":
    import multiprocessing
    multiprocessing.freeze_support()
    
    try:
        main()
    except KeyboardInterrupt:
        logger.info("Aplicación interrumpida por el usuario")
        cleanup_lock()
    except Exception as e:
        logger.error(f"Error inesperado: {e}")
        cleanup_lock()
        raise