# Real-Time Human Tracking con YOLOv8

Este proyecto permite realizar **detección de personas en videos en tiempo real** utilizando [YOLOv8](https://github.com/ultralytics/ultralytics). Se compone de un backend que recibe un video, lo procesa y devuelve el archivo con las detecciones aplicadas.

## Características

- 📦 **Subida de videos** vía API REST (`/upload/`)
- 🎯 **Procesamiento automático** usando YOLOv8
- 📼 **Reproducción del video procesado** en el navegador (`/video/{filename}`)
- 📑 **Documentación interactiva** con Swagger y ReDoc
- 🔁 Preparado para ejecución local con `uvicorn`

## Estructura del proyecto

```css
real-time-human-tracking/
├── backend/              ← Backend en FastAPI
│   ├── inputs/           ← Videos a procesar (se eliminan una vez procesados)
│   ├── outputs/          ← Videos procesados
│   ├── venv/             ← Entorno virtual para librerias
│   ├── estadisticas.py   ← Modulo de métricas
│   ├── main.py           ← Aplicación principal
│   ├── procesamiento.py  ← Módulo de procesamiento de video
│   ├── requirements.txt  ← Dependencias
│   ├── yolov8n.pt        ← Modelo YOLOv8 (descargado al ejecutar backend)
│   └── README.md         ← Instrucciones específicas del backend
├── pwa-react-video/	  ← Frontend con React
└── README.md             ← (Este archivo)

```

## Cómo empezar

1. Ir al directorio del backend:

   ```bash
   cd backend
   ```

2. Seguir las instrucciones del [README del backend](./backend/README.md) para instalar dependencias y ejecutar el servidor.

## Documentación de la API

Una vez ejecutado el backend, accedé a la documentación:

- 📘 **Swagger UI** : [http://127.0.0.1:8000/docs]()
- 📗 **ReDoc** : [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

> \***\*⚠️** Ojo que también podes probar los endpoints desde la documentación de [Swagger](http://127.0.0.1:8000/docs), no te olvides ;))) **⚠️\*\***
