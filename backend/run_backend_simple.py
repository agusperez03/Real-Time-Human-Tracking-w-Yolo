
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
