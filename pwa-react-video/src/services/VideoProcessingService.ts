import { TrackingSettings } from "../components/TrackingSettingsModal";
import { Persona } from "../interfaces/persona";

class VideoProcessingService extends EventTarget {
  private socket: WebSocket | null = null;
  private socket_youtube: WebSocket | null = null;
  private videoElement: HTMLVideoElement | null = null;
  private canvas: HTMLCanvasElement | null = null;
  private context: CanvasRenderingContext2D | null = null;
  private displayCanvas: HTMLCanvasElement | null = null;
  private displayContext: CanvasRenderingContext2D | null = null;
  private scalingCanvas: HTMLCanvasElement | null = null;
  private scalingContext: CanvasRenderingContext2D | null = null;
  private isPlaying: boolean = false;
  private isConnected: boolean = false;
  private frameRate: number = 15; // frames per second
  private processingInterval: ReturnType<typeof setInterval> | null = null;
  private currentSettings: TrackingSettings | null = null;
  private isAwaitingAck: boolean = false;

  // URLs
  private socketUrl: string = "ws://localhost:8000/ws/realtime";
  private socketUrlYoutube: string = "ws://localhost:8000/ws/realtime/youtube";
  private BASE: string = "http://localhost:8000/";

  constructor() {
    super(); // importante: llamar al constructor de EventTarget
    this.setupCanvas();

    // Importante: Vincular el método al contexto de la instancia
    this.captureAndSendFrame = this.captureAndSendFrame.bind(this);
  }
  // Setup canvases for video processing
  private setupCanvas() {
    this.canvas = document.createElement("canvas");
    this.context = this.canvas.getContext("2d");

    this.displayCanvas = document.createElement("canvas");
    this.displayContext = this.displayCanvas.getContext("2d");

    // Añadir el canvas de escalado
    this.scalingCanvas = document.createElement("canvas");
    this.scalingContext = this.scalingCanvas.getContext("2d");
  }
  //--------

  //1. MÉTODOS DE CONEXION.-------------------------------------------------------------------

  //Conectarse al websocket realtime (para cámara web)
  public connect(): Promise<boolean> {
    return new Promise((resolve, reject) => {
      try {
        // Close existing connection if exists
        if (this.socket) {
          try {
            this.socket.close();
          } catch (closeError) {
            console.warn("Error closing existing WebSocket:", closeError);
          }
        }
        console.log("Connecting to WebSocket server at:", this.socketUrl);
        this.socket = new WebSocket(this.socketUrl);
        this.socket.binaryType = "arraybuffer";

        // Set a connection timeout
        const connectionTimeout = setTimeout(() => {
          if (this.socket && this.socket.readyState !== WebSocket.OPEN) {
            console.error("WebSocket connection timed out");
            reject(new Error("Connection timeout"));
          }
        }, 5000); // 5 seconds timeout

        this.socket.onopen = () => {
          clearTimeout(connectionTimeout);
          console.log("WebSocket connection established successfully");
          this.isConnected = true;
          this.dispatchEvent(new CustomEvent("connected"));
          resolve(true);
        };

        this.socket.onmessage = (event) => {
          this.handleServerMessage(event.data);
        };

        this.socket.onerror = (error) => {
          clearTimeout(connectionTimeout);
          console.error("WebSocket error:", error);
          this.isConnected = false;
          this.dispatchEvent(
            new CustomEvent("error", {
              detail: "Error en la conexión WebSocket",
            })
          );
          reject(error);
        };

        this.socket.onclose = (event) => {
          clearTimeout(connectionTimeout);
          console.log(
            `WebSocket connection closed. Code: ${event.code}, Reason: ${event.reason}`
          );
          this.isConnected = false;
          this.dispatchEvent(new CustomEvent("disconnected"));
          this.stopProcessing();
        };
      } catch (error) {
        console.error("Failed to establish WebSocket connection:", error);
        this.dispatchEvent(
          new CustomEvent("error", {
            detail: "No se pudo establecer la conexión con el servidor",
          })
        );
        reject(error);
      }
    });
  }

  //Conectarse al websocket realtime youtube
  public connect_stream(): Promise<boolean> {
    return new Promise((resolve, reject) => {
      try {
        // Close existing connection if exists
        if (this.socket_youtube) {
          try {
            this.socket_youtube.close();
          } catch (closeError) {
            console.warn("Error closing existing WebSocket:", closeError);
          }
        }
        console.log("Connecting to WebSocket server at:", this.socketUrl);
        this.socket_youtube = new WebSocket(this.socketUrlYoutube);
        this.socket_youtube.binaryType = "arraybuffer";

        // Set a connection timeout
        const connectionTimeout = setTimeout(() => {
          if (
            this.socket_youtube &&
            this.socket_youtube.readyState !== WebSocket.OPEN
          ) {
            console.error("WebSocket connection timed out");
            reject(new Error("Connection timeout"));
          }
        }, 5000); // 5 seconds timeout

        this.socket_youtube.onopen = () => {
          clearTimeout(connectionTimeout);
          console.log("WebSocket connection established successfully");
          this.isConnected = true;
          this.dispatchEvent(new CustomEvent("connected"));
          resolve(true);
        };

        this.socket_youtube.onmessage = (event) => {
          this.handleServerMessage(event.data);
        };

        this.socket_youtube.onerror = (error) => {
          clearTimeout(connectionTimeout);
          console.error("WebSocket error:", error);
          this.isConnected = false;
          this.dispatchEvent(
            new CustomEvent("error", {
              detail: "Error en la conexión WebSocket",
            })
          );
          reject(error);
        };

        this.socket_youtube.onclose = (event) => {
          clearTimeout(connectionTimeout);
          console.log(
            `WebSocket connection closed. Code: ${event.code}, Reason: ${event.reason}`
          );
          this.isConnected = false;
          this.dispatchEvent(new CustomEvent("disconnected"));
          this.stopProcessing();
        };
      } catch (error) {
        console.error("Failed to establish WebSocket connection:", error);
        this.dispatchEvent(
          new CustomEvent("error", {
            detail: "No se pudo establecer la conexión con el servidor",
          })
        );
        reject(error);
      }
    });
  }

  // Disconnect from the WebSocket server
  public disconnect() {
    this.stopProcessing();
    if (this.socket) {
      this.socket.close();
      this.socket = null;
    }
    if (this.socket_youtube) {
      this.socket_youtube.close();
      this.socket_youtube = null;
    }
    // Limpiar recursos de video/canvas
    if (this.videoElement) {
      this.videoElement.src = "";
    }
    if (this.displayCanvas) {
      this.displayCanvas.width = 0;
      this.displayCanvas.height = 0;
    }
    if (this.scalingCanvas) {
      this.scalingCanvas.width = 0;
      this.scalingCanvas.height = 0;
    }
  }
  //--------

  //2. ENVIO DE PARÁMETROS. ------------------------------------------------------------------------
  public async setParams(settings: TrackingSettings): Promise<boolean> {
    this.currentSettings = settings;
    try {
      const response = await fetch(`${this.BASE}upload_params/`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
        },
        body: JSON.stringify({
          process_quality: settings.processQuality,
          procesar_grupos: settings.processGroup,
        }), // Corregido: objeto válido
      });

      if (!response.ok) {
        throw new Error(`Error en la solicitud: ${response.status}`); // Corregido: template literal
      }

      const result = await response.json();
      console.log("Parámetros de tracking enviados exitosamente:", result);
      return true; // Retornar boolean como indica el tipo de retorno
    } catch (error) {
      console.error("Error al enviar la calidad de video:", error);
      throw error; // Re-lanzar el error para que sea manejado por el llamador
    }
  } // Handle incoming messages from the server
  //--------

  //3. ESPERA ACTIVA DE MENSAJES DEL BACKEND---------------------------------------------------------
  private handleServerMessage(data: any) {
    try {
      // Check if the message is binary (processed frame)
      if (data instanceof ArrayBuffer) {
        // Verify we have valid data
        if (data.byteLength === 0) {
          console.warn("Received empty ArrayBuffer from server");
          return;
        }

        console.log(`Received binary frame: ${data.byteLength} bytes`);

        // Convert ArrayBuffer to blob and display
        const blob = new Blob([data], { type: "image/jpeg" });
        const url = URL.createObjectURL(blob);
        const img = new Image();
        img.onload = () => {
          if (this.displayContext && this.displayCanvas) {
            // Mantener un contenedor fijo de 16:9 (1280x720)
            const CONTAINER_WIDTH = 1280;
            const CONTAINER_HEIGHT = 720;

            // Configurar el canvas al tamaño del contenedor
            if (
              this.displayCanvas.width !== CONTAINER_WIDTH ||
              this.displayCanvas.height !== CONTAINER_HEIGHT
            ) {
              this.displayCanvas.width = CONTAINER_WIDTH;
              this.displayCanvas.height = CONTAINER_HEIGHT;
            }

            // Limpiar el canvas con fondo negro
            this.displayContext.fillStyle = "#000000";
            this.displayContext.fillRect(
              0,
              0,
              CONTAINER_WIDTH,
              CONTAINER_HEIGHT
            );

            // Calcular la relación de aspecto del frame recibido
            const frameAspectRatio = img.width / img.height;
            const containerAspectRatio = CONTAINER_WIDTH / CONTAINER_HEIGHT;

            let drawWidth, drawHeight, offsetX, offsetY;

            if (frameAspectRatio > containerAspectRatio) {
              // El frame es más ancho que el contenedor - ajustar por ancho
              drawWidth = CONTAINER_WIDTH;
              drawHeight = CONTAINER_WIDTH / frameAspectRatio;
              offsetX = 0;
              offsetY = (CONTAINER_HEIGHT - drawHeight) / 2;
            } else {
              // El frame es más alto que el contenedor - ajustar por altura
              drawHeight = CONTAINER_HEIGHT;
              drawWidth = CONTAINER_HEIGHT * frameAspectRatio;
              offsetX = (CONTAINER_WIDTH - drawWidth) / 2;
              offsetY = 0;
            }
            // Dibujar el frame manteniendo la relación de aspecto
            this.displayContext.drawImage(
              img,
              offsetX,
              offsetY,
              drawWidth,
              drawHeight
            );

            this.dispatchEvent(
              new CustomEvent("frameProcessed", { detail: "frame procesado" })
            );

            // Release the object URL to free memory
            URL.revokeObjectURL(url);
          } else {
            console.error(
              "Display context or canvas not available to render frame",
              {
                displayContext: !!this.displayContext,
                displayCanvas: !!this.displayCanvas,
              }
            );
            URL.revokeObjectURL(url);
          }
        };

        img.onerror = (err) => {
          console.error("Error loading image:", err);
          URL.revokeObjectURL(url);
        };

        img.src = url;
      } else {
        // Handle JSON messages
        try {
          const message = typeof data === "string" ? JSON.parse(data) : data;
          console.log("Received JSON message:", message);

          if (message.type === "status") {
            this.dispatchEvent(
              new CustomEvent("statusUpdate", { detail: message.status })
            );
          } else if (message.type === "error") {
            console.error("Server sent error message:", message.message);
            this.dispatchEvent(
              new CustomEvent("error", { detail: message.message })
            );
          } else if (message.error) {
            console.error("Server sent error:", message.error);
            this.dispatchEvent(
              new CustomEvent("error", { detail: message.error })
            );
          }
        } catch (jsonError) {
          console.error("Error parsing JSON message:", jsonError, data);
        }
      }
    } catch (error) {
      console.error("Error handling server message:", error);
    }
  }
  //--------

  //4. CONFIGURACIÓN DEL CANVAS.---------------------------------------------------------------------

  public setVideoElement(video: HTMLVideoElement) {
    /*
    - Asigna el elemento de video HTML que se va a procesar a la propiedad this.videoElement
    - Configura un event listener que se ejecuta cuando los metadatos del video se cargan completamente
    - Cuando se cargan los metadatos, ajusta las dimensiones de dos canvas (this.canvas y this.displayCanvas) para que coincidan con las dimensiones reales del video
    */
    this.videoElement = video;

    // Set canvas dimensions based on video
    video.addEventListener("loadedmetadata", () => {
      if (this.canvas && this.displayCanvas) {
        const width = video.videoWidth;
        const height = video.videoHeight;

        this.canvas.width = width;
        this.canvas.height = height;

        this.displayCanvas.width = width;
        this.displayCanvas.height = height;
      }
    });
  }

  public getDisplayCanvas(): HTMLCanvasElement | null {
    return this.displayCanvas;
  }

  public setDisplayCanvas(canvas: HTMLCanvasElement): void {
    /*
    - Asigna el canvas de visualización que viene desde un componente React
    - Obtiene el contexto 2D del canvas y lo guarda en this.displayContext
    - Registra en consola que el canvas fue configurado
    */
    this.displayCanvas = canvas;
    this.displayContext = canvas.getContext("2d");
    console.log("Display canvas set from React component:", canvas);
  }

  // Determinar las dimensiones objetivo según la resolución seleccionada
  private getTargetDimensions(resolution: string): {
    /*
      Método privado que convierte un string de resolución ("low", "medium", "high") en dimensiones específicas en píxeles
    */
    width: number;
    height: number;
  } {
    switch (resolution) {
      case "low":
        return { width: 640, height: 480 };
      case "medium":
        return { width: 1280, height: 720 };
      case "high":
        return { width: 1920, height: 1080 };
      default:
        return { width: 640, height: 480 }; // Valor por defecto
    }
  }
  //--------

  //5. PROCESAMIENTO. -----------------------------------------------------------------------------

  // Start processing video frames
  public startProcessing(settings: TrackingSettings) {
    if (!this.videoElement || !this.isConnected) {
      console.log("No se puede iniciar: videoElement o conexión no disponible");
      return false;
    }
    if (this.isPlaying) {
      console.log("Ya está en reproducción");
      return false;
    }
    // Guardar la configuración actual
    this.currentSettings = settings;

    // Solo enviar parámetros si han cambiado
    const needsParamUpdate =
      !this.currentSettings ||
      this.currentSettings.processQuality !== settings.processQuality ||
      this.currentSettings.resolution !== settings.resolution;

    if (needsParamUpdate) {
      this.setParams(settings)
        .then(() => {
          console.log("Parámetros enviados exitosamente al backend");
        })
        .catch((err) => {
          console.error("Error al enviar parámetros al backend:", err);
          // Continuar con el procesamiento aunque haya error en el envío de parámetros
        });
      console.log("Parámetros actualizados");
    } else {
      console.log("Usando parámetros existentes");
    }

    this.frameRate = Math.min(settings.fps, 30); // Limitar FPS a 30
    this.isPlaying = true;
    if (this.videoElement.paused) {
      this.videoElement.play().catch((err) => {
        console.error("Error al reproducir el video:", err);
        this.isPlaying = false;
        return false;
      });
    }
    const dimensions = this.getTargetDimensions(settings.resolution);
    console.log(
      `[TRACKING] Iniciando procesamiento de frames con resolución ${settings.resolution} (${dimensions.width}x${dimensions.height}), Calidad: ${settings.processQuality}, FPS: ${this.frameRate}`
    );
    this.captureAndSendFrame();
    this.dispatchEvent(new CustomEvent("processingStarted"));
    return true;
  }

  // Procesamiento de youtube
  public async startYoutubeProcessing(youtubeUrl: string): Promise<boolean> {
    try {
      // Detener cualquier procesamiento anterior de manera segura
      if (this.isPlaying) {
        console.log(
          "Deteniendo procesamiento anterior antes de iniciar uno nuevo"
        );
        this.stopProcessing();

        // Pequeña pausa para permitir que se limpien los recursos
        await new Promise((resolve) => setTimeout(resolve, 200));
      }

      // Primero verificamos que tenemos una conexión WebSocket abierta
      if (
        !this.socket_youtube ||
        this.socket_youtube.readyState !== WebSocket.OPEN
      ) {
        console.log("WebSocket no está conectado. Intentando conectar...");
        try {
          await this.connect_stream();
        } catch (connErr) {
          console.error(
            "No se pudo establecer la conexión WebSocket:",
            connErr
          );
          this.dispatchEvent(
            new CustomEvent("error", {
              detail: "No se pudo establecer la conexión con el servidor.",
            })
          );
          return false;
        }
      }

      // Configurar el canvas para asegurarnos de que está listo
      if (this.displayCanvas && this.displayContext) {
        const CANVAS_CONFIG = {
          width: 640,
          height: 480,
          font: '24px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
          secondaryFont:
            '16px -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
          textColor: "#ffffff",
          secondaryTextColor: "#a0a0a0",
          backgroundColor: "#1a1a1a",
        };
        this.displayCanvas.width = CANVAS_CONFIG.width;
        this.displayCanvas.height = CANVAS_CONFIG.height;

        // Limpiar y aplicar fondo
        this.displayContext.fillStyle = CANVAS_CONFIG.backgroundColor;
        this.displayContext.fillRect(
          0,
          0,
          CANVAS_CONFIG.width,
          CANVAS_CONFIG.height
        );

        // Configurar texto principal
        this.displayContext.font = CANVAS_CONFIG.font;
        this.displayContext.fillStyle = CANVAS_CONFIG.textColor;
        this.displayContext.textAlign = "center";
        this.displayContext.textBaseline = "middle";

        // Calcular posición centrada
        const centerX = CANVAS_CONFIG.width / 2;
        const centerY = CANVAS_CONFIG.height / 2;

        // Texto principal centrado
        this.displayContext.fillText(
          "Conectando con YouTube...",
          centerX,
          centerY
        );

        // Texto secundario
        this.displayContext.font = CANVAS_CONFIG.secondaryFont;
        this.displayContext.fillStyle = CANVAS_CONFIG.secondaryTextColor;
        this.displayContext.fillText("Por favor espere", centerX, centerY + 40);
      }
      // Enviamos la URL de YouTube al servidor a través de la API REST
      console.log(
        "Enviando URL de YouTube al servidor mediante API REST:",
        youtubeUrl
      );

      // Ahora también enviamos la URL por el WebSocket para que el backend sepa qué hacer
      if (
        this.socket_youtube &&
        this.socket_youtube.readyState === WebSocket.OPEN
      ) {
        // Notificamos que comenzamos a procesar YouTube
        this.dispatchEvent(new CustomEvent("youtubeProcessingStarted"));
        this.isPlaying = true;
        // Enviamos un mensaje JSON con el tipo y la URL
        const message = JSON.stringify({
          type: "youtube_url",
          url: youtubeUrl,
        });

        console.log("Enviando mensaje por WebSocket:", message);
        this.socket_youtube.send(message);
        console.log("URL de YouTube enviada por WebSocket");
        return true;
      } else {
        console.error(
          "WebSocket no está disponible para enviar la URL de YouTube"
        );
        this.dispatchEvent(
          new CustomEvent("error", {
            detail:
              "No se pudo comunicar con el servidor para el procesamiento en tiempo real.",
          })
        );
        this.isPlaying = false;
        return false;
      }
    } catch (error) {
      console.error("Error al procesar el video de YouTube:", error);
      this.dispatchEvent(
        new CustomEvent("error", {
          detail:
            "Error al procesar el video de YouTube. Verifica que la URL sea válida y el servidor esté funcionando.",
        })
      );
      this.isPlaying = false;
      return false;
    }
  }

  // Stop processing video frames
  public stopProcessing() {
    console.log("Stopping video processing...");

    if (this.processingInterval) {
      clearInterval(this.processingInterval);
      this.processingInterval = null;
    }

    if (this.videoElement && this.isPlaying) {
      this.videoElement.pause();
    }

    // Si hay frames pendientes para enviar, cancelar
    if (
      this.socket_youtube &&
      this.socket_youtube.readyState === WebSocket.OPEN
    ) {
      try {
        // Enviar mensaje opcional para informar al backend que estamos deteniendo el procesamiento
        this.socket_youtube.send(
          JSON.stringify({
            type: "stop_processing",
          })
        );
      } catch (e) {
        console.warn("Error al enviar mensaje de detención al servidor:", e);
      }
    }

    this.isPlaying = false;
    this.dispatchEvent(new CustomEvent("processingStopped"));
  }

  public async sendVideo(
    settings: TrackingSettings,
    videoFile: File
  ): Promise<{ video_url: string; personas: Persona[] }> {
    try {
      // Enviar configuraciones primero (si el backend las necesita)
      if (settings) {
        await this.setParams(settings);
      }

      // Crear FormData para enviar solo el archivo (según la API actual del backend)
      const formData = new FormData();
      formData.append("file", videoFile); // El backend espera 'file', no 'video'

      // Emitir evento de inicio de procesamiento
      this.dispatchEvent(new CustomEvent("processingStarted"));

      // Realizar la petición HTTP al endpoint correcto
      const response = await fetch(`${this.BASE}upload/`, {
        method: "POST",
        body: formData,
        // No establecer Content-Type header, el navegador lo hará automáticamente con boundary
      });

      if (!response.ok) {
        const errorText = await response.text();
        let errorMessage = `Error HTTP: ${response.status}`;

        try {
          const errorJson = JSON.parse(errorText);
          errorMessage = errorJson.detail || errorMessage;
        } catch {
          errorMessage = errorText || errorMessage;
        }

        throw new Error(errorMessage);
      }

      // Obtener la respuesta JSON con la URL del video procesado y las personas detectadas
      const result = await response.json();
      console.log("Respuesta del servidor:", result);

      if (!result || !result.video_url) {
        throw new Error("El servidor no retornó una URL de video válida");
      }

      // Formatear la URL del video
      const videoUrl = result.video_url;
      //const fullVideoUrl = videoUrl.startsWith('http') ? videoUrl : `${this.BASE.replace(/\/$/, '')}${videoUrl}`;

      // Asegurar que tenemos el array de personas
      const personas = result.personas || [];
      console.log(`Video procesado con ${personas.length} personas detectadas`);

      // Emitir evento de finalización exitosa con los datos completos
      this.dispatchEvent(
        new CustomEvent("processingCompleted", {
          detail: {
            videoUrl: videoUrl,
            personas: personas,
          },
        })
      );

      // Return data in the format {video_url, personas}
      return {
        video_url: videoUrl,
        personas: personas,
      };
    } catch (error) {
      // Emitir evento de error
      this.dispatchEvent(
        new CustomEvent("processingError", {
          detail: { error: error },
        })
      );

      throw error;
    }
  }

  // Capture and send a single frame to the backend
  private captureAndSendFrame() {
    if (
      !this.isConnected ||
      !this.videoElement ||
      !this.context ||
      !this.canvas ||
      !this.isPlaying ||
      !this.currentSettings
    ) {
      console.log("captureAndSendFrame - No se puede procesar, estado:", {
        connected: this.isConnected,
        videoElement: !!this.videoElement,
        context: !!this.context,
        canvas: !!this.canvas,
        isPlaying: this.isPlaying,
        videoPaused: this.videoElement?.paused,
        settings: !!this.currentSettings,
      });
      return;
    }
    try {
      if (this.videoElement.paused && this.isPlaying) {
        console.log("Intentando reproducir video que está pausado");
        this.videoElement.play().catch((err) => {
          console.error("Error al reproducir el video:", err);
        });
      }
      const targetDimensions = this.getTargetDimensions(
        this.currentSettings.resolution
      );
      if (this.scalingCanvas && this.scalingContext) {
        this.scalingCanvas.width = targetDimensions.width;
        this.scalingCanvas.height = targetDimensions.height;
        this.scalingContext.drawImage(
          this.videoElement,
          0,
          0,
          targetDimensions.width,
          targetDimensions.height
        );
        this.context.drawImage(
          this.videoElement,
          0,
          0,
          this.canvas.width,
          this.canvas.height
        );
        this.scalingCanvas.toBlob(
          (blob) => {
            if (
              blob &&
              this.socket &&
              this.socket.readyState === WebSocket.OPEN
            ) {
              const now = Date.now();
              this.socket.send(blob);
              console.log(
                `[TRACKING] Frame escalado enviado al servidor (${targetDimensions.width}x${targetDimensions.height}) @${now}`
              );
            } else {
              console.log("No se pudo enviar el frame escalado:", {
                blobExiste: !!blob,
                socketExiste: !!this.socket,
                socketAbierto: this.socket?.readyState === WebSocket.OPEN,
              });
            }

            // Programamos el siguiente frame siempre, independientemente de si se envió correctamente o no
            if (this.isPlaying) {
              setTimeout(this.captureAndSendFrame, 1000 / this.frameRate);
            }
          },
          "image/jpeg",
          0.5
        ); // Calidad baja para streaming
      } else {
        console.error("Canvas de escalado no disponible");
        if (this.isPlaying) {
          setTimeout(this.captureAndSendFrame, 1000 / this.frameRate);
        }
      }
    } catch (error) {
      console.error("Error capturing or sending frame:", error);
      if (this.isPlaying) {
        setTimeout(this.captureAndSendFrame, 1000 / this.frameRate);
      }
    }
  }

  //--------

  //6. METODOS DE SUBSCRIPCION. -----------------------------------------------------------------------------

  public on(event: string, callback: EventListener) {
    this.addEventListener(event, callback as EventListener);
  }

  // Remove event listener
  public off(event: string, callback: EventListener) {
    this.removeEventListener(event, callback as EventListener);
  }

  // Check if connected to the server
  public isSocketConnected(): boolean {
    return this.isConnected;
  }

  // Check if currently processing video
  public isProcessingActive(): boolean {
    return this.isPlaying;
  }
}

export default VideoProcessingService;
