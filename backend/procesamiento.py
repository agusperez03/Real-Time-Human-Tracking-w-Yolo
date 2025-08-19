# Se desea realizar el flujo principal de un proyecto de tracking mediante YOLOv8.
# Para ello se requiere:
# 1. Cargar el modelo YOLOv8.
# 2. Cargar el video de entrada.
# 3. Realizar la detección de objetos en cada frame del video.
# 4. Realizar el tracking de los objetos detectados.
# 5. Guardar el video de salida con los objetos detectados y su tracking.
# 6. Mostrar el video de salida en una ventana.
# 7. Guardar el video de salida en un archivo.

# Analogamente se busca poder utilizar dicho trackeo en tiempo real, por lo que se requiere:
# 1. Cargar el modelo YOLOv8.
# 2. Capturar el video de la camara.
# 3. Realizar la detección de objetos en cada frame del video.
# 5. Mostrar el video de salida en una ventana.
# 6. Cerrar la ventana al presionar 'delete'.

# Importar las librerías necesarias
from asyncio import subprocess
import os
import cv2
import numpy as np
import torch
from metricas.tracker_group import TrackerGroup
OUTPUT_DIR = "outputs"

# Chequear que este disponible al gpu
try:
    print("[BACKEND] Comprobando disponibilidad de PyTorch...")
    print(f"[BACKEND] PyTorch versión: {torch.__version__}")
    print(f"CUDA version: {torch.version.cuda}")
    print(f"GPU disponible: {torch.cuda.is_available()}")
    DEVICE = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
except ImportError:
    print("No se pudo importar torch. Asegúrate de que PyTorch esté instalado correctamente.")
    DEVICE = 'cpu'

RESOLUTIONS = {
    'min': (320, 256),
    'mid-low': (640, 480),
    'mid-high': (1280, 736),
    'max': (1920, 1088),
    'default': (640, 480)
}


def set_resolution(key: str):
    # Al definirla global, podemos accederla desde cualquier SCOPE de este archivo.
    global RESOLUTION
    if (key not in RESOLUTIONS):
        # Puse esto por si pones cualquier cosa desde el front (aunque no se deberia poder)
        RESOLUTION = RESOLUTIONS['default']
    else:
        RESOLUTION = RESOLUTIONS[key]
    return RESOLUTION


def set_grupos(procesar_grupos: bool):
    global PROCESAR_GRUPOS
    PROCESAR_GRUPOS = procesar_grupos
    return PROCESAR_GRUPOS


# Parametros globales de la aplicacion
PROCESS_DEVICE = DEVICE  # O 'cuda' si se desea usar GPU


# Dibujar los cuadros delimitadores y etiquetas en el frame
def procesar_resultados(model, results, frame, out=None, umbral_conf=0.5):
    boxes = results.boxes.xyxy  # Coordenadas de los cuadros delimitadores
    confianzas = results.boxes.conf
    clases = results.boxes.cls
    for box, conf, cls in zip(boxes, confianzas, clases):
        if int(cls) == 0 and conf >= umbral_conf:  # Solo personas
            x1, y1, x2, y2 = box.tolist()
            label = f'{model.names[int(cls)]} {conf:.2f}'
            cv2.rectangle(frame, (int(x1), int(y1)),
                          (int(x2), int(y2)), (0, 255, 0), 2)
            cv2.putText(frame, label, (int(x1), int(y1) - 10),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

    if out != None:
        out.write(frame)
    else:
        return frame


# Recibe frames por WebSocket, los procesa y devuelve cada frame procesado como JPEG por WebSocket.
async def procesar_video_realtime(model, websocket):
    """
    Recibe frames por WebSocket, los procesa y devuelve
    cada frame procesado como JPEG por WebSocket.
    """

    #  DEBUG: Timer para medir el tiempo entre llegada de frames
    import time
    start_time = time.time()
    aux_time = start_time
    contador_de_frames = 0

    while True:
        # DEBUG: Medir el tiempo entre frames
        elapsed_time = time.time() - aux_time
        aux_time = time.time()  # Reiniciar el timer
        print(f"Tiempo entre llegada de frames: {elapsed_time * 1000:.2f} ms")

        frame_bytes = await websocket.receive_bytes()
        np_arr = np.frombuffer(frame_bytes, np.uint8)
        frame = cv2.imdecode(np_arr, cv2.IMREAD_COLOR)

        # Llama a la función modularizada
        results = model.predict(
            frame, device=PROCESS_DEVICE, imgsz=RESOLUTION)[0]
        processed = procesar_resultados(model, results, frame)

        # Codifica y envía
        _, buffer = cv2.imencode('.jpg', processed)
        await websocket.send_bytes(buffer.tobytes())

        # DEBUG: Contador de frames procesados
        contador_de_frames += 1
        if contador_de_frames % 10 == 0:
            print(
                f"Frames procesados: {contador_de_frames} en {time.time() - start_time:.2f} segundos")


def dibujar_grupos(groups, input_path, output_path):
    """
    Dibuja los grupos frame por frame en un nuevo video.
    El input_path es el video que YA TIENE las personas dibujadas.
    """
    cap = cv2.VideoCapture(input_path)

    if not cap.isOpened():
        raise Exception(f"No se pudo abrir el video: {input_path}")

    print(
        f"[BACKEND] Procesando grupos sobre video con personas: {input_path}")

    # Configurar nuevo video writer para grupos
    fourcc = cv2.VideoWriter_fourcc('V', 'P', '8', '0')
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    groups_writer = cv2.VideoWriter(output_path, fourcc, fps, (width, height))

    if not groups_writer.isOpened():
        cap.release()
        raise Exception(f"No se pudo crear el video de salida: {output_path}")

    try:
        while True:
            ret, frame = cap.read()
            if not ret:
                break

            # Este frame YA TIENE las personas dibujadas
            timestamp = cap.get(cv2.CAP_PROP_POS_MSEC)

            # Dibujar cada grupo ENCIMA del frame que ya tiene personas
            for group in groups:
                bbox = group.get_bbox_history()

                # Dibujar bbox actual si existe para este timestamp exacto
                if timestamp in bbox:
                    x1, y1, x2, y2 = bbox[timestamp]
                    cv2.rectangle(frame, (int(x1), int(y1)),
                                  (int(x2), int(y2)), (255, 0, 0), 2)
                    cv2.putText(frame, f"Group {group.get_id()}",
                                (int(x1), int(y1) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)
                else:
                    # Si no hay bbox exacto, buscar el más cercano
                    closest_timestamp = min(
                        bbox.keys(), key=lambda x: abs(x - timestamp), default=None)

                    # Tolerancia de 50ms
                    if closest_timestamp and abs(closest_timestamp - timestamp) < 50:
                        x1, y1, x2, y2 = bbox[closest_timestamp]
                        cv2.rectangle(frame, (int(x1), int(y1)),
                                      (int(x2), int(y2)), (255, 0, 0), 2)
                        cv2.putText(frame, f"Group {group.get_id()}",
                                    (int(x1), int(y1) - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

            groups_writer.write(frame)

    finally:
        cap.release()
        groups_writer.release()

    print(f"[BACKEND] Video con personas Y grupos guardado en: {output_path}")
    return output_path

# Recibe el video, y lo procesa secuencialmente


async def procesar_video_estatico(tracker, model, input_path: str, output_path: str):
    cap = cv2.VideoCapture(input_path)
    # Configurar writer para video de salida si es necesario
    fourcc = cv2.VideoWriter_fourcc('V', 'P', '8', '0')
    fps = int(cap.get(cv2.CAP_PROP_FPS))
    width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))

    # Si vamos a procesar grupos, usar un archivo temporal primero
    if PROCESAR_GRUPOS:
        temp_output = output_path.replace('.webm', '_temp.webm')
        video_writer = cv2.VideoWriter(
            temp_output, fourcc, fps, (width, height))
    else:
        video_writer = cv2.VideoWriter(
            output_path, fourcc, fps, (width, height))

    tracker.reset_tracking()

    tracker.reset_tracking()  # Reiniciar el tracker antes de procesar
    
    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Timestamp en milisegundos según el contenedor
        ts_ms = cap.get(cv2.CAP_PROP_POS_MSEC)
        tracker.process_frame(model, frame, RESOLUTION, PROCESS_DEVICE, ts_ms)
        frame_anotado = tracker.draw_tracking_results(frame)

        # Guardar frame
        if video_writer:
            video_writer.write(frame_anotado)

    cap.release()
    video_writer.release()

    # Si hay que procesar grupos, usar el video con personas como entrada
    if PROCESAR_GRUPOS:
        # Ahora el input para grupos es el video temporal que tiene las personas
        await procesar_grupos(tracker, temp_output, output_path)
        # Eliminar el archivo temporal
        os.remove(temp_output)


def procesar_camara(model):  # TODO Hacer ésto en websocket tambien...
    # Capturar el video de la camara
    cap = cv2.VideoCapture(0)

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        # Realizar la detección de objetos en cada frame del video
        results = model.predict(frame)

        procesar_resultados(model, results, frame)

        # Mostrar el video de salida en una ventana
        cv2.imshow('YOLOv8 Tracking', frame)

        # Salir al presionar 'q'
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    # Liberar los recursos
    cap.release()
    cv2.destroyAllWindows()


# PROCESAMIENTO DE URL DE YOUTUBE
async def procesar_stream_youtube(model, websocket, url: str):
    """
    Procesar un video de Youtube (incluyendo streams en vivo) y devolver los frames procesados.
    Utiliza yt_dlp y OpenCV para capturar los streams en vivo o videos normales que YOLOv8 
    no puede procesar directamente.
    """
    print(f"Iniciando procesamiento de video/stream de YouTube: {url}")
    import asyncio
    import yt_dlp

    try:

        # Enviamos mensaje al cliente
        await websocket.send_json({"status": "Obteniendo información del video de YouTube..."})

        # Configuramos yt_dlp para obtener la mejor URL del stream
        # El formato 'bestvideo+bestaudio/best' suele funcionar mejor para casi cualquier video
        ydl_opts = {
            'format': 'bestvideo[ext=mp4]+bestaudio[ext=m4a]/best[ext=mp4]/best',
            'quiet': True,
            'no_warnings': True,
            'no_playlist': True,
            # Importante: Establecemos cookies = None para evitar problemas de autenticación
            'cookiesfrombrowser': None,
            # Importante: Configuramos http para evitar problemas de conexión
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            },
            # Establecemos un timeout más largo para dar tiempo a obtener la info
            'socket_timeout': 30,
            # No queremos descargar subtítulos ni metadatos extras
            'writesubtitles': False,
            'writeautomaticsub': False,
        }

        # Obtenemos la información del video/stream
        try:
            # Para YouTube, primero intentamos obtener solo la info básica,
            # lo que es mucho más rápido y evita la "consulta profunda" que causa errores
            with yt_dlp.YoutubeDL({**ydl_opts, 'skip_download': True}) as ydl:
                await websocket.send_json({"status": "Extrayendo información inicial del video..."})
                info_dict = ydl.extract_info(
                    url, download=False, process=False)

                # Si es un playlist, tomamos solo el primer video
                if info_dict.get('_type') == 'playlist':
                    info_dict = info_dict['entries'][0]

                video_id = info_dict.get('id')
                title = info_dict.get('title', 'Video sin título')

                await websocket.send_json({"status": f"Preparando la reproducción de: {title}"})

                print(f"ID del video: {video_id}, Título: {title}")
        except Exception as info_error:
            print(f"Error al obtener info preliminar: {info_error}")
            # Si falla, seguimos con el flujo normal
            pass

        # Ahora extraemos la URL directa del stream para reproducirlo
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            await websocket.send_json({"status": "Extrayendo URL del stream de video..."})

            # Extracción completa de la información
            info = ydl.extract_info(url, download=False)

            # Si lo que obtenemos es una playlist, tomamos solo el primer video
            if info.get('_type') == 'playlist':
                info = info['entries'][0]

            stream_url = info.get('url', None)
            if not stream_url:
                # Intento alternativo: si no hay 'url', buscar en 'formats'
                formats = info.get('formats', [])
                if formats:
                    # Ordenar por calidad y tomar el mejor
                    formats.sort(key=lambda x: x.get(
                        'height', 0), reverse=True)
                    stream_url = formats[0].get('url')

            if not stream_url:
                raise Exception(
                    "No se pudo obtener una URL directa para el stream")

            # Información adicional para depuración y estadísticas
            is_live = info.get('is_live', False)
            duration = info.get('duration')
            title = info.get('title', 'Video sin título')

            print(f"Título: {title}")
            print(f"Es stream en vivo: {is_live}")
            if not is_live and duration:
                print(f"Duración: {duration} segundos")

            # Informar al cliente
            status_msg = f"Procesando: {title}"
            if is_live:
                status_msg += " (stream en vivo)"
            await websocket.send_json({"status": status_msg})

        # Abrimos el stream con OpenCV
        await websocket.send_json({"status": "Conectando al stream de video..."})
        cap = cv2.VideoCapture(stream_url)
        if not cap.isOpened():
            raise Exception("No se pudo abrir el stream de video")

        # Configuramos el tamaño del frame
        video_width = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
        video_height = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
        original_fps = cap.get(cv2.CAP_PROP_FPS)

        print(
            f"Stream abierto: {video_width}x{video_height} a {original_fps} FPS")
        await websocket.send_json({"status": f"Stream conectado: {video_width}x{video_height}"})

        frame_count = 0
        start_time = asyncio.get_event_loop().time()
        last_update_time = start_time

        # Procesamos el stream frame por frame
        while (not asyncio.current_task().cancelled()):
            # Si cancelan la tarea dejo de procesar

            ret, frame = cap.read()

            if not ret:
                # Si no es un stream en vivo, es posible que hayamos llegado al final del video
                if not is_live:
                    print("Se alcanzó el final del video.")
                    await websocket.send_json({"status": "Fin del video."})
                    break

                print("Error al leer el frame del stream, reintentando...")
                await websocket.send_json({"status": "Reconectando al stream..."})

                # Intentamos reconectar hasta 3 veces
                reconnect_attempts = 0
                while reconnect_attempts < 3 and not ret:
                    await asyncio.sleep(1)
                    cap = cv2.VideoCapture(stream_url)
                    ret, frame = cap.read()
                    reconnect_attempts += 1

                if not ret:
                    print("No se pudo recuperar el stream después de varios intentos")
                    await websocket.send_json({"status": "No se pudo recuperar la conexión al video."})
                    break

            try:
                # Redimensionamos el frame según la resolución configurada
                frame = cv2.resize(frame, RESOLUTION)

                # Realizamos la detección con YOLOv8
                results = model.predict(
                    frame,
                    device=PROCESS_DEVICE,
                    imgsz=RESOLUTION,
                    verbose=False
                )[0]

                # Procesamos los resultados
                processed = procesar_resultados(model, results, frame)

                # Codifica y envía el frame procesado
                _, buffer = cv2.imencode('.jpg', processed)
                await websocket.send_bytes(buffer.tobytes())

                # Control de FPS para no saturar la conexión
                frame_count += 1
                current_time = asyncio.get_event_loop().time()

                # Actualizamos estadísticas cada 10 frames o 5 segundos
                if frame_count % 10 == 0 or (current_time - last_update_time) > 5:
                    elapsed = current_time - start_time
                    fps = frame_count / elapsed
                    print(
                        f"Procesando a {fps:.2f} FPS, frames procesados: {frame_count}")
                    last_update_time = current_time

                    # Informamos al cliente cada 50 frames
                    if frame_count % 50 == 0:
                        await websocket.send_json({
                            "status": f"Procesando video: {fps:.1f} FPS",
                            "stats": {
                                "fps": round(fps, 1),
                                "frames": frame_count
                            }
                        })

                # Pequeña pausa para no saturar la CPU/red
                await asyncio.sleep(0.01)  # 10ms entre frames

            except Exception as e:
                print(f"Error procesando/enviando frame: {e}")

                # Si es un error de socket, es posible que el cliente se desconectara
                if "socket" in str(e).lower():
                    print("Posible desconexión del cliente, deteniendo procesamiento.")
                    break

                # Para otros errores, intentamos continuar con el siguiente frame
                continue

    except Exception as e:
        import traceback
        print(f"Error procesando video/stream de YouTube: {e}")
        traceback.print_exc()

        # Enviar mensaje de error al cliente
        try:
            error_msg = str(e)
            # Mensajes más amigables para errores comunes
            if "is streaming live" in error_msg:
                error_msg = "Este es un stream en vivo y requiere procesamiento especial."
            elif "unavailable" in error_msg or "not available" in error_msg:
                error_msg = "El video no está disponible. Puede ser privado o haber sido eliminado."
            elif "blocked" in error_msg or "copyright" in error_msg:
                error_msg = "El video está bloqueado o tiene restricciones de derechos de autor."

            await websocket.send_json({"error": f"Error: {error_msg}"})
        except Exception as send_error:
            print(f"Error al enviar mensaje de error al cliente: {send_error}")

    finally:
        # Asegurarse de liberar los recursos
        try:
            if 'cap' in locals() and cap is not None:
                cap.release()
                print("Recursos del stream liberados")
        except Exception as cleanup_error:
            print(f"Error al liberar recursos: {cleanup_error}")


# Dibujamos recorrido de una persona en un canvas liso
async def dibujar_recorrido(tracker, persona, input_path: str, output_path: str = f"{OUTPUT_DIR}/recorrido.png"):
    """
    Dibuja el recorrido de una persona (línea azul) sobre fondo gris estático.
    Solo lo hace una vez, tomando el tamaño del primer frame del video original.
    """
    cap = cv2.VideoCapture(input_path)
    # Nombre y ubicacion final del archivo
    file_name = f"recorrido_{persona.id_persona}.png"
    output_path = f"{OUTPUT_DIR}/{file_name}"

    if not cap.isOpened():
        print(f"[ERROR] No se pudo abrir el video: {input_path}")
        return

    ret, frame = cap.read()
    cap.release()  # No necesitamos más el video después del primer frame

    if not ret:
        print("[ERROR] No se pudo leer el primer frame del video.")
        return

    alto, ancho = frame.shape[:2]

    # Dibujar la trayectoria sobre el canvas con el tamaño del video original
    img = tracker.draw_person_trajectory(persona, canvas_size=(alto, ancho))

    # Guardar la imagen resultante
    cv2.imwrite(output_path, img)
    return file_name


# Procesa los grupos y los dibuja en el video input, y lo saca en el output
async def procesar_grupos(tracker, input_path: str, output_path: str):
    """
    Procesa los grupos y los dibuja en el video input (que ya tiene personas), 
    y lo saca en el output
    """
    pool = tracker.get_pool_personas()
    tracker_groups = TrackerGroup(pool)

    # Crear grupos y añadirlos al tracker
    num_groups = tracker_groups.create_and_add_groups()
    print(f"[BACKEND] Grupos creados: {num_groups}")

    # Dibujar los grupos en el video
    groups = pool.get_groups()
    if num_groups > 0:
        dibujar_grupos(groups, input_path, output_path)
    else:
        # Si no hay grupos, simplemente copiar el archivo de entrada al de salida
        import shutil
        shutil.copy2(input_path, output_path)
        print(
            f"[BACKEND] No hay grupos, copiando video original a: {output_path}")
