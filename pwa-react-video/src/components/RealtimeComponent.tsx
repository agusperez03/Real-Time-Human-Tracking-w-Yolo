import React, { useState, useRef, useEffect } from "react";
import VideoProcessingService from "../services/VideoProcessingService";
import { TrackingSettings } from "./TrackingSettingsModal";
import TrackingSettingsModal from "./TrackingSettingsModal";

interface RealtimeComponentProps {
  youtubeUrl: string;
}

const RealtimeComponent: React.FC<RealtimeComponentProps> = ({
  youtubeUrl,
}) => {
  // Estados
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [status, setStatus] = useState<string>("Procesando video de YouTube");
  const [showTrackingSettings, setShowTrackingSettings] =
    useState<boolean>(false);
  const [youtubeInputUrl, setYoutubeInputUrl] = useState<string>("");
  const [isYoutubeUrlValid, setIsYoutubeUrlValid] = useState(false);
  // Referencias
  const videoRef = useRef<HTMLVideoElement>(null);
  const displayCanvasRef = useRef<HTMLCanvasElement>(null);
  const videoProcessingServiceRef = useRef<VideoProcessingService | null>(null);
  // Función para procesar video de YouTube
  const processYoutubeVideo = (
    service: VideoProcessingService,
    url: string
  ) => {
    setIsLoading(true);
    setStatus("Procesando video de YouTube...");

    service
      .startYoutubeProcessing(url)
      .then((ok) => {
        if (!ok) {
          setStatus("No se pudo iniciar el procesamiento.");
          setError(
            "No se pudo procesar el video de YouTube. Verifica que el URL sea válido y corresponda a un stream."
          );
          setIsLoading(false);
        } else {
          console.log("Procesamiento de YouTube iniciado correctamente");
          // No configuramos isLoading como false aquí, esperamos a recibir frames
        }
      })
      .catch((err) => {
        console.error("Error al procesar el video de YouTube:", err);
        setError(
          "No se pudo procesar el video de YouTube. Verifica que el URL corresponda a un stream."
        );
        setIsLoading(false);
      });
  };

  // Inicializar el servicio de procesamiento de video
  useEffect(() => {
    videoProcessingServiceRef.current = new VideoProcessingService();
    const service = videoProcessingServiceRef.current;

    // Configurar los event listeners
    service.on("connected", () => {
      console.log("WebSocket conectado, preparando para procesar YouTube");
      setIsConnected(true);
      setError(null);

      // Una vez conectado al WebSocket, si hay una URL de YouTube, iniciar su procesamiento
      if (youtubeUrl) {
        processYoutubeVideo(service, youtubeUrl);
      }
    });

    service.on("disconnected", () => {
      setIsConnected(false);
      setIsProcessing(false);
      setStatus("Desconectado del servidor");
    });

    service.on("processingStarted", () => {
      setIsProcessing(true);
      setStatus("Procesando video");
    });

    service.on("processingStopped", () => {
      setIsProcessing(false);
      setStatus("Procesamiento detenido");
    });

    service.on("youtubeProcessingStarted", () => {
      console.log("Evento youtubeProcessingStarted recibido");
      setIsProcessing(true);
      setStatus("Procesando video de YouTube");
      setIsLoading(false);
    });

    service.on("frameProcessed", () => {
      // Cada vez que se procesa un frame, confirmar que estamos procesando
      setIsProcessing(true);
      setIsLoading(false);
    });

    service.on("error", (e: Event) => {
      const customEvent = e as CustomEvent;
      console.error("Error en VideoProcessingService:", customEvent.detail);
      setError(customEvent.detail);
      setIsLoading(false);
    });
    // Conectar al servidor WebSocket al iniciar
    console.log("Iniciando conexión WebSocket...");
    setIsLoading(true);
    setStatus("Conectando al servidor...");

    service
      .connect()
      .then(() => {
        console.log("Conexión WebSocket establecida correctamente");
        // La URL de YouTube se procesará en el evento 'connected'
      })
      .catch((err) => {
        console.error("Failed to connect:", err);
        setError(
          "No se pudo conectar al servidor. Intente nuevamente más tarde."
        );
        setIsLoading(false);
      });
    // Cleanup al desmontar el componente
    return () => {
      if (service) {
        service.disconnect();
      }
    };
  }, [youtubeUrl]);

  // Efecto para manejar la configuración del canvas
  useEffect(() => {
    // Asegúrate de que el servicio esté disponible
    if (videoProcessingServiceRef.current && displayCanvasRef.current) {
      console.log("Configurando elemento de video y canvas en el servicio");

      // Para YouTube (viene directo por WebSocket), configuramos un video dummy
      const dummyVideo = document.createElement("video");
      dummyVideo.width = 1280;
      dummyVideo.height = 720;

      // Establecer atributos para mejorar compatibilidad
      dummyVideo.setAttribute("playsinline", "true");
      dummyVideo.setAttribute("webkit-playsinline", "true");
      dummyVideo.muted = true;

      videoProcessingServiceRef.current.setVideoElement(dummyVideo);

      // Configurar el canvas de referencia de React como el canvas de visualización
      const displayCanvas = displayCanvasRef.current;
      if (displayCanvas) {
        // Configurar dimensiones fijas del contenedor (16:9)
        const CONTAINER_WIDTH = 1280;
        const CONTAINER_HEIGHT = 720;

        displayCanvas.width = CONTAINER_WIDTH;
        displayCanvas.height = CONTAINER_HEIGHT;
        displayCanvas.style.width = "100%";
        displayCanvas.style.height = "auto";
        displayCanvas.style.maxWidth = `${CONTAINER_WIDTH}px`;
        displayCanvas.style.aspectRatio = "16/9"; // Forzar relación de aspecto 16:9
        displayCanvas.style.backgroundColor = "#000";
        displayCanvas.style.objectFit = "contain"; // Asegurar que el contenido se ajuste sin distorsión

        // Establecer este canvas como el canvas de visualización del servicio
        videoProcessingServiceRef.current.setDisplayCanvas(displayCanvas);

        console.log(
          "Canvas configurado correctamente con contenedor fijo 16:9:",
          displayCanvas
        );
      } else {
        console.error("No se pudo configurar el canvas para mostrar el stream");
      }
    }
  }, []);

  //Detener el análisis del video
  const stopAnalysis = () => {
    if (videoProcessingServiceRef.current) {
      videoProcessingServiceRef.current.stopProcessing();
    }
  };

  // Refrescar la página para volver atrás
  const handleGoBack = () => {
    window.location.reload();
  };

  // Validar URL de YouTube
  function validateYoutubeUrl(url: string): boolean {
    // Basic regex for YouTube URLs
    return /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/.test(url);
  }

  // Manejar el envío de una nueva URL de YouTube
  const handleYoutubeSubmit = () => {
    if (isYoutubeUrlValid && youtubeInputUrl) {
      console.log(
        "Iniciando procesamiento de nuevo video de YouTube:",
        youtubeInputUrl
      );

      // Detener el procesamiento actual si está en curso
      if (videoProcessingServiceRef.current && isProcessing) {
        console.log("Deteniendo procesamiento actual");
        videoProcessingServiceRef.current.stopProcessing();
      }

      // Limpiar el canvas para mostrar la nueva carga
      if (
        videoProcessingServiceRef.current &&
        videoProcessingServiceRef.current.getDisplayCanvas()
      ) {
        const canvas = videoProcessingServiceRef.current.getDisplayCanvas();
        if (canvas) {
          const context = canvas.getContext("2d");
          if (context) {
            context.clearRect(0, 0, canvas.width, canvas.height);
            context.fillStyle = "#333";
            context.fillRect(0, 0, canvas.width, canvas.height);
            context.font = "16px Arial";
            context.fillStyle = "white";
            context.textAlign = "center";
            context.fillText(
              "Cargando nuevo video...",
              canvas.width / 2,
              canvas.height / 2
            );
          }
        }
      }

      // Reiniciar estados
      setIsLoading(true);
      setError(null);
      setStatus("Preparando nuevo video de YouTube...");

      // Procesar la nueva URL
      if (videoProcessingServiceRef.current) {
        processYoutubeVideo(videoProcessingServiceRef.current, youtubeInputUrl);
        // Limpiar el campo después de enviarlo
        setYoutubeInputUrl("");
        setIsYoutubeUrlValid(false);
      }
    }
  };
  // Función para manejar la configuración del tracking enviada desde el modal
  const handleTrackingSettings = (settings: TrackingSettings) => {
    console.log("Configuración de tracking recibida:", settings);

    // Enviamos la configuración al backend usando el servicio
    if (videoProcessingServiceRef.current) {
      videoProcessingServiceRef.current
        .setParams(settings)
        .then(() => {
          console.log("Configuración enviada exitosamente al backend");

          // Para videos de YouTube, no necesitamos iniciar el procesamiento
          // con startProcessing ya que lo manejamos con startYoutubeProcessing
          if (!youtubeUrl) {
            videoProcessingServiceRef.current?.startProcessing(settings);
          } else {
            // Para YouTube, podríamos reiniciar el procesamiento si es necesario
            if (!isProcessing && videoProcessingServiceRef.current) {
              processYoutubeVideo(
                videoProcessingServiceRef.current,
                youtubeUrl
              );
            }
          }
        })
        .catch((error) => {
          console.error("Error al enviar la configuración al backend:", error);
          setError(
            "Error al enviar la configuración al servidor. Intente nuevamente."
          );
        });
    }
  };

  return (
    <div className="App">
      <nav className="navbar navbar-dark bg-success">
        <div className="container-fluid">
          <span
            className="navbar-brand mb-0 h1"
            onClick={() => window.location.reload()}
            style={{ cursor: "pointer" }} // Esto cambia el cursor a una mano cuando pasas por encima
          >
            Tracker App
          </span>
          <span className="navbar-text text-light">
            Estado:{" "}
            {isLoading
              ? "Procesando video"
              : isProcessing
              ? "Procesando video"
              : "Video seleccionado"}
          </span>
        </div>
      </nav>

      <div className="container-fluid mt-3">
        <div className="row justify-content-center">
          {/* Left side - Video player and canvas */}
          <div className="col-md-7">
            <div className="card mb-3">
              <div className="card-body p-0">
                {" "}
                {/* Canvas para mostrar los frames procesados */}
                <div className="processed-video-container">
                  <canvas
                    ref={displayCanvasRef}
                    className="w-100 h-100"
                  ></canvas>
                </div>
                {/* Loading Indicator */}
                {isLoading && (
                  <div className="loading-overlay d-flex justify-content-center align-items-center">
                    <div className="spinner-border text-primary" role="status">
                      <span className="visually-hidden">
                        Processing video...
                      </span>
                    </div>
                    <p className="ms-2 mb-0">Procesando video...</p>
                  </div>
                )}
              </div>

              {!isProcessing && (
                <div className="card-footer d-flex justify-content-between">
                  <div className="d-flex">
                    <div className="p-1 mr-auto">
                      <button
                        className="btn btn-warning"
                        onClick={handleGoBack}
                      >
                        Volver atrás
                      </button>
                    </div>
                  </div>
                  <div className="mr-auto p-1">
                    <button
                      className="btn btn-info"
                      onClick={() => setShowTrackingSettings(true)}
                    >
                      Tracking de video
                    </button>
                  </div>
                </div>
              )}
            </div>
            {isProcessing && (
              <div className="card-footer d-flex justify-content-between">
                <div className="d-flex">
                  <div className="p-1 mr-auto">
                    <button className="btn btn-warning" onClick={handleGoBack}>
                      Volver atrás
                    </button>
                  </div>
                </div>
                <div className="mr-auto p-1">
                  <button className="btn btn-danger" onClick={stopAnalysis}>
                    Pausar Procesamiento
                  </button>
                </div>
              </div>
            )}

            {/* YouTube URL Input */}
            <div
              className="position-relative d-inline-block m-4"
              style={{ width: "100%" }}
            >
              {/* Título */}
              <label className="form-label mb-2" style={{ fontWeight: "bold" }}>
                Cargar otro video
              </label>
              {/* Caja de texto */}{" "}
              <input
                type="text"
                className="form-control youtube-input"
                placeholder="Insertar URL de video de YouTube"
                value={youtubeInputUrl}
                onChange={(e) => {
                  const value = e.target.value;
                  setYoutubeInputUrl(value);
                  setIsYoutubeUrlValid(validateYoutubeUrl(value));
                }}
                style={{
                  paddingRight: "40px", // Espacio para el botón
                }}
              />
              {/* Botón dentro de la caja */}{" "}
              <button
                className={`btn ${
                  isYoutubeUrlValid ? "btn-success" : "btn-secondary"
                } confirmation-btn`}
                disabled={!isYoutubeUrlValid}
                onClick={handleYoutubeSubmit}
                style={{
                  position: "absolute",
                  top: "50%",
                  right: "10px", // Separación del borde
                  transform: "translateY(-7%)",
                  padding: "5px 10px",
                  cursor: isYoutubeUrlValid ? "pointer" : "not-allowed",
                }}
              >
                ✔
              </button>
            </div>

            {/* Error Message */}
            {error && (
              <div className="alert alert-danger mt-3">Error: {error}</div>
            )}
          </div>
        </div>
      </div>

      {/* Modal de configuración de tracking */}
      <TrackingSettingsModal
        show={showTrackingSettings}
        onClose={() => setShowTrackingSettings(false)}
        onSubmit={handleTrackingSettings}
        isConnected={isConnected}
        camera={false}
      />
    </div>
  );
};

export default RealtimeComponent;
