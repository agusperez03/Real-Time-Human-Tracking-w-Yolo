import React, { useState, useEffect, useRef } from "react";
import VideoUpload from "./components/VideoUpload";
import VideoProcessingService from "./services/VideoProcessingService";
import TrackingSettingsModal, {
  TrackingSettings,
} from "./components/TrackingSettingsModal";
import "./App.css";
import RealtimeComponent from "./components/RealtimeComponent.tsx";
import MetricasComponent from "./components/MetricasComponent";
import { Persona } from "./interfaces/persona.ts";

function App() {
  const [processedPersonas, setProcessedPersonas] = useState<Persona[] | null>(
    null
  );
  const [processedVideoUrl, setProcessedVideoUrl] = useState<string | null>(
    null
  );
  const [originalVideoFile, setOriginalVideoFile] = useState<File | null>(null); // CAMBIO: File en lugar de URL

  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedVideoUrl, setSelectedVideoUrl] = useState<string | null>(null);
  const [isProcessing, setIsProcessing] = useState<boolean>(false);
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const [status, setStatus] = useState<string>("Esperando video");
  const [usingCamera, setUsingCamera] = useState<boolean>(false);
  const [availableCameras, setAvailableCameras] = useState<MediaDeviceInfo[]>(
    []
  );
  const [selectedCameraId, setSelectedCameraId] = useState<string>("");
  const [showRealtimeComponent, setShowRealtimeComponent] = useState(false);
  const [showTrackingSettings, setShowTrackingSettings] =
    useState<boolean>(false);
  const [showCameraSelector, setShowCameraSelector] = useState<boolean>(false); // Nuevo estado para mostrar selector de cámara
  const [showCameraDropdown, setShowCameraDropdown] = useState<boolean>(false); // Estado para dropdown personalizado

  // Referencias
  const fileInputRef = useRef<HTMLInputElement>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const displayCanvasRef = useRef<HTMLCanvasElement>(null);
  const videoProcessingServiceRef = useRef<VideoProcessingService | null>(null);
  const cameraStreamRef = useRef<MediaStream | null>(null);
  const originalFileRef = useRef<File | null>(null);

  // Inicializar el servicio de procesamiento de video
  useEffect(() => {
    videoProcessingServiceRef.current = new VideoProcessingService();
    const service = videoProcessingServiceRef.current;
    // Configurar los event listeners
    service.on("connected", () => {
      setIsConnected(true);
      setError(null);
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

    service.on("processingCompleted", () => {
      setIsProcessing(false);
      setStatus("Video procesado exitosamente");
      setIsLoading(false);
    });

    service.on("processingError", () => {
      setIsProcessing(false);
      setStatus("Error en el procesamiento");
      setIsLoading(false);
    });

    // Conectar al servidor WebSocket al iniciar
    service.connect().catch((err) => {
      console.error("Failed to connect:", err);
      setError(
        "No se pudo conectar al servidor. Intente nuevamente más tarde."
      );
    });

    // Cleanup al desmontar el componente
    return () => {
      if (service) {
        service.disconnect();
      }
      if (selectedVideoUrl) {
        URL.revokeObjectURL(selectedVideoUrl);
      }
      stopCameraStream();
    };
  }, []);

  // Efecto para manejar la configuración del canvas cuando cambia el video
  useEffect(() => {
    // Asegúrate de que el video y el servicio estén disponibles
    if (videoRef.current && videoProcessingServiceRef.current) {
      console.log("Configurando elemento de video en el servicio");
      videoProcessingServiceRef.current.setVideoElement(videoRef.current);

      // Obtener el canvas de visualización y agregarlo al DOM
      const displayCanvas =
        videoProcessingServiceRef.current.getDisplayCanvas();
      if (displayCanvas && displayCanvasRef.current?.parentNode) {
        // Importante: mantener la referencia al canvas actualizada
        // para que React no pierda la referencia
        displayCanvasRef.current.parentNode.replaceChild(
          displayCanvas,
          displayCanvasRef.current
        );
        displayCanvasRef.current = displayCanvas;

        // Aseguramos que el canvas tenga las dimensiones correctas
        if (videoRef.current.videoWidth > 0) {
          displayCanvas.width = videoRef.current.videoWidth;
          displayCanvas.height = videoRef.current.videoHeight;
        } else {
          // Dimensiones por defecto si el video aún no está cargado
          displayCanvas.width = 640;
          displayCanvas.height = 480;
        }
      }
    }
  }, [selectedVideoUrl, usingCamera]);

  useEffect(() => {
    if (videoRef.current && cameraStreamRef.current) {
      videoRef.current.srcObject = cameraStreamRef.current;
      videoRef.current.muted = true;
      videoRef.current.play();
    }
  }, [videoRef.current, cameraStreamRef.current]);

  // Efecto para inicializar la lista de cámaras al cargar la aplicación
  useEffect(() => {
    getAvailableCameras();
  }, []);

  // Efecto para cerrar el dropdown al hacer clic fuera
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (showCameraDropdown) {
        const target = event.target as Element;
        if (!target.closest(".dropdown")) {
          setShowCameraDropdown(false);
        }
      }
    };

    document.addEventListener("mousedown", handleClickOutside);
    return () => {
      document.removeEventListener("mousedown", handleClickOutside);
    };
  }, [showCameraDropdown]);

  // Limpiar URLs al desmontar o cambiar video
  useEffect(() => {
    return () => {
      if (selectedVideoUrl) {
        URL.revokeObjectURL(selectedVideoUrl);
      }
    };
  }, [selectedVideoUrl]);

  const openFileSelector = () => {
    if (fileInputRef.current) {
      fileInputRef.current.click();
    }
  };

  // Manejar el cambio de archivo desde el botón "Cargar otro video"
  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    if (e.target.files && e.target.files.length > 0) {
      const file = e.target.files[0];
      if (file.type.startsWith("video/")) {
        if (selectedVideoUrl) {
          URL.revokeObjectURL(selectedVideoUrl);
        }
        if (usingCamera) {
          stopCameraStream();
        }

        // Guardar el archivo original para envío posterior
        originalFileRef.current = file;
        setOriginalVideoFile(file); // NUEVO: Guardar en estado

        originalFileRef.current = file;
        const url = URL.createObjectURL(file);
        handleFileSelect(url, file); // Pasar el file también
      } else {
        alert("Por favor seleccione un archivo de video.");
      }
    }
  };

  const clean = () => {
    if (videoProcessingServiceRef.current && isProcessing) {
      videoProcessingServiceRef.current.stopProcessing();
    }
    if (selectedVideoUrl) {
      URL.revokeObjectURL(selectedVideoUrl);
    }
    if (usingCamera) {
      stopCameraStream();
    }
    setProcessedPersonas(null);
    setProcessedVideoUrl(null);
    setOriginalVideoFile(null); // NUEVO: Limpiar el File
    setError(null);
  };

  const handleFileSelect = (url: string | null, file?: File) => {
    console.log("File selected, local URL:", url);
    clean();

    if (file) {
      originalFileRef.current = file;
      setOriginalVideoFile(file); // NUEVO: Guardar el File en el estado
    }

    setSelectedVideoUrl(url);
    setStatus("Video seleccionado");
  };

  const handleYoutubeUrlSelect = (url: string | null) => {
    console.log("File selected, Youtube URL:", url);
    clean();
    setShowTrackingSettings(true);
    setIsLoading(true);
    setSelectedVideoUrl(url);
  };

  const startAnalysis = (settings: TrackingSettings) => {
    if (!videoProcessingServiceRef.current || !videoRef.current) {
      setError("No se puede iniciar el análisis. Servicio no disponible.");
      return;
    }

    if (videoRef.current.readyState < 2) {
      videoRef.current.oncanplay = () => {
        startVideoProcessing(settings);
      };
    } else {
      startVideoProcessing(settings);
    }
  };

  const startVideoProcessing = (settings: TrackingSettings) => {
    if (!isConnected) {
      videoProcessingServiceRef.current
        ?.connect()
        .then(() => {
          const result =
            videoProcessingServiceRef.current?.startProcessing(settings);
          console.log("Resultado de startProcessing:", result);
        })
        .catch((err) => {
          setError("No se pudo conectar al servidor.");
        });
    } else {
      const result =
        videoProcessingServiceRef.current?.startProcessing(settings);
      console.log("Resultado de startProcessing:", result);
    }
  };

  // Detener el análisis del video
  const stopAnalysis = () => {
    if (videoProcessingServiceRef.current) {
      videoProcessingServiceRef.current.stopProcessing();
    }
  };

  // Obtener la lista de cámaras disponibles
  const getAvailableCameras = async () => {
    try {
      // Primero solicitamos permiso para acceder a los dispositivos de video
      const stream = await navigator.mediaDevices.getUserMedia({ video: true });
      // Cerramos el stream temporal inmediatamente
      stream.getTracks().forEach((track) => track.stop());

      // Luego enumeramos los dispositivos disponibles
      const devices = await navigator.mediaDevices.enumerateDevices();
      const videoDevices = devices.filter(
        (device) => device.kind === "videoinput"
      );

      setAvailableCameras(videoDevices);

      // Seleccionar la primera cámara por defecto si hay alguna disponible
      if (videoDevices.length > 0 && !selectedCameraId) {
        setSelectedCameraId(videoDevices[0].deviceId);
      }
    } catch (err) {
      console.error("Error accediendo a los dispositivos multimedia:", err);
      setError(
        "No se pudo acceder a la cámara. Verifica los permisos del navegador."
      );
    }
  };

  // Detener la transmisión de la cámara
  const stopCameraStream = () => {
    if (cameraStreamRef.current) {
      const tracks = cameraStreamRef.current.getTracks();
      tracks.forEach((track) => track.stop());
      cameraStreamRef.current = null;
    }

    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }

    setUsingCamera(false);
    setShowCameraSelector(false);
  };

  const startCameraStream = async (cameraId?: string) => {
    try {
      stopAnalysis();
      stopCameraStream();

      if (videoRef.current) {
        videoRef.current.pause();
      }

      if (selectedVideoUrl) {
        URL.revokeObjectURL(selectedVideoUrl);
        setSelectedVideoUrl(null);
      }

      const deviceId =
        cameraId ||
        selectedCameraId ||
        (availableCameras.length > 0
          ? availableCameras[0].deviceId
          : undefined);

      const constraints: MediaStreamConstraints = {
        video: {
          deviceId: deviceId ? { exact: deviceId } : undefined,
          width: { ideal: 1280 },
          height: { ideal: 720 },
        },
      };

      const stream = await navigator.mediaDevices.getUserMedia(constraints);
      cameraStreamRef.current = stream;

      // Actualizar el ID de la cámara seleccionada
      if (deviceId) {
        setSelectedCameraId(deviceId);
      }

      setUsingCamera(true);
      setStatus("Cámara activada");
      setError(null);
      setShowCameraSelector(false);
    } catch (err) {
      console.error("Error al iniciar la transmisión de la cámara:", err);
      setError("No se pudo acceder a la cámara seleccionada");
      setUsingCamera(false);
    }
  };

  // Cambiar entre modo cámara y modo archivo
  const toggleCameraMode = async () => {
    if (usingCamera) {
      stopCameraStream();
      setStatus("Esperando video");
    } else {
      await getAvailableCameras();
      if (availableCameras.length > 1) {
        setShowCameraSelector(true);
      } else {
        await startCameraStream();
      }
    }
  };

  // Manejar el cambio de cámara seleccionada
  const handleCameraChange = async (cameraId: string) => {
    setSelectedCameraId(cameraId);

    // Si ya estamos usando la cámara, cambiamos a la nueva seleccionada
    if (usingCamera) {
      await startCameraStream(cameraId);
    }
  };

  // Función para manejar la configuración del tracking enviada desde el modal
  const handleTrackingSettings = async (settings: TrackingSettings) => {
    console.log("Configuración de tracking recibida:", settings);
    console.log("Calidad de video seleccionada:", settings.processQuality);

    // Enviamos la configuración al backend usando el servicio
    if (videoProcessingServiceRef.current) {
      try {
        await videoProcessingServiceRef.current.setParams(settings);
        console.log("Configuración enviada exitosamente al backend");
      } catch (error) {
        console.error("Error al enviar la configuración al backend:", error);
        setError(
          "Error al enviar la configuración al servidor. Intente nuevamente."
        );
        return;
      }
    }

    // Iniciar el análisis con la configuración seleccionada

    if (selectedVideoUrl && isYoutube(selectedVideoUrl)) {
      setShowRealtimeComponent(true);
    } else if (usingCamera) {
      // Cámara web activa
      console.log("Procesando desde cámara web");
      startAnalysis(settings);
    } else if (originalFileRef.current) {
      // Video cargado localmente
      console.log("Procesando video local");
      setIsLoading(true);

      try {
        const result = await videoProcessingServiceRef.current?.sendVideo(
          settings,
          originalFileRef.current
        );

        if (result) {
          // Extraer la URL del video y las personas del resultado
          setProcessedVideoUrl(result.video_url);
          setProcessedPersonas(result.personas || []);
          setStatus("Video procesado exitosamente");
          console.log("URL: ", result.video_url);
          console.log("Personas detectadas:", result.personas?.length || 0);
        }
      } catch (error) {
        console.error("Error al procesar el video:", error);
        setError(`Error al procesar el video: ${error}`);
        setStatus("Error en el procesamiento");
      } finally {
        setIsLoading(false);
      }
    } else {
      console.log("NADA de NDA");
    }
  };

  // Validar URL de YouTube
  function isYoutube(url: string): boolean {
    return /^(https?:\/\/)?(www\.)?(youtube\.com|youtu\.be)\/.+$/.test(url);
  }

  // Obtener el nombre de la cámara seleccionada
  const getSelectedCameraName = () => {
    const selectedCamera = availableCameras.find(
      (camera) => camera.deviceId === selectedCameraId
    );
    return selectedCamera
      ? selectedCamera.label ||
          `Cámara ${selectedCamera.deviceId.substring(0, 8)}`
      : "Cámara";
  };

  return (
    <div className="App">
      {showRealtimeComponent ? (
        <RealtimeComponent youtubeUrl={selectedVideoUrl ?? ""} />
      ) : !processedPersonas ? (
        <div className="App">
          <nav className="navbar navbar-dark bg-success">
            <div className="container-fluid">
              <span
                className="navbar-brand mb-0 h1"
                onClick={() => window.location.reload()}
                style={{ cursor: "pointer" }}
              >
                Tracker App
              </span>
              <span className="navbar-text text-light">
                Estado:{" "}
                {isLoading
                  ? "Procesando video"
                  : selectedVideoUrl
                  ? "Video seleccionado"
                  : usingCamera
                  ? `Cámara activada (${getSelectedCameraName()})`
                  : "Esperando video"}
              </span>
            </div>
          </nav>

          <div className="container-fluid mt-3">
            <div className="row justify-content-center">
              {/* Left side - Video upload and player */}
              <div className="col-md-7">
                <div className="card mb-3">
                  <div className="card-body p-0">
                    {(selectedVideoUrl || usingCamera) && !isProcessing && (
                      <video
                        ref={videoRef}
                        src={
                          usingCamera
                            ? undefined
                            : selectedVideoUrl ?? undefined
                        }
                        className={
                          usingCamera
                            ? "camera-preview w-100"
                            : "video-preview w-100"
                        }
                        controls={!isProcessing && !usingCamera}
                        autoPlay={usingCamera}
                        playsInline
                        muted
                        style={{ display: isProcessing ? "none" : "block" }}
                      >
                        Your browser does not support the video tag.
                      </video>
                    )}

                    {/* Canvas para mostrar los frames procesados */}
                    {(selectedVideoUrl || usingCamera) && (
                      <div
                        className="processed-video-container"
                        style={{ display: isProcessing ? "block" : "none" }}
                      >
                        <canvas
                          ref={displayCanvasRef}
                          className="w-100 h-100"
                        ></canvas>
                      </div>
                    )}

                    {/* Área de carga de video */}
                    {!selectedVideoUrl &&
                      !usingCamera &&
                      !showCameraSelector && (
                        <div className="video-upload-container">
                          <VideoUpload
                            disabled={isLoading}
                            onFileSelect={handleFileSelect}
                            onYoutubeUrlSelect={handleYoutubeUrlSelect}
                            onCameraSelect={toggleCameraMode}
                          />
                        </div>
                      )}

                    {/* Selector de cámaras */}
                    {showCameraSelector && (
                      <div className="camera-selector-container p-4">
                        <h5 className="text-center mb-4">Seleccionar Cámara</h5>
                        <div className="row">
                          {availableCameras.map((camera, index) => (
                            <div
                              key={camera.deviceId}
                              className="col-md-6 mb-3"
                            >
                              <div
                                className={`camera-option card ${
                                  selectedCameraId === camera.deviceId
                                    ? "border-primary"
                                    : ""
                                }`}
                                style={{ cursor: "pointer" }}
                                onClick={() =>
                                  handleCameraChange(camera.deviceId)
                                }
                              >
                                <div className="card-body text-center">
                                  <div className="camera-icon mb-2">
                                    <i className="fas fa-video fa-2x"></i>
                                  </div>
                                  <h6 className="card-title">
                                    {camera.label || `Cámara ${index + 1}`}
                                  </h6>
                                  <small className="text-muted">
                                    {camera.deviceId.substring(0, 12)}...
                                  </small>
                                </div>
                              </div>
                            </div>
                          ))}
                        </div>
                        <div className="text-center mt-4">
                          <button
                            className="btn btn-primary me-2"
                            onClick={() => startCameraStream()}
                            disabled={!selectedCameraId}
                          >
                            Usar Cámara Seleccionada
                          </button>
                          <button
                            className="btn btn-secondary"
                            onClick={() => setShowCameraSelector(false)}
                          >
                            Cancelar
                          </button>
                        </div>
                      </div>
                    )}

                    {/* Loading Indicator */}
                    {isLoading && (
                      <div className="loading-overlay d-flex justify-content-center align-items-center">
                        <div
                          className="spinner-border text-primary"
                          role="status"
                        >
                          <span className="visually-hidden">
                            Processing video...
                          </span>
                        </div>
                        <p className="ms-2 mb-0">Procesando video...</p>
                      </div>
                    )}
                  </div>

                  {(selectedVideoUrl || usingCamera) && !isProcessing && (
                    <div className="card-footer d-flex justify-content-between">
                      <div className="d-flex">
                        <div className="p-1 mr-auto">
                          {usingCamera ? (
                            <button
                              className="btn btn-danger"
                              onClick={() => {
                                stopCameraStream();
                                setShowCameraSelector(true);
                              }}
                            >
                              Cambiar Cámara ({getSelectedCameraName()})
                            </button>
                          ) : (
                            <button
                              className="btn btn-warning"
                              onClick={toggleCameraMode}
                            >
                              Cámara Local
                            </button>
                          )}
                        </div>
                        <div className="p-1 ml-auto">
                          <button
                            className="btn btn-secondary"
                            onClick={openFileSelector}
                          >
                            Cargar otro video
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

                  {isProcessing && usingCamera && (
                    <div className="card-footer d-flex justify-content-between">
                      <div className="d-flex">
                        <div className="p-1 mr-auto">
                          <button
                            className="btn btn-danger"
                            onClick={() => {
                              stopCameraStream();
                              setShowCameraSelector(true);
                            }}
                          >
                            Cambiar Cámara ({getSelectedCameraName()})
                          </button>
                        </div>
                        <div className="p-1 ml-auto">
                          <button
                            className="btn btn-secondary"
                            onClick={openFileSelector}
                          >
                            Cargar otro video
                          </button>
                        </div>
                      </div>
                      <div className="mr-auto p-1">
                        <button
                          className="btn btn-danger"
                          onClick={stopAnalysis}
                        >
                          Pausar Procesamiento
                        </button>
                      </div>
                    </div>
                  )}
                </div>

                {/* Error Message */}
                <input
                  type="file"
                  ref={fileInputRef}
                  onChange={handleFileChange}
                  accept="video/*"
                  style={{ display: "none" }}
                />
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
            camera={usingCamera}
          />
        </div>
      ) : (
        <MetricasComponent
          listPersons={processedPersonas ?? []}
          videoUrl={processedVideoUrl ?? ""}
          originalVideoFile={originalVideoFile}
        />
      )}
    </div>
  );
}
export default App;
