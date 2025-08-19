// Interface para definir la estructura de una persona

import { Persona } from "../interfaces/persona";

// Interface para la respuesta del backend
export interface MetricasResponse {
  success: boolean;
  data?: any;
  message?: string;
}

class MetricasService {
  private baseUrl: string = "http://localhost:8000"; // URL base del backend

  /**
   * Obtiene el video procesado desde el backend
   * @param filename Nombre del archivo de video procesado
   * @returns Promise<string> URL del video
   */
  async getVideo(filename: string): Promise<string> {
    try {
      // Primero normaliza las barras invertidas a normales
      filename = filename.replace(/\\/g, "/");

      // Ahora elimina "outputs/" si aparece al principio
      filename = filename.replace(/^outputs\//, "");

      const videoUrl = `${this.baseUrl}/resource/${filename}`;
      console.log("🔄 Obteniendo video procesado:", videoUrl);

      // Verificamos que el video existe haciendo una petición GET
      const response = await fetch(videoUrl, { method: "GET" });
      if (!response.ok) {
        throw new Error(`Video no encontrado: ${response.status}`);
      }
      console.log("✅ Video procesado encontrado:", videoUrl);
      return videoUrl;
    } catch (error) {
      console.error("❌ Error al obtener video procesado:", error);
      throw new Error("No se pudo cargar el video procesado");
    }
  }

  /**
   * Envía los IDs de las personas seleccionadas para visualizar métricas
   * @param personasSeleccionadas Array de IDs de personas
   * @returns Promise<MetricasResponse>
   */
  async visualizarMetricas(
    personasSeleccionadas: string[]
  ): Promise<MetricasResponse> {
    try {
      const payload = {
        personas_ids: personasSeleccionadas,
        timestamp: new Date().toISOString(),
        action: "visualizar_metricas",
      };

      console.log(
        "🔄 Enviando petición POST a:",
        `${this.baseUrl}/metricas/visualizar`
      );
      console.log("📦 Payload enviado:", JSON.stringify(payload, null, 2));

      // En producción, esto sería:
      // const response = await fetch(`${this.baseUrl}/metricas/visualizar`, {
      //   method: 'POST',
      //   headers: {
      //     'Content-Type': 'application/json',
      //   },
      //   body: JSON.stringify(payload)
      // });
      // const data = await response.json();
      // return data;

      // Simulamos delay de procesamiento
      await this.delay(1500);

      const mockResponse: MetricasResponse = {
        success: true,
        message: `Métricas generadas para ${personasSeleccionadas.length} persona(s)`,
        data: {
          personas_procesadas: personasSeleccionadas,
          metricas_generadas: [
            "detección_facial",
            "seguimiento_movimiento",
            "análisis_comportamiento",
          ],
          timestamp_procesamiento: new Date().toISOString(),
        },
      };

      console.log("✅ Respuesta del backend (simulada):", mockResponse);
      return mockResponse;
    } catch (error) {
      console.error("❌ Error al visualizar métricas:", error);
      throw new Error("No se pudieron procesar las métricas");
    }
  }

  /**
   * Obtiene métricas específicas de una persona
   * @param personaId ID de la persona
   * @returns Promise<any>
   */
  async getMetricasPersona(personaId: string): Promise<any> {
    try {
      console.log(
        "🔄 Enviando petición GET a:",
        `${this.baseUrl}/personas/${personaId}/metricas`
      );

      // En producción:
      // const response = await fetch(`${this.baseUrl}/personas/${personaId}/metricas`);
      // const data = await response.json();
      // return data;

      await this.delay(500);

      const mockMetricas = {
        persona_id: personaId,
        metricas: {
          tiempo_en_pantalla: Math.floor(Math.random() * 300) + 60, // segundos
          detecciones: Math.floor(Math.random() * 50) + 10,
          confianza_promedio: (Math.random() * 0.3 + 0.7).toFixed(2), // 0.7 - 1.0
          ultima_deteccion: new Date().toISOString(),
        },
      };

      console.log("✅ Métricas de persona obtenidas:", mockMetricas);
      return mockMetricas;
    } catch (error) {
      console.error("❌ Error al obtener métricas de persona:", error);
      throw new Error(`No se pudieron obtener las métricas de ${personaId}`);
    }
  }

  /**
   * Actualiza la información de una persona
   * @param personaId ID de la persona
   * @param datosActualizados Datos a actualizar
   * @returns Promise<MetricasResponse>
   */
  async actualizarPersona(
    personaId: string,
    datosActualizados: Partial<Persona>
  ): Promise<MetricasResponse> {
    try {
      const payload = {
        ...datosActualizados,
        updated_at: new Date().toISOString(),
      };

      console.log(
        "🔄 Enviando petición PUT a:",
        `${this.baseUrl}/personas/${personaId}`
      );
      console.log("📦 Datos a actualizar:", JSON.stringify(payload, null, 2));

      // En producción:
      // const response = await fetch(`${this.baseUrl}/personas/${personaId}`, {
      //   method: 'PUT',
      //   headers: {
      //     'Content-Type': 'application/json',
      //   },
      //   body: JSON.stringify(payload)
      // });
      // const data = await response.json();
      // return data;

      await this.delay(800);

      const mockResponse: MetricasResponse = {
        success: true,
        message: `Persona ${personaId} actualizada correctamente`,
        data: {
          persona_id: personaId,
          cambios_aplicados: Object.keys(datosActualizados),
          timestamp: new Date().toISOString(),
        },
      };

      console.log("✅ Persona actualizada:", mockResponse);
      return mockResponse;
    } catch (error) {
      console.error("❌ Error al actualizar persona:", error);
      throw new Error(`No se pudo actualizar la persona ${personaId}`);
    }
  }

  /**
   * Elimina una persona del sistema
   * @param personaId ID de la persona a eliminar
   * @returns Promise<MetricasResponse>
   */
  async eliminarPersona(personaId: string): Promise<MetricasResponse> {
    try {
      console.log(
        "🔄 Enviando petición DELETE a:",
        `${this.baseUrl}/personas/${personaId}`
      );

      // En producción:
      // const response = await fetch(`${this.baseUrl}/personas/${personaId}`, {
      //   method: 'DELETE'
      // });
      // const data = await response.json();
      // return data;

      await this.delay(600);

      const mockResponse: MetricasResponse = {
        success: true,
        message: `Persona ${personaId} eliminada correctamente`,
        data: {
          persona_id: personaId,
          timestamp_eliminacion: new Date().toISOString(),
        },
      };

      console.log("✅ Persona eliminada:", mockResponse);
      return mockResponse;
    } catch (error) {
      console.error("❌ Error al eliminar persona:", error);
      throw new Error(`No se pudo eliminar la persona ${personaId}`);
    }
  }

  /**
   * Procesa los grupos de personas detectadas y retorna un video con los grupos dibujados
   * @returns Promise con la URL del video procesado y la lista actualizada de personas/grupos
   */
  async procesarGrupos(): Promise<{ video_url: string; personas: Persona[] }> {
    try {
      console.log("🔄 Procesando grupos de personas...");

      const response = await fetch(`${this.baseUrl}/procesar_grupos`, {
        method: "GET",
        headers: {
          "Content-Type": "application/json",
        },
      });

      if (!response.ok) {
        const errorData = await response.json();
        throw new Error(
          errorData.detail ||
            `Error ${response.status}: No se pudieron procesar los grupos`
        );
      }

      const data = await response.json();
      console.log("✅ Grupos procesados exitosamente:", data);

      // Normalizar la URL del video si es necesario
      

      return {
        video_url: data.video_url,
        personas: data.personas,
      };
    } catch (error) {
      console.error("❌ Error al procesar grupos:", error);
      throw error;
    }
  }

  /**
   * Función auxiliar para simular delay de red
   * @param ms Milisegundos a esperar
   */
  private delay(ms: number): Promise<void> {
    return new Promise((resolve) => setTimeout(resolve, ms));
  }

  /**
   * Configura la URL base del servicio
   * @param url Nueva URL base
   */
  setBaseUrl(url: string): void {
    this.baseUrl = url;
    console.log("🔧 URL base actualizada a:", url);
  }

  /**
   * Obtiene la URL base actual
   * @returns string URL base actual
   */
  getBaseUrl(): string {
    return this.baseUrl;
  }
}

// Exportamos una instancia singleton del servicio
export const metricasService = new MetricasService();
