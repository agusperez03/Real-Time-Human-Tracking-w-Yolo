import React, { useState, useEffect, useRef } from "react";
import { metricasService } from "../services/MetricasService";
import "../App.css";
import { Persona } from "../interfaces/persona";

interface MetricasComponentProps {
  listPersons: Persona[]; // Lista de personas detectadas
  videoUrl?: string; // URL del video procesado (opcional)
  originalVideoFile?: File | null; // CAMBIO: Recibir File en lugar de URL
}

const MetricasComponent: React.FC<MetricasComponentProps> = ({
  listPersons,
  videoUrl: initialVideoUrl,
  originalVideoFile, // CAMBIO: Recibir File
}) => {
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [originalVideo, setOriginalVideo] = useState<string | null>();
  const [processVideo, setProcessVideo] = useState<string | null>();
  const [selectedPersonas, setSelectedPersonas] = useState<number[]>([]); //Varias personas
  const [selectedPersona, setSelectedPersona] = useState<number | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [isLoadingVideo, setIsLoadingVideo] = useState(false); // Estado específico para carga de video
  const [isProcessingGroups, setIsProcessingGroups] = useState(false); // Estado para procesamiento de grupos
  const [error, setError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null); // Referencia para el canvas de seguimiento
  const [videoFileName, setVideoFilename] = useState<String | null>(null);
  const [showingOriginal, setShowingOriginal] = useState(false);
  const [videoUrl, setVideoUrl] = useState<string | null>(
    initialVideoUrl || null
  ); // URL del video cargado
  const [trackingColors, setTrackingColors] = useState<{
    [key: number]: string;
  }>({}); // Colores para cada persona rastreada
  const animationFrameRef = useRef<number | null>(null); // Para controlar el loop de animación
  // Historial de posiciones para mostrar líneas persistentes
  const [trackingHistory, setTrackingHistory] = useState<{
    [key: number]: Array<{ x: number; y: number }>;
  }>({});
  const [lastValidBoundingBoxes, setLastValidBoundingBoxes] = useState<{
    [key: number]: any;
  }>({});

  // Array de colores predefinidos para usar en el tracking
  const trackingColorOptions = [
    "#FF0000",
    "#00FF00",
    "#0000FF",
    "#FFFF00",
    "#FF00FF",
    "#00FFFF",
    "#FF8000",
    "#8000FF",
    "#0080FF",
    "#FF0080",
    "#80FF00",
    "#00FF80",
  ];

  // Asignar colores aleatorios a cada persona seleccionada
  const assignTrackingColors = (selectedIds: number[]) => {
    const newColors: { [key: number]: string } = {};
    selectedIds.forEach((id, index) => {
      newColors[id] = trackingColorOptions[index % trackingColorOptions.length];
    });
    setTrackingColors(newColors);
  };

  // Cargar personas cuando cambia listPersons
  useEffect(() => {
    console.log("listPersons recibido:", listPersons);
    if (Array.isArray(listPersons)) {
      loadPersonas(listPersons);
    } else {
      console.error("El formato de listPersons no es válido:", listPersons);
      setIsLoading(false);
    }
  }, [listPersons]);

  // Actualizar videoUrl cuando cambia initialVideoUrl
  useEffect(() => {
    if (initialVideoUrl) {
      console.log("🎬 Nuevo video recibido:", initialVideoUrl);

      // Procesar la URL del video inicial (procesado)
      const loadProcessedVideo = async () => {
        try {
          setIsLoadingVideo(true);
          const processedUrl = await metricasService.getVideo(initialVideoUrl);
          setProcessVideo(processedUrl);
          setVideoUrl(processedUrl);
          console.log("✅ Video procesado cargado:", processedUrl);
        } catch (error) {
          console.error("❌ Error cargando video procesado:", error);
          setError("Error al cargar el video procesado");
        } finally {
          setIsLoadingVideo(false);
        }
      };

      loadProcessedVideo();
      setShowingOriginal(false); // Mostrar video procesado inicialmente
      setTrackingHistory({}); // Reiniciar historial
    }
  }, [initialVideoUrl]);

  // NUEVO useEffect para gestionar el File original
  useEffect(() => {
    // Limpiar URL anterior si existe
    if (originalVideo) {
      URL.revokeObjectURL(originalVideo);
      setOriginalVideo(null);
    }

    // Crear nueva URL si hay un File
    if (originalVideoFile) {
      const url = URL.createObjectURL(originalVideoFile);
      setOriginalVideo(url);
      console.log("🎬 Video original disponible:", url);

      // Cleanup function para revocar la URL cuando el componente se desmonte
      // o cuando cambie el file
      return () => {
        URL.revokeObjectURL(url);
      };
    }
  }, [originalVideoFile]);

  // LIMPIAR al desmontar el componente
  useEffect(() => {
    // Cleanup al desmontar
    return () => {
      if (originalVideo) {
        URL.revokeObjectURL(originalVideo);
      }
    };
  }, []);

  const getVideoContentDimensions = () => {
    const videoElement = videoRef.current;
    if (!videoElement) return null;

    const videoRect = videoElement.getBoundingClientRect();
    const videoAspectRatio = videoElement.videoWidth / videoElement.videoHeight;
    const containerAspectRatio = videoRect.width / videoRect.height;

    let contentWidth, contentHeight, offsetX, offsetY;

    if (videoAspectRatio > containerAspectRatio) {
      // Video más ancho que el contenedor - barras arriba y abajo
      contentWidth = videoRect.width;
      contentHeight = videoRect.width / videoAspectRatio;
      offsetX = 0;
      offsetY = (videoRect.height - contentHeight) / 2;
    } else {
      // Video más alto que el contenedor - barras a los lados
      contentWidth = videoRect.height * videoAspectRatio;
      contentHeight = videoRect.height;
      offsetX = (videoRect.width - contentWidth) / 2;
      offsetY = 0;
    }

    return { contentWidth, contentHeight, offsetX, offsetY };
  };

  // Configurar el canvas overlay y la actualización por frame
  useEffect(() => {
    if (
      !videoRef.current ||
      !canvasRef.current ||
      selectedPersonas.length === 0
    )
      return;

    // Asignar colores cuando cambien las personas seleccionadas
    assignTrackingColors(selectedPersonas);

    const setupCanvas = () => {
      const dimensions = getVideoContentDimensions();
      if (!dimensions || !canvasRef.current || !videoRef.current) return;

      // Configurar canvas con las dimensiones del contenido real del video
      canvasRef.current.width = dimensions.contentWidth;
      canvasRef.current.height = dimensions.contentHeight;

      // MEJORADO: Posicionamiento más preciso del canvas
      if (videoRef.current.parentElement && canvasRef.current.parentElement) {
        const videoRect = videoRef.current.getBoundingClientRect();
        const parentRect =
          videoRef.current.parentElement.getBoundingClientRect();

        canvasRef.current.style.position = "absolute";
        canvasRef.current.style.top = `${
          videoRect.top - parentRect.top + dimensions.offsetY
        }px`;
        canvasRef.current.style.left = `${
          videoRect.left - parentRect.left + dimensions.offsetX
        }px`;
        canvasRef.current.style.width = `${dimensions.contentWidth}px`;
        canvasRef.current.style.height = `${dimensions.contentHeight}px`;
        canvasRef.current.style.zIndex = "10";
        canvasRef.current.style.pointerEvents = "none";

        // Asegurar que el contenedor padre tiene position relative
        if (videoRef.current.parentElement) {
          videoRef.current.parentElement.style.position = "relative";
        }
      }

      // Configurar el contexto del canvas para mayor claridad
      const ctx = canvasRef.current.getContext("2d");
      if (ctx) {
        ctx.lineCap = "round";
        ctx.lineJoin = "round";
        ctx.imageSmoothingEnabled = true;
        ctx.imageSmoothingQuality = "high";
      }

      // DEBUGGING: Logs para verificar configuración
      console.log("📐 Canvas configurado:", {
        canvasWidth: canvasRef.current.width,
        canvasHeight: canvasRef.current.height,
        contentWidth: dimensions.contentWidth,
        contentHeight: dimensions.contentHeight,
        offsetX: dimensions.offsetX,
        offsetY: dimensions.offsetY,
        videoOriginalWidth: videoRef.current.videoWidth,
        videoOriginalHeight: videoRef.current.videoHeight,
      });
    };

    // Manejar cambios en dimensiones del video
    const resizeObserver = new ResizeObserver(() => {
      setupCanvas();
    });

    if (videoRef.current) {
      resizeObserver.observe(videoRef.current);
    }

    // Inicializar canvas cuando el video esté listo
    const handleVideoReady = () => {
      setupCanvas();
    };

    videoRef.current.addEventListener("loadedmetadata", handleVideoReady);

    // Limpiar observadores al desmontar
    return () => {
      if (videoRef.current) {
        resizeObserver.unobserve(videoRef.current);
        videoRef.current.removeEventListener(
          "loadedmetadata",
          handleVideoReady
        );
      }

      // Cancelar cualquier frame de animación pendiente
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
      }
    };
  }, [videoRef.current, canvasRef.current, selectedPersonas]);

  // Iniciar el tracking cuando el video comienza a reproducirse
  useEffect(() => {
    if (!videoRef.current || !canvasRef.current) return;

    const calculateDynamicOffset = () => {
      const videoElement = videoRef.current;
      if (!videoElement) return { horizontalOffset: 0, verticalOffset: 0 };

      const videoRect = videoElement.getBoundingClientRect();
      const videoAspectRatio =
        videoElement.videoWidth / videoElement.videoHeight;
      const containerAspectRatio = videoRect.width / videoRect.height;

      // Si el video ocupa todo el contenedor (o casi todo), no aplicar offset
      const aspectRatioDifference = Math.abs(
        videoAspectRatio - containerAspectRatio
      );
      const toleranceThreshold = 0.1; // Tolerancia para considerar que ocupa todo el espacio

      if (aspectRatioDifference < toleranceThreshold) {
        // Video ocupa todo el espacio disponible
        return { horizontalOffset: 0, verticalOffset: 0 };
      } else {
        // Video tiene barras negras, aplicar offset
        return { horizontalOffset: 50, verticalOffset: 0 };
      }
    };
    // Función para dibujar el tracking en cada frame
    const drawTracking = () => {
      if (
        !videoRef.current ||
        !canvasRef.current ||
        !videoRef.current.currentTime
      ) {
        animationFrameRef.current = requestAnimationFrame(drawTracking);
        return;
      }

      // Obtener contexto del canvas
      const ctx = canvasRef.current.getContext("2d", { alpha: true });
      if (!ctx) {
        animationFrameRef.current = requestAnimationFrame(drawTracking);
        return;
      }

      // Limpiar el canvas con transparencia completa
      ctx.clearRect(0, 0, canvasRef.current.width, canvasRef.current.height);

      // Solo dibujar el tracking si estamos mostrando el video original
      if (showingOriginal && selectedPersonas.length > 0) {
        // Convertir el tiempo actual del video a milisegundos
        const currentTimeMs = Math.floor(videoRef.current.currentTime * 1000);

        // Obtener dimensiones actuales del contenido
        const dimensions = getVideoContentDimensions();
        if (!dimensions) {
          animationFrameRef.current = requestAnimationFrame(drawTracking);
          return;
        }

        // Factores de escala
        const scaleX = dimensions.contentWidth / videoRef.current.videoWidth;
        const scaleY = dimensions.contentHeight / videoRef.current.videoHeight;

        // Crear una copia del historial actual para actualizar
        const newTrackingHistory = { ...trackingHistory };

        // ===== NUEVA LÓGICA PARA BOUNDING BOX PERSISTENTE =====
        const currentValidBoundingBoxes = { ...lastValidBoundingBoxes };

        // Dibujar tracking para cada persona seleccionada
        selectedPersonas.forEach((personaId) => {
          const persona = personas.find((p) => p.id_persona === personaId);
          if (!persona) return;

          // Color asignado para esta persona
          const color = trackingColors[personaId] || "#FF0000";

          // 1. BUSCAR FRAME PARA POSICIÓN (más flexible)
          let frameDataForPosition = null;
          const frameNumbers = Object.keys(persona.frames).map(Number);

          if (frameNumbers.length === 0) return;

          // Buscar frame exacto primero
          if (persona.frames[currentTimeMs.toString()]) {
            frameDataForPosition = persona.frames[currentTimeMs.toString()];
          } else {
            // Buscar frame más cercano (sin límite de tiempo)
            const closestFrame = frameNumbers.reduce((prev, curr) =>
              Math.abs(curr - currentTimeMs) < Math.abs(prev - currentTimeMs)
                ? curr
                : prev
            );
            frameDataForPosition = persona.frames[closestFrame.toString()];
          }

          // 2. BUSCAR FRAME PARA BOUNDING BOX (más estricto)
          let frameDataForBBox = null;
          let shouldUpdateLastValid = false;

          // Buscar en un rango de ±100ms para bounding box
          const bboxRange = 100; // milisegundos
          const framesInRange = frameNumbers.filter(
            (frame) => Math.abs(frame - currentTimeMs) <= bboxRange
          );

          if (framesInRange.length > 0) {
            // Encontrar el frame más cercano dentro del rango
            const closestFrameInRange = framesInRange.reduce((prev, curr) =>
              Math.abs(curr - currentTimeMs) < Math.abs(prev - currentTimeMs)
                ? curr
                : prev
            );

            const candidateFrame =
              persona.frames[closestFrameInRange.toString()];

            // Verificar que el frame tenga bounding box válido
            if (
              candidateFrame &&
              candidateFrame.bbox &&
              Array.isArray(candidateFrame.bbox) &&
              candidateFrame.bbox.length === 4 &&
              candidateFrame.bbox.every(
                (val) => val !== null && val !== undefined && !isNaN(val)
              )
            ) {
              frameDataForBBox = candidateFrame;
              shouldUpdateLastValid = true;
            }
          }

          // Si no encontramos bounding box válido en el rango, usar el último válido
          if (!frameDataForBBox && currentValidBoundingBoxes[personaId]) {
            frameDataForBBox = currentValidBoundingBoxes[personaId];
            shouldUpdateLastValid = false; // No actualizar, solo usar el existente
          }

          // Actualizar el último bounding box válido si encontramos uno nuevo
          if (shouldUpdateLastValid && frameDataForBBox) {
            currentValidBoundingBoxes[personaId] = frameDataForBBox;
          }

          // 3. DIBUJAR POSICIÓN ACTUAL
          if (
            frameDataForPosition &&
            frameDataForPosition.position &&
            frameDataForPosition.position[0] !== null &&
            frameDataForPosition.position[1] !== null &&
            videoRef.current
          ) {
            const { horizontalOffset, verticalOffset } =
              calculateDynamicOffset();

            const posX =
              (frameDataForPosition.position[0] / videoRef.current.videoWidth) *
                dimensions.contentWidth +
              horizontalOffset;
            const posY =
              (frameDataForPosition.position[1] /
                videoRef.current.videoHeight) *
                dimensions.contentHeight +
              verticalOffset;

            // Actualizar historial de posiciones
            if (!newTrackingHistory[personaId]) {
              newTrackingHistory[personaId] = [];
            }

            // Añadir posición al historial si es diferente
            const lastPos =
              newTrackingHistory[personaId][
                newTrackingHistory[personaId].length - 1
              ];
            if (
              !lastPos ||
              Math.abs(lastPos.x - posX) > 1 ||
              Math.abs(lastPos.y - posY) > 1
            ) {
              newTrackingHistory[personaId].push({ x: posX, y: posY });
            }

            // Limitar historial a 1000 puntos
            if (newTrackingHistory[personaId].length > 1000) {
              newTrackingHistory[personaId] =
                newTrackingHistory[personaId].slice(-1000);
            }

            // Dibujar punto actual
            ctx.fillStyle = color;
            ctx.beginPath();
            ctx.arc(posX, posY, 6, 0, 2 * Math.PI);
            ctx.fill();
          }

          // 4. DIBUJAR TRAYECTORIA
          if (
            newTrackingHistory[personaId] &&
            newTrackingHistory[personaId].length > 1
          ) {
            ctx.save();
            ctx.strokeStyle = color;
            ctx.lineWidth = 3;
            ctx.globalAlpha = 0.9;
            ctx.shadowColor = "rgba(0, 0, 0, 0.5)";
            ctx.shadowBlur = 3;
            ctx.shadowOffsetX = 1;
            ctx.shadowOffsetY = 1;

            ctx.beginPath();
            ctx.moveTo(
              newTrackingHistory[personaId][0].x,
              newTrackingHistory[personaId][0].y
            );

            for (let i = 1; i < newTrackingHistory[personaId].length; i++) {
              ctx.lineTo(
                newTrackingHistory[personaId][i].x,
                newTrackingHistory[personaId][i].y
              );
            }

            ctx.stroke();
            ctx.restore();
          }

          // 5. DIBUJAR BOUNDING BOX (PERSISTENTE)
          if (frameDataForBBox && frameDataForBBox.bbox && videoRef.current) {
            const { horizontalOffset, verticalOffset } =
              calculateDynamicOffset();

            const x1 =
              (frameDataForBBox.bbox[0] / videoRef.current.videoWidth) *
                dimensions.contentWidth +
              horizontalOffset;
            const y1 =
              (frameDataForBBox.bbox[1] / videoRef.current.videoHeight) *
                dimensions.contentHeight +
              verticalOffset;
            const x2 =
              (frameDataForBBox.bbox[2] / videoRef.current.videoWidth) *
                dimensions.contentWidth +
              horizontalOffset;
            const y2 =
              (frameDataForBBox.bbox[3] / videoRef.current.videoHeight) *
                dimensions.contentHeight +
              verticalOffset;

            const width = x2 - x1;
            const height = y2 - y1;

            // Verificar que las dimensiones sean válidas
            if (width > 0 && height > 0) {
              // Dibujar rectángulo
              ctx.save();
              ctx.strokeStyle = color;
              ctx.lineWidth = 3;
              ctx.globalAlpha = 0.9;
              ctx.shadowColor = "rgba(0, 0, 0, 0.5)";
              ctx.shadowBlur = 4;
              ctx.shadowOffsetX = 2;
              ctx.shadowOffsetY = 2;

              ctx.strokeRect(x1, y1, width, height);

              // Dibujar etiquetas
              ctx.fillStyle = color;
              ctx.font = "bold 18px Arial";

              const idText = `ID: ${personaId}`;
              const movimientoExiste =
                frameDataForBBox.hasOwnProperty("movimiento");
              const movimientoValor = movimientoExiste
                ? frameDataForBBox.movimiento
                : null;

              let movimientoText;
              if (movimientoExiste) {
                movimientoText = `Movimiento: ${movimientoValor ? "Sí" : "No"}`;
              } else {
                movimientoText = "Movimiento: N/A";
              }

              const idTextMetrics = ctx.measureText(idText);
              const movimientoTextMetrics = ctx.measureText(movimientoText);
              const maxTextWidth = Math.max(
                idTextMetrics.width,
                movimientoTextMetrics.width
              );
              const totalTextHeight = 42;

              // Fondo de etiquetas
              ctx.fillStyle = "rgba(0, 0, 0, 0.7)";
              ctx.fillRect(
                x1,
                y1 - totalTextHeight - 5,
                maxTextWidth + 10,
                totalTextHeight + 10
              );

              // Texto ID
              ctx.fillStyle = color;
              ctx.fillText(idText, x1 + 5, y1 - 25);

              // Texto movimiento
              if (movimientoExiste) {
                ctx.fillStyle = movimientoValor ? "#00FF00" : "#FF0000";
              } else {
                ctx.fillStyle = "#AAAAAA";
              }
              ctx.fillText(movimientoText, x1 + 5, y1 - 5);

              ctx.restore();
            }
          }
        });

        // Actualizar estados
        setTrackingHistory(newTrackingHistory);

        // IMPORTANTE: Actualizar lastValidBoundingBoxes de forma síncrona
        setLastValidBoundingBoxes(currentValidBoundingBoxes);
      }

      // Continuar con el siguiente frame
      animationFrameRef.current = requestAnimationFrame(drawTracking);
    };

    // Event listeners (sin cambios)
    const handlePlay = () => {
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
      }
      animationFrameRef.current = requestAnimationFrame(drawTracking);
    };

    const handlePause = () => {
      // Mantener último frame visible
    };

    const handleSeeked = () => {
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
      }
      requestAnimationFrame(drawTracking);
    };

    const handleEnded = () => {
      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
        animationFrameRef.current = null;
      }
    };

    // Agregar event listeners
    videoRef.current.addEventListener("play", handlePlay);
    videoRef.current.addEventListener("pause", handlePause);
    videoRef.current.addEventListener("ended", handleEnded);
    videoRef.current.addEventListener("seeked", handleSeeked);

    // Si el video ya está reproduciendo, iniciar tracking
    if (!videoRef.current.paused && !videoRef.current.ended) {
      handlePlay();
    }

    // Limpieza
    return () => {
      if (videoRef.current) {
        videoRef.current.removeEventListener("play", handlePlay);
        videoRef.current.removeEventListener("pause", handlePause);
        videoRef.current.removeEventListener("ended", handleEnded);
        videoRef.current.removeEventListener("seeked", handleSeeked);
      }

      if (animationFrameRef.current !== null) {
        cancelAnimationFrame(animationFrameRef.current);
        animationFrameRef.current = null;
      }
    };
  }, [
    personas,
    selectedPersonas,
    videoUrl,
    trackingColors,
    showingOriginal,
    trackingHistory,
  ]);

  const loadPersonas = async (listaPersonas: Persona[]) => {
    try {
      console.log("Cargando personas:", listaPersonas.length);
      setPersonas(listaPersonas);

      // No seleccionar ninguna persona por defecto
      console.log("Personas cargadas sin selección por defecto");
      setSelectedPersona(null);
      setSelectedPersonas([]);

      setIsLoadingVideo(false);
    } catch (err) {
      setError("Error al cargar las personas");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  const handlePersonaToggle = (personaId: number) => {
    setSelectedPersonas((prev) => {
      const newSelection = prev.includes(personaId)
        ? prev.filter((id) => id !== personaId)
        : [...prev, personaId];

      // Actualizar colores para las nuevas selecciones
      assignTrackingColors(newSelection);

      return newSelection;
    });

    // Solo limpiar datos si se está REMOVIENDO la persona
    if (selectedPersonas.includes(personaId)) {
      // Removiendo persona - limpiar su historial Y su último bounding box válido
      setTrackingHistory((prevHistory) => {
        const newHistory = { ...prevHistory };
        delete newHistory[personaId];
        return newHistory;
      });

      setLastValidBoundingBoxes((prev) => {
        const newState = { ...prev };
        delete newState[personaId];
        return newState;
      });
    } else {
      // Añadiendo persona - solo inicializar historial
      // NO limpiar lastValidBoundingBoxes para permitir que se inicialice naturalmente
      setTrackingHistory((prevHistory) => ({
        ...prevHistory,
        [personaId]: [],
      }));
    }
  };

  // Función para seleccionar o deseleccionar todas las personas
  const toggleSelectAllPersonas = () => {
    if (selectedPersonas.length === personas.length) {
      // Si todas están seleccionadas, deseleccionar todas
      setSelectedPersonas([]);
      setTrackingHistory({});
    } else {
      // Si no todas están seleccionadas, seleccionar todas
      const allPersonasIds = personas.map((persona) => persona.id_persona);
      setSelectedPersonas(allPersonasIds);

      // Actualizar colores para todas las personas
      assignTrackingColors(allPersonasIds);

      // Inicializar historial para todas las personas
      const initialHistory: { [key: number]: Array<{ x: number; y: number }> } =
        {};
      allPersonasIds.forEach((id) => {
        initialHistory[id] = [];
      });
      setTrackingHistory(initialHistory);
    }
  };

  const handleVisualizarMetricas = async () => {
    if (selectedPersonas.length === 0) {
      setError("Debe seleccionar al menos una persona o grupo");
      return;
    }

    if (personas.length === 0) {
      setError("No hay personas o grupos detectados en el video");
      return;
    }

    try {
      setIsLoading(true);
      setError(null);

      // Siempre asignar colores a las personas seleccionadas
      assignTrackingColors(selectedPersonas);

      // Reiniciar el historial de tracking
      const initialHistory: { [key: number]: Array<{ x: number; y: number }> } =
        {};
      selectedPersonas.forEach((id) => {
        initialHistory[id] = [];
      });
      setTrackingHistory(initialHistory);
      setLastValidBoundingBoxes({});
      // Si no estamos ya viendo el video original y está disponible, mostrarlo
      if (originalVideo && !showingOriginal) {
        toggleVideoSource(); // Usamos la función que ya implementamos para cambiar al video original
      }
    } catch (err) {
      setError("Error al visualizar métricas");
      console.error(err);
    } finally {
      setIsLoading(false);
    }
  };

  // Función para intercambiar entre video procesado y original
  const toggleVideoSource = () => {
    if (!videoRef.current) {
      console.error("❌ videoRef no está disponible");
      return;
    }

    // Debug: Verificar estado actual
    console.log("🔍 Estado actual toggleVideoSource:", {
      showingOriginal,
      hasProcessedVideo: !!processVideo,
      hasOriginalVideo: !!originalVideo,
      currentVideoUrl: videoUrl,
    });

    // Validar que ambas URLs estén disponibles
    if (!processVideo || !originalVideo) {
      console.error("❌ URLs de video no disponibles:", {
        processedVideo: !!processVideo,
        originalVideo: !!originalVideo,
      });
      setError(
        "Error: No se pueden intercambiar los videos. URLs no disponibles."
      );
      return;
    }

    // Guardar la posición actual del video para mantenerla al cambiar
    const currentTime = videoRef.current.currentTime;
    const isPaused = videoRef.current.paused;
    const wasPlaying = !isPaused;

    console.log("📍 Guardando posición del video:", {
      currentTime,
      isPaused,
      wasPlaying,
    });

    try {
      // Si estamos mostrando el video original, cambiar al procesado
      if (showingOriginal) {
        console.log("🔄 Cambiando de video original → video procesado");
        setVideoUrl(processVideo);
        // videoUrl ya contiene la URL procesada del video YOLO
        setShowingOriginal(false);

        // Limpiar canvas cuando cambiamos al video procesado
        if (canvasRef.current) {
          const ctx = canvasRef.current.getContext("2d", { alpha: true });
          if (ctx) {
            ctx.clearRect(
              0,
              0,
              canvasRef.current.width,
              canvasRef.current.height
            );
            console.log("🧹 Canvas limpiado al cambiar a video procesado");
          }
        }

        // Limpiar historial de tracking
        setTrackingHistory({});
      }
      // Si estamos mostrando el procesado, cambiar al original
      else {
        console.log("🔄 Cambiando de video procesado → video original");
        // Cambiar la URL del video al original procesado
        setVideoUrl(originalVideo); // originalVideo ya contiene la URL procesada
        setShowingOriginal(true);

        // Reinicializar historial de tracking para las personas seleccionadas
        if (selectedPersonas.length > 0) {
          const initialHistory: {
            [key: number]: Array<{ x: number; y: number }>;
          } = {};
          selectedPersonas.forEach((id) => {
            initialHistory[id] = [];
          });
          setTrackingHistory(initialHistory);
          console.log(
            "🎯 Historial de tracking reinicializado para personas:",
            selectedPersonas
          );
        }
      }

      // Restaurar la posición del video después del cambio
      const restoreVideoState = () => {
        if (!videoRef.current) {
          console.error("❌ videoRef perdido durante el cambio");
          return;
        }

        try {
          // Establecer la posición
          videoRef.current.currentTime = currentTime;

          // Restaurar el estado de reproducción si estaba reproduciéndose
          if (wasPlaying) {
            videoRef.current.play().catch((e) => {
              console.error("❌ Error al reproducir después de cambio:", e);
              // No mostrar error al usuario, es común que falle por políticas del navegador
            });
          }

          console.log("✅ Estado del video restaurado:", {
            newTime: videoRef.current.currentTime,
            shouldPlay: wasPlaying,
          });
        } catch (restoreError) {
          console.error("❌ Error restaurando estado del video:", restoreError);
        }
      };

      // Usar un timeout más robusto con múltiples intentos
      let attempts = 0;
      const maxAttempts = 5;
      const attemptRestore = () => {
        attempts++;

        if (!videoRef.current) {
          if (attempts < maxAttempts) {
            setTimeout(attemptRestore, 200);
          } else {
            console.error(
              "❌ Máximo de intentos alcanzado para restaurar video"
            );
          }
          return;
        }

        // Verificar si el video está listo
        if (videoRef.current.readyState >= 2) {
          // HAVE_CURRENT_DATA o superior
          restoreVideoState();
        } else if (attempts < maxAttempts) {
          // Si no está listo, esperar un poco más
          setTimeout(attemptRestore, 200);
        } else {
          console.warn(
            "⚠️ Video no se cargó completamente, restaurando de todas formas"
          );
          restoreVideoState();
        }
      };

      // Iniciar el proceso de restauración
      setTimeout(attemptRestore, 100);
    } catch (error) {
      console.error("❌ Error en toggleVideoSource:", error);
      setError(`Error al cambiar de video: ${error}`);
    }
  };

  // Función para procesar grupos de personas
  const handleProcesarGrupos = async () => {
    try {
      setIsProcessingGroups(true);
      setError(null);
      console.log("🔄 Iniciando procesamiento de grupos...");

      const resultado = await metricasService.procesarGrupos();

      const loadProcessedVideo = async () => {
        try {
          setIsLoadingVideo(true);
          const processedUrl = await metricasService.getVideo(
            resultado.video_url
          );
          setProcessVideo(processedUrl);
          setVideoUrl(processedUrl);
          console.log("✅ Video procesado cargado:", processedUrl);
        } catch (error) {
          console.error("❌ Error cargando video procesado:", error);
          setError("Error al cargar el video procesado");
        } finally {
          setIsLoadingVideo(false);
        }
      };
      await loadProcessedVideo();

      // Actualizar el listado de personas con los nuevos grupos detectados
      if (resultado.personas) {
        console.log("✅ Grupos procesados exitosamente:", resultado.personas);
        setPersonas(resultado.personas);

        // Si hay un nuevo video disponible con los grupos dibujados, cargarlo
        if (resultado.video_url) {
          // Reiniciar selecciones y tracking al cambiar el video
          setSelectedPersonas([]);
          setTrackingHistory({});
          setTrackingColors({});

          // Mostrar mensaje de éxito
          setError(
            "✅ Se han procesado los grupos correctamente y actualizado el video"
          );

          // Auto-ocultar el mensaje después de 5 segundos
          setTimeout(() => {
            setError(null);
          }, 5000);
        }
      }
    } catch (err: any) {
      console.error("❌ Error al procesar grupos:", err);
      setError(`Error al procesar grupos: ${err.message || err}`);
    } finally {
      setIsProcessingGroups(false);
    }
  };

  // Componente para mostrar el estado de carga del video
  const VideoLoadingComponent = () => (
    <div
      className="video-loading-container d-flex align-items-center justify-content-center"
      style={{ height: "400px", backgroundColor: "#f8f9fa" }}
    >
      <div className="text-center">
        <div
          className="spinner-border text-primary mb-3"
          role="status"
          style={{ width: "3rem", height: "3rem" }}
        >
          <span className="visually-hidden">Cargando...</span>
        </div>
        <h5 className="text-muted">Cargando video procesado...</h5>
      </div>
    </div>
  );

  return (
    <div className="App">
      <nav className="navbar navbar-dark bg-success">
        <div className="container-fluid">
          <span
            className="navbar-brand mb-0 h1"
            onClick={() => window.location.reload()}
            style={{ cursor: "pointer" }}
          >
            Tracker App - Métricas
          </span>
          <span className="navbar-text text-light">
            Estado:{" "}
            {isLoadingVideo
              ? "Cargando video..."
              : isLoading
              ? "Cargando datos"
              : "Listo para análisis"}
          </span>
        </div>
      </nav>

      <div className="container-fluid mt-3">
        <div className="row">
          {/* Left side - Video player */}
          <div className="col-md-8">
            <div className="card mb-3">
              <div className="card-header d-flex justify-content-between align-items-center">
                <h5 className="mb-0">Reproductor</h5>
                {initialVideoUrl && originalVideoFile && showingOriginal && (
                  <button
                    className={`btn btn-warning btn-sm d-flex align-items-center`}
                    onClick={toggleVideoSource}
                    disabled={isLoadingVideo}
                    style={{
                      fontWeight: "bold",
                      transition: "all 0.3s ease",
                      boxShadow: "0 2px 4px rgba(0,0,0,0.2)",
                    }}
                  >
                    <span className="me-2">
                      {"🤖 Volver al video procesado"}
                    </span>
                    <i className="bi bi-arrow-repeat"></i>
                  </button>
                )}
              </div>
              <div className="card-body p-0">
                {isLoadingVideo ? (
                  <VideoLoadingComponent />
                ) : videoUrl ? (
                  <div className="video-container position-relative">
                    {/* Etiqueta indicadora del tipo de video */}
                    <div
                      className="video-type-badge"
                      style={{
                        position: "absolute",
                        top: "10px",
                        left: "10px",
                        padding: "4px 10px",
                        borderRadius: "4px",
                        backgroundColor: showingOriginal
                          ? "rgba(25, 135, 84, 0.8)"
                          : "rgba(255, 193, 7, 0.8)",
                        color: showingOriginal ? "white" : "black",
                        fontWeight: "bold",
                        zIndex: 15,
                        fontSize: "0.9rem",
                        boxShadow: "0 2px 4px rgba(0,0,0,0.2)",
                        transition: "all 0.3s ease",
                      }}
                    >
                      {showingOriginal ? "🎥 Metricas" : "🤖 Salida YOLO"}
                    </div>
                    <video
                      ref={videoRef}
                      key={`${videoUrl}-${showingOriginal}`} // CLAVE: Forzar re-render cuando cambia la fuente
                      src={videoUrl}
                      controls
                      style={{ maxHeight: "500px" }}
                      onLoadStart={() =>
                        console.log("🎬 Video comenzando a cargar")
                      }
                      onCanPlay={() =>
                        console.log("✅ Video listo para reproducir")
                      }
                      onError={(e) => {
                        console.error("❌ Error reproduciendo video:", e);
                        setError("Error al reproducir el video");
                      }}
                      crossOrigin="anonymous"
                      preload="metadata" // Cargar metadatos inmediatamente
                    >
                      Su navegador no soporta la reproducción de video.
                    </video>
                    <canvas
                      ref={canvasRef}
                      className="tracking-canvas position-absolute top-0 start-0"
                      style={{
                        width: "100%",
                        height: "100%",
                        pointerEvents: "none", // Para que los clicks pasen al video
                        zIndex: 10, // Asegurar que el canvas esté por encima del video
                        mixBlendMode: "normal",
                        opacity: 1,
                      }}
                    />
                  </div>
                ) : (
                  <div className="video-upload-container">
                    <div
                      className="text-center"
                      style={{ padding: "4rem 2rem" }}
                    >
                      <div className="icon mb-3" style={{ fontSize: "4rem" }}>
                        📹
                      </div>
                      <h4>No hay video disponible</h4>
                      <p className="text-muted">
                        {videoFileName
                          ? "Error al cargar el video procesado"
                          : "Seleccione y procese un video desde la página principal"}
                      </p>
                      {videoFileName && !isLoadingVideo && (
                        <button className="btn btn-outline-primary mt-3">
                          🔄 Reintentar carga
                        </button>
                      )}
                    </div>
                  </div>
                )}
              </div>
              <div className="card-footer">
                <button
                  className="btn btn-primary w-100"
                  onClick={handleVisualizarMetricas}
                  disabled={
                    isLoading ||
                    isLoadingVideo ||
                    selectedPersonas.length === 0 ||
                    !videoUrl
                  }
                >
                  {isLoading ? (
                    <>
                      <span
                        className="spinner-border spinner-border-sm me-2"
                        role="status"
                        aria-hidden="true"
                      ></span>
                      Procesando...
                    </>
                  ) : (
                    <>
                      {showingOriginal
                        ? "📊 Actualizar Trazado"
                        : "📊 Visualizar Metricas"}
                    </>
                  )}
                </button>
              </div>
            </div>

            {/* Bottom Cards */}
            <div className="row">
              <div className="col-md-6">
                <div className="card">
                  <div className="card-header">
                    <h6 className="mb-0">Métricas Generales</h6>
                  </div>
                  <div className="card-body">
                    <p className="card-text">
                      Personas seleccionadas:{" "}
                      <strong>{selectedPersonas.length}</strong>
                    </p>
                    <p className="card-text">
                      Total de personas: <strong>{personas.length}</strong>
                    </p>
                    <p className="card-text">
                      Video:{" "}
                      <span
                        className={videoUrl ? "text-success" : "text-warning"}
                      >
                        {isLoadingVideo
                          ? "Cargando..."
                          : videoUrl
                          ? "Listo"
                          : "No disponible"}
                      </span>
                    </p>
                    {showingOriginal && selectedPersonas.length > 0 && (
                      <div className="mt-3">
                        <h6 className="mb-2">Entidades en seguimiento:</h6>
                        <div className="tracking-legend">
                          {selectedPersonas.map((personaId) => {
                            // Determinar si es un grupo (IDs >= 1000)
                            const esGrupo = personaId >= 1000;
                            const personasNormales = personas.filter(
                              (p) => p.id_persona < 1000
                            ).length;
                            const numeroGrupo = esGrupo
                              ? personaId - 999 - personasNormales
                              : personaId;

                            return (
                              <div
                                key={personaId}
                                className="d-flex align-items-center mb-1"
                              >
                                <span
                                  className="color-indicator me-2"
                                  style={{
                                    display: "inline-block",
                                    width: "12px",
                                    height: "12px",
                                    borderRadius: "50%",
                                    backgroundColor:
                                      trackingColors[personaId] || "#FF0000",
                                  }}
                                ></span>
                                {esGrupo ? (
                                  <>
                                    <span
                                      className="me-1"
                                      style={{ display: "inline-block" }}
                                    >
                                      👥
                                    </span>
                                    <strong>Grupo {numeroGrupo}</strong>
                                  </>
                                ) : (
                                  <span>Persona {personaId}</span>
                                )}
                              </div>
                            );
                          })}
                        </div>
                        <small className="text-muted d-block mt-2">
                          Las líneas de seguimiento persisten durante todo el
                          video. Las cajas delimitadoras se muestran en un rango
                          de ±50ms y muestran el ID y estado de movimiento.
                        </small>
                      </div>
                    )}
                  </div>
                </div>
              </div>
              <div className="col-md-6">
                <div className="card">
                  <div className="card-header">
                    <h6 className="mb-0">Instrucciones</h6>
                  </div>
                  <div className="card-body">
                    <ol className="mb-0 ps-3">
                      <li>
                        Seleccione las personas o grupos de interés en el panel
                        derecho
                      </li>
                      <li>
                        Para añadir grupos, haga clic en "Agregar trackeo de
                        grupos"
                      </li>
                      <li>
                        Presione "Visualizar Métricas" para activar el
                        seguimiento
                      </li>
                      <li>
                        Reproduzca el video para ver el seguimiento en tiempo
                        real
                      </li>
                      <li>Cada entidad tendrá un color único asignado</li>
                    </ol>
                    <p className="card-text">
                      Estado:{" "}
                      <span
                        className={
                          isLoading || isLoadingVideo
                            ? "text-warning"
                            : "text-success"
                        }
                      >
                        {isLoadingVideo
                          ? "Cargando video..."
                          : isLoading
                          ? "Procesando..."
                          : "Listo"}
                      </span>
                    </p>
                    <p className="card-text">
                      Última actualización:{" "}
                      <strong>{new Date().toLocaleTimeString()}</strong>
                    </p>
                    <small className="text-muted">
                      Información del sistema de tracking
                    </small>
                  </div>
                </div>
              </div>
            </div>
          </div>

          {/* Right side - People list */}
          <div className="col-md-4">
            <div
              className="card"
              style={{
                height: "495px",
                display: "flex",
                flexDirection: "column",
              }}
            >
              <div className="card-header">
                <div className="d-flex justify-content-between align-items-center mb-2">
                  <h5 className="mb-0">Identificadores</h5>
                  <small className="text-muted">
                    {personas.filter((p) => p.id_persona < 1000).length}{" "}
                    personas
                    {personas.some((p) => p.id_persona >= 1000) &&
                      `, ${
                        personas.filter((p) => p.id_persona >= 1000).length
                      } grupos`}
                  </small>
                </div>
                {personas.length > 0 && (
                  <button
                    className="btn btn-sm btn-outline-primary w-100"
                    onClick={toggleSelectAllPersonas}
                  >
                    {selectedPersonas.length === personas.length
                      ? "Deseleccionar todas"
                      : "Seleccionar todas"}
                  </button>
                )}
              </div>
              <div className="card-body flex-grow-1 overflow-auto p-0">
                {isLoading && personas.length === 0 ? (
                  <div className="text-center d-flex align-items-center justify-content-center h-100">
                    <div>
                      <div
                        className="spinner-border text-primary"
                        role="status"
                      >
                        <span className="visually-hidden">Cargando...</span>
                      </div>
                      <p className="mt-2">Cargando personas...</p>
                    </div>
                  </div>
                ) : (
                  <div className="list-group list-group-flush">
                    {Array.isArray(personas) && personas.length > 0 ? (
                      personas.map((persona) => {
                        // Determinar si es un grupo (IDs de grupos son mayores a 1000)
                        const esGrupo = persona.id_persona >= 1000;
                        const numeroGrupo = esGrupo
                          ? persona.id_persona - 1000
                          : persona.id_persona;

                        return (
                          <div
                            key={persona.id_persona}
                            className={`list-group-item border-0 px-3 py-2 ${
                              esGrupo
                                ? "bg-warning bg-opacity-10 border-start border-warning border-3"
                                : ""
                            }`}
                          >
                            <div className="d-flex align-items-center">
                              <div className="form-check form-switch me-3">
                                <input
                                  className="form-check-input"
                                  type="checkbox"
                                  id={`persona-${persona.id_persona}`}
                                  checked={selectedPersonas.includes(
                                    persona.id_persona
                                  )}
                                  onChange={() =>
                                    handlePersonaToggle(persona.id_persona)
                                  }
                                />
                                <label
                                  className="form-check-label"
                                  htmlFor={`persona-${persona.id_persona}`}
                                >
                                  {selectedPersonas.includes(
                                    persona.id_persona
                                  ) && (
                                    <span
                                      className="color-indicator me-2"
                                      style={{
                                        display: "inline-block",
                                        width: "12px",
                                        height: "12px",
                                        borderRadius: "50%",
                                        backgroundColor:
                                          trackingColors[persona.id_persona] ||
                                          "#FF0000",
                                        marginRight: "5px",
                                      }}
                                    ></span>
                                  )}
                                  {esGrupo ? (
                                    <>
                                      <span
                                        className="me-1"
                                        style={{ display: "inline-block" }}
                                      >
                                        👥
                                      </span>
                                      <strong>Grupo {numeroGrupo}</strong>
                                    </>
                                  ) : (
                                    <span>Persona {persona.id_persona}</span>
                                  )}
                                </label>
                              </div>
                            </div>
                          </div>
                        );
                      })
                    ) : (
                      <div className="text-center p-3">
                        <p className="text-muted mb-3">
                          No hay personas o grupos disponibles
                        </p>
                        {!isLoading && (
                          <small className="text-muted">
                            Procese un video para detectar personas y grupos
                          </small>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </div>
              <div className="card-footer">
                <div className="mb-3">
                  {/* Mostrar el botón solo si no hay grupos ya procesados (ID >= 1000) */}
                  {!personas.some((p) => p.id_persona >= 1000) && (
                    <button
                      className="btn btn-sm btn-warning w-100 mb-2"
                      onClick={handleProcesarGrupos}
                      disabled={isProcessingGroups || isLoading}
                      style={{
                        fontWeight: "bold",
                        boxShadow: "0 2px 4px rgba(0,0,0,0.2)",
                      }}
                    >
                      {isProcessingGroups ? (
                        <>
                          <span
                            className="spinner-border spinner-border-sm me-2"
                            role="status"
                            aria-hidden="true"
                          ></span>
                          Procesando grupos...
                        </>
                      ) : (
                        <>
                          <span className="me-1">👥</span> Agregar trackeo de
                          grupos <small>(puede demorar)</small>
                        </>
                      )}
                    </button>
                  )}
                  <small className="text-muted d-block mt-2 text-center">
                    {selectedPersonas.length} persona
                    {selectedPersonas.length !== 1 ? "s" : ""} seleccionada
                    {selectedPersonas.length !== 1 ? "s" : ""}
                  </small>
                </div>
              </div>
            </div>
          </div>
        </div>

        {/* Error/Success Message */}
        {error && (
          <div
            className={`alert ${
              error.startsWith("✅") ? "alert-success" : "alert-danger"
            } mt-3`}
            role="alert"
          >
            <strong>{error.startsWith("✅") ? "Éxito:" : "Error:"}</strong>{" "}
            {error.replace("✅ ", "")}
            <button
              type="button"
              className="btn-close float-end"
              onClick={() => setError(null)}
              aria-label="Close"
            ></button>
          </div>
        )}
      </div>
    </div>
  );
};

export default MetricasComponent;
