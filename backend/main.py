import procesamiento
from pydantic import BaseModel
from typing import List, Optional, Tuple
from metricas import tracker_personas
from metricas.FrameData import FrameData
from fastapi import FastAPI, Query, UploadFile, File, HTTPException, Path, WebSocket, WebSocketDisconnect, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi import Body
from pydantic import BaseModel
from ultralytics import YOLO
from uuid import uuid4
import numpy as np
import cv2
import os
import json
import yt_dlp
import asyncio
import time
import gc

# --- Configuraciones ---
INPUT_DIR = "inputs"
OUTPUT_DIR = "outputs"
MAX_UPLOAD_SIZE = 200 * 1024 * 1024  # 200 MB
os.makedirs(INPUT_DIR, exist_ok=True)
os.makedirs(OUTPUT_DIR, exist_ok=True)

app = FastAPI(
    title="VideoTrack Backend",
    description="Sube un video, lo procesa con YOLOv8 y devuelve la URL para reproducirlo.",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    # TODO En producción, restringir a la URL de tu frontend allow_origins=["localhost:3000"] por ejeeemplo, no se cual es
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Cargamos el modelo una sola vez
model = YOLO('yolov8n.pt')

# Monta solo la carpeta de outputs para servir los videos
app.mount("/outputs", StaticFiles(directory=OUTPUT_DIR), name="outputs")

# Inicializamos el tracker de personas
tracker = tracker_personas.TrackerPersonas(confidence_threshold=0.7)


class ProcessParams(BaseModel):
    process_quality: str
    procesar_grupos: bool


class YoutubeUrlRequest(BaseModel):
    url: str


class PersonaOut(BaseModel):
    id_persona: int
    frames: dict[float, FrameData]


class ProcessResponse(BaseModel):
    video_url: str
    personas: List[PersonaOut]


class MetricaOut(BaseModel):
    uri_trayectoria: str  # URL de una imagen o video de la trayectoria reconstruida


@app.websocket("/ws/realtime")
# Endpoint para subir videos (WebSocket) | TIEMPO REAL
async def realtime_tracking(websocket: WebSocket):
    await websocket.accept()
    try:
        # Esperar a recibir mensajes continuamente
        await procesamiento.procesar_video_realtime(model, websocket)
    except WebSocketDisconnect:
        print("Cliente desconectado")
    except Exception as e:
        print(f"Error en WebSocket: {e}")
        import traceback
        traceback.print_exc()


@app.websocket("/ws/realtime/youtube")
# Endpoint para subir videos de YouTube (WebSocket) | TIEMPO REAL
async def realtime_tracking_youtube(websocket: WebSocket):
    youtube_url = None
    task = None
    await websocket.accept()
    try:
        # Esperar a recibir mensajes continuamente
        # Intentar recibir un mensaje de texto (posiblemente una URL de YouTube)
        while True:
            data = await websocket.receive_json()
            # Si es una URL de YouTube, procesarla
            if data.get('type') == 'youtube_url':
                youtube_url = data.get('url')
                if youtube_url:
                    if ((task) and (not task.done())):
                        task.cancel()

                    print(
                        f"Iniciando procesamiento de YouTube URL: {youtube_url}")
                    task = asyncio.create_task(
                        procesamiento.procesar_stream_youtube(model, websocket, youtube_url))

                    youtube_stream_url = None

                else:
                    print("Error: URL de YouTube no proporcionada")
                    await websocket.send_json({"error": "URL de YouTube no proporcionada"})
            elif data.get('type') == 'stop_processing':
                if ((task) and (not task.done())):
                    task.cancel()
                    await websocket.send_text(json.dumps({"type": "status", "message": "Procesamiento pausado"}))

    except WebSocketDisconnect:
        print("Cliente desconectado")
        if ((task) and (not task.done())):
            task.cancel()
        youtube_stream_url = None
        print("Cliente desconectado")
    except Exception as e:
        print(f"Error en WebSocket: {e}")
        if ((task) and (not task.done())):
            task.cancel()
        import traceback
        traceback.print_exc()


@app.post(  # Endpoint para subir videos (REST)
    "/upload/",
    response_model=ProcessResponse,
    summary="Sube y procesa un video",
    responses={
        400: {"description": "Archivo no válido"},
        413: {"description": "Archivo demasiado grande"},
        500: {"description": "Error interno al procesar el video"}
    }
)
async def upload_file(file: UploadFile = File(...)):
    # Validar que sea un video
    if not file.content_type.startswith("video/"):
        raise HTTPException(
            status_code=400, detail="Solo se aceptan archivos de video")    # Generar nombres únicos
    # VARIABLES GLOBALES
    global input_filename
    input_filename = file.filename
    global input_path
    input_path = os.path.join(INPUT_DIR, input_filename)
    global output_path
    output_path = os.path.join(
        OUTPUT_DIR, input_filename.replace('.mp4', '.webm'))

    # Guardar input
    with open(input_path, "wb") as f:
        content = await file.read()
        f.write(content)    # Validar tamaño
    if os.path.getsize(input_path) > MAX_UPLOAD_SIZE:
        os.remove(input_path)
        raise HTTPException(status_code=413, detail="Archivo demasiado grande")

    try:
        global personas_detectadas
        await procesamiento.procesar_video_estatico(tracker,
                                                    model, input_path, output_path)
        personas_detectadas = tracker.get_all_entities()
        # Convertimos a webm para el output

        url = output_path
        personas_out = []

        if (procesamiento.PROCESAR_GRUPOS):  # Retornamos toda la informacion de todas las personas/grupos
            for p in personas_detectadas:
                retorno_persona = PersonaOut(
                    id_persona=int(p.get_id()),
                    frames=p.get_frames()
                )
                personas_out.append(retorno_persona)

        else:
            for p in personas_detectadas:
                if (int(p.get_id()) > 1000):
                    break
                retorno_persona = PersonaOut(
                    id_persona=int(p.get_id()),
                    frames=p.get_frames()
                )
                personas_out.append(retorno_persona)
    except Exception as e:
        # Limpieza y error
        safe_remove_file(input_path)

        # Print detailed error for debugging
        print(f"Error processing video: {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500, detail=f"Error al procesar el video: {e}")

    return ProcessResponse(
        video_url=url,
        personas=personas_out
    )


@app.post(  # Endpoint para actualizar los parametros parametros (REST)
    "/upload_params/",
    summary="Sube los parametros de procesamiento",
    responses={
        400: {"description": "Valor inválido para la resolucion"},
        200: {"description": "Resolución actualizada"}
    }
)
async def set_quality(data: ProcessParams):
    resolution = procesamiento.set_resolution(data.process_quality)
    grupos = procesamiento.set_grupos(data.procesar_grupos)
    if resolution is None:
        raise HTTPException(
            status_code=400, detail="Valor inválido para process_quality")
    if grupos is None:
        raise HTTPException(
            status_code=400, detail="Valor inválido para procesar_grupos")
    return JSONResponse(
        status_code=200,
        content={
            "message": f"Resolución actualizada: {resolution}\nProcesamiento de grupos: {grupos}",
            "selected": resolution
        }
    )


@app.post(  # Endpoint para recibir el URL de Youtube (REST)
    "/process_youtube_stream/",
    summary="Valida y prepara una URL de video de YouTube para procesamiento",
    responses={
        400: {"description": "URL inválido o no accesible"},
        200: {"description": "URL de YouTube validada correctamente"}
    }
)
async def process_youtube_stream(data: YoutubeUrlRequest, background_tasks: BackgroundTasks):
    # 1. Validar que la URL es accesible con yt_dlp
    try:
        # Configuramos opciones más robustas para yt_dlp
        ydl_opts = {
            'quiet': True,
            'no_warnings': True,
            'no_playlist': True,
            'skip_download': True,  # Solo queremos verificar, no descargar
            # Importante: Configuramos http para evitar problemas de conexión
            'http_headers': {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            },
        }

        print(f"Validando URL de YouTube: {data.url}")

        # Primero, intentamos extraer la información básica (más rápido)
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            # process=False obtiene solo información básica
            info_dict = ydl.extract_info(
                data.url, download=False, process=False)

            # Si es una playlist, tomamos solo el primer video
            if info_dict.get('_type') == 'playlist':
                print("La URL es una playlist, tomando el primer video")
                info_dict = info_dict['entries'][0]

            video_id = info_dict.get('id', 'unknown')

        # Ahora obtenemos información completa
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(data.url, download=False)

            # Si es una playlist, tomamos el primer video
            if info.get('_type') == 'playlist':
                info = info['entries'][0]

            video_title = info.get('title', 'Video sin título')
            video_id = info.get('id', 'unknown')
            thumbnail = info.get('thumbnail')
            duration = info.get('duration')  # Duración en segundos

            # Registramos si es un stream en vivo o no (solo para información)
            is_live = info.get('is_live', False)
            stream_status = "stream en vivo" if is_live else "video normal"

            print(
                f"URL de YouTube validada: '{video_title}' ({video_id}) - {stream_status}")

            # Información adicional para depuración
            if duration:
                minutes = int(duration // 60)
                seconds = int(duration % 60)
                print(f"Duración: {minutes}m {seconds}s")

    except Exception as e:
        print(f"Error al validar URL de YouTube: {e}")
        error_message = str(e)

        # Mensajes más informativos para errores comunes
        if "Private video" in error_message:
            error_message = "El video es privado y no se puede acceder a él"
        elif "This video is unavailable" in error_message:
            error_message = "El video no está disponible (puede haber sido eliminado o restringido)"
        elif "Copyright" in error_message or "blocked" in error_message:
            error_message = "El video tiene restricciones de derechos de autor"
        elif "Sign in" in error_message:
            error_message = "El video requiere iniciar sesión para ser visto"

        raise HTTPException(
            status_code=400, detail=f"No se pudo validar la URL de YouTube: {error_message}")

    # 2. Para el endpoint REST, no podemos usar el procesamiento en tiempo real
    # porque no tenemos un WebSocket. En su lugar, validamos la URL para
    # que el cliente la use cuando se conecte por WebSocket.
    return {
        "ok": True,
        "message": "URL validada correctamente. Conecte por WebSocket para procesar.",
        "title": video_title,
        "videoId": video_id,
        "isLive": is_live,
        "thumbnail": thumbnail if 'thumbnail' in locals() else None,
        "duration": duration if 'duration' in locals() and not is_live else None
    }


@app.get(  # Endpoint para obtener las metricas de una sola persona
    "/personas/{id}/metricas",
    response_model=MetricaOut,
    summary="Obtiene las métricas de una persona por su ID",
    responses={
        200: {"description": "Métricas obtenidas correctamente"},
        404: {"description": "ID de persona no encontrado"}
    }
)
async def get_persona_metrics(
    id: int = Path(..., description="ID de la persona a consultar"),
):
    p = tracker.get_persona_by_id(id)
    retorno_persona = PersonaOut(
        id_persona=int(p.get_id()),
        frames=p.get_frames()
    )
    # Aca tendriamos que tener un metodo que nos devuelva todas las metricas de esa persona(despues seran muchas quizas)

    recorrido_filename = await procesamiento.dibujar_recorrido(tracker, p, input_path)
    metricas = MetricaOut(
        uri_trayectoria=f"/resource/{recorrido_filename}",
    )
    # metodo_metricas(p, input_path)
    return metricas


@app.get(  # Endpoint para obtener recursos de la carpeta /outputs
    "/resource/{filename}",
    summary="Obtiene un recurso de salida (video o imagen)",
    response_class=FileResponse,
    responses={
        200: {"description": "Recurso encontrado y devuelto"},
        404: {"description": "El recurso no fue encontrado"},
    }
)
async def get_output_resource(filename: str = Path(..., description="Nombre del archivo de salida (con extensión)")):
    """
    Endpoint para obtener un recurso específico (video, imagen, etc.) por nombre.
    Busca el archivo en la carpeta de salida y lo devuelve si existe.
    """
    file_path = os.path.join(OUTPUT_DIR, filename)

    if not os.path.exists(file_path):
        raise HTTPException(status_code=404, detail="Recurso no encontrado")

    # Inferir tipo MIME (opcional pero útil)
    media_type = "application/octet-stream"
    if filename.endswith(".webm"):
        media_type = "video/webm"
    elif filename.endswith(".mp4"):
        media_type = "video/mp4"
    elif filename.endswith((".png", ".jpg", ".jpeg")):
        media_type = f"image/{filename.split('.')[-1]}"

    return FileResponse(path=file_path, media_type=media_type)


@app.get(
    "/personas/",
    response_model=List[PersonaOut],
    summary="Obtiene las personas/grupos detectados",
    responses={
        200: {"description": "Lista de personas detectadas"},
        404: {"description": "No se han detectado personas"}
    }
)
async def get_personas(
    id: Optional[List[str]] = Query(
        None, description="Lista de IDs de personas a filtrar")
):
    """
    Endpoint para obtener todas las personas detectadas en el video procesado.
    Retorna una lista de objetos PersonaOut con la información de cada persona.
    """
    if not personas_detectadas:
        raise HTTPException(
            status_code=404, detail="No se han detectado personas")

    personas_out = []
    for p in personas_detectadas:
        if p.id_persona in id:
            retorno_persona = PersonaOut(
                id_persona=int(p.get_id()),
                frames=p.get_frames()
            )
            personas_out.append(retorno_persona)

    return personas_out


@app.get(  # Endpoint para procesar los grupos y devolverlos dibujados
    "/procesar_grupos",
    response_model=ProcessResponse,
    summary="Procesa los grupos de personas detectadas y retorna un video y los grupos detectados (tambien las personas, las retorna asi tenemos todo en el mismo lugar)",
    responses={
        200: {"description": "Grupos procesados correctamente"},
        404: {"description": "No se han detectado personas"},
        500: {"description": "Error interno al procesar grupos"}
    }
)
async def procesar_grupos():
    """
    Procesa los grupos de personas detectadas y devuelve un video con los grupos dibujados.
    Retorna la URL del video procesado y una lista de objetos PersonaOut con la información de cada grupo.
    """
    global output_path, personas_detectadas

    if not personas_detectadas:
        raise HTTPException(
            status_code=404, detail="No se han detectado personas")

    # Verificar que existe el video de entrada (output de upload)
    if not output_path or not os.path.exists(output_path):
        raise HTTPException(
            status_code=404, detail="Video de entrada no encontrado")

    # Crear path de salida concatenando "_groups" antes de la extensión
    name_without_ext, ext = os.path.splitext(output_path)
    groups_output_path = f"{name_without_ext}_groups{ext}"

    try:
        # Procesar los grupos (input_path = output_path del upload, output_path = nuevo archivo con grupos)
        await procesamiento.procesar_grupos(tracker, output_path, groups_output_path)

        # Verificar que el archivo se creó correctamente
        if not os.path.exists(groups_output_path) or os.path.getsize(groups_output_path) == 0:
            raise HTTPException(
                status_code=500, detail="Error al generar el video con grupos")

        entidades_out = []
        entidades = tracker.get_all_entities()

        for e in entidades:
            retorno_entidad = PersonaOut(
                id_persona=int(e.get_id()),
                frames=e.get_frames()
            )
            entidades_out.append(retorno_entidad)

        return ProcessResponse(
            video_url=groups_output_path,
            personas=entidades_out
        )

    except Exception as e:
        # Limpiar archivo parcial si existe
        if os.path.exists(groups_output_path):
            os.remove(groups_output_path)

        print(f"Error processing groups: {e}")
        import traceback
        traceback.print_exc()

        raise HTTPException(
            status_code=500, detail=f"Error al procesar grupos: {e}")


def safe_remove_file(file_path: str, max_attempts: int = 5, delay: float = 0.5):
    """
    Intenta eliminar un archivo de forma segura, reintentando si está en uso.
    """
    for attempt in range(max_attempts):
        try:
            if os.path.exists(file_path):
                gc.collect()  # Forzar garbage collection
                os.remove(file_path)
                print(f"Archivo eliminado: {file_path}")
                return True
        except PermissionError:
            if attempt < max_attempts - 1:
                print(
                    f"Archivo en uso, reintentando en {delay}s... (intento {attempt + 1}/{max_attempts})")
                time.sleep(delay)
            else:
                print(
                    f"No se pudo eliminar {file_path} después de {max_attempts} intentos")
                return False
    return False
