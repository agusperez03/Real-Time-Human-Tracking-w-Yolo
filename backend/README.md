# 🎥 Backend de Procesamiento de Video con YOLO y FastAPI

Este backend permite subir videos y procesarlos con un modelo YOLO para detectar objetos, tanto en video completo como en tiempo real (streaming por WebSocket).

## 🚀 Tecnologías

- FastAPI
- YOLOv8 (`ultralytics`)
- OpenCV
- WebSocket
- ffmpeg (como dependencia del sistema)

## 📦 Instalación

```bash
# 1. Crear entorno virtual
python3 -m venv venv

# 2. Activar entorno virtual
source venv/bin/activate

# 3. Instalar las dependencias
pip install -r requirements.txt
```

> ⚠️ Asegúrate de tener `ffmpeg` instalado y accesible desde la terminal.

### ▶️ Cómo correr el servidor

```bash
uvicorn main:app --reload
```

## 📁 **Endpoints**

#### `POST /procesar_video (REST)`

Permite subir un video para ser procesado con YOLO.

- **Body:** archivo `.mp4`
- **Response:** ruta al video procesado (`/videos/procesado_<nombre>.mp4`)

#### `GET /video/{video_name} (REST)`

Devuelve un video procesado por nombre.

#### `WebSocket /ws/realtime (WEBSOCKET)`

Procesa imágenes en tiempo real.

- Envia frames como bytes (`image/jpeg`)
- Recibe como respuesta el mismo frame procesado

---

## 🧪 Ejemplo de uso en frontend

```javascript
const ws = new WebSocket("ws://localhost:8000/ws/realtime");

ws.onmessage = (event) => {
  const blob = new Blob([event.data], { type: "image/jpeg" });
  // Mostrar en un canvas o imagen
};

ws.send(frameAsJPEGBytes);
```

**Si da flojera probarlo, hay un [index.html](index.html) de prueba**
