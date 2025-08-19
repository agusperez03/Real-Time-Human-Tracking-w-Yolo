import cv2
import numpy as np
from ultralytics import YOLO
from typing import List, Tuple, Optional
from metricas.pool_personas import PoolPersonas
from metricas.persona import Persona
from deep_sort_realtime.deepsort_tracker import DeepSort


class TrackerPersonas:
    """
    Clase principal para el tracking de personas usando YOLOv8 y DeepSORT.
    Detecta personas en frames de video y mantiene su seguimiento a través del tiempo.
    """

    def __init__(self, confidence_threshold: float = 0.7):
        """
        Inicializa el tracker con el modelo YOLOv8 y DeepSORT.

        Args:
            model_path: Ruta al modelo YOLOv8 (por defecto usa el nano)
            confidence_threshold: Umbral de confianza para las detecciones
        """
        self.confidence_threshold = confidence_threshold
        self.pool_personas = PoolPersonas()

        # Inicializar DeepSORT con configuración optimizada
        # Configuración "stable_medium" - mejor resultado en tests
        self.deep_sort = DeepSort(
            max_age=40,          # Máximo número de frames sin detección antes de eliminar track
            n_init=4,            # Número de detecciones consecutivas para confirmar track
            # Threshold de IoU para asociación (más restrictivo)
            max_iou_distance=0.6,
            # Threshold de distancia coseno para features (más restrictivo)
            max_cosine_distance=0.18,
            nn_budget=120        # Presupuesto de features para el NN matching
        )

        print(f"Umbral de confianza: {confidence_threshold}")
        print("DeepSORT inicializado con configuración optimizada")

    def detect_persons_in_frame(self, model, frame: np.ndarray, RESOLUTION, PROCESS_DEVICE) -> List[Tuple[List[float], float]]:
        """
        Detecta personas en un frame usando YOLOv8 y prepara datos para DeepSORT.

        Args:
            frame: Frame de video como array numpy

        Returns:
            Lista de tuplas ([x1, y1, x2, y2], confidence) para DeepSORT
        """
        # Ejecutar detección con YOLOv8
        results = model(frame, verbose=False, imgsz=RESOLUTION,
                        device=PROCESS_DEVICE)

        detections = []

        # Procesar resultados para DeepSORT
        for result in results:
            boxes = result.boxes
            if boxes is not None:
                for box in boxes:
                    # Verificar si es una persona (clase 0 en COCO dataset)
                    if int(box.cls) == 0 and float(box.conf) >= self.confidence_threshold:
                        # Obtener coordenadas del bounding box
                        x1, y1, x2, y2 = box.xyxy[0].cpu().numpy()
                        confidence = float(box.conf)

                        # Formato para DeepSORT: [x1, y1, x2, y2]
                        width = x2 - x1
                        height = y2 - y1
                        bbox = [float(x1), float(y1), float(
                            width), float(height)]
                        detections.append((bbox, confidence, 'person'))

        return detections

    def update_personas_with_detections(self, raw_detections: List[Tuple[List[float], float, str]], frame: np.ndarray, ts_ms) -> None:
        """
        Actualiza el pool de personas usando DeepSORT para tracking robusto.

        Args:
            detections: Lista de tuplas [x1, y1, x2, y2, confidence] detectadas por YOLO
            frame: Frame actual para extraer features
        """

        for persona in self.pool_personas.get_all_entities():
            persona.marcar_como_inactiva()

        # Ejecutar DeepSORT tracking
        tracks = self.deep_sort.update_tracks(raw_detections, frame=frame)

        # Procesar tracks de DeepSORT
        for track in tracks:
            if not track.is_confirmed():
                continue

            track_id = track.track_id

            # Calcular centro del bounding box
            l, t, w, h = track.to_ltrb()
            x1, y1, x2, y2 = int(l), int(t), int(w), int(h)
            cx = (x1 + x2) // 2
            cy = (y1 + y2) // 2

            # Buscar si ya existe una persona con este track_id
            persona_existente = self.pool_personas.get_persona_by_id(track_id)

            if persona_existente is not None:
                # Actualizar persona existente
                persona_existente.marcar_como_activa()
                persona_existente.update_position(
                    ts_ms, (cx, cy), (x1, y1, x2, y2))
            else:
                # Crear nueva persona con el ID de DeepSORT
                self.pool_personas.add_persona(
                    id=track_id, id_tiempo_frame=ts_ms, position=(cx, cy), bbox=(x1, y1, x2, y2))

    def process_frame(self, model, frame: np.ndarray, RESOLUTION, PROCESS_DEVICE, ts_ms) -> List[Persona]:
        """
        Procesa un frame completo: detección y actualización del tracking con DeepSORT.

        Args:
            frame: Frame de video a procesar

        Returns:
            Lista actualizada de todas las personas
        """        # Detectar personas en el frame
        detections = self.detect_persons_in_frame(
            model, frame, RESOLUTION, PROCESS_DEVICE)

        # Actualizar el pool de personas usando DeepSORT
        self.update_personas_with_detections(detections, frame, ts_ms)

    def reset_tracking(self) -> None:
        """Reinicia el tracking eliminando todas las personas."""
        self.pool_personas.clear()
        # Reiniciar también DeepSORT con configuración optimizada
        self.deep_sort = DeepSort(
            max_age=40,
            n_init=4,
            max_iou_distance=0.6,
            max_cosine_distance=0.18,
            nn_budget=120
        )
        print("Tracking reiniciado con configuración optimizada")

    def get_statistics(self) -> dict:
        """
        Retorna estadísticas del tracking actual incluyendo información de bboxes.

        Returns:
            Diccionario con estadísticas
        """
        personas = self.pool_personas.get_all_entities()

        stats = {
            "total_personas": len(personas),
            "trayectorias_promedio": 0,
            "personas_con_bbox": 0,
            "area_promedio_bbox": 0
        }

        if personas:
            total_traj_points = sum(len(p.trajectory) for p in personas)
            stats["trayectorias_promedio"] = total_traj_points / len(personas)
            # Estadísticas de bounding boxes
            personas_con_bbox = [
                p for p in personas if p.current_bbox is not None]
            stats["personas_con_bbox"] = len(personas_con_bbox)

            if personas_con_bbox:
                total_area = sum(p.get_bbox_area() for p in personas_con_bbox)
                stats["area_promedio_bbox"] = total_area / \
                    len(personas_con_bbox)

        return stats

    def get_pool_personas(self) -> PoolPersonas:
        """
        Retorna el pool de personas actual.

        Returns:
            PoolPersonas: Instancia del pool de personas
        """
        return self.pool_personas

    def draw_tracking_results(self, frame: np.ndarray) -> np.ndarray:
        """
        Dibuja los resultados del tracking en el frame incluyendo bounding boxes.

        IMPORTANTE: Solo dibuja personas que están ACTIVAS en el frame actual.
        Esto evita que se muestren bounding boxes de frames anteriores cuando se pierde el tracking.

        Args:
            frame: Frame original

        Returns:
            Frame con las anotaciones dibujadas
        """
        # Validar frame de entrada
        if frame is None or frame.size == 0:
            print("ERROR: Frame de entrada es None o vacío")
            return np.zeros((480, 640, 3), dtype=np.uint8)

        try:
            annotated_frame = frame.copy()
            frame_height, frame_width = frame.shape[:2]

            # Filtrar solo las personas activas en este frame
            personas_activas = [
                p for p in self.pool_personas.get_all_entities() if p.esta_activa()]

            for persona in personas_activas:
                try:
                    """
                    # Verificar que la persona tenga trayectoria
                    trajectory = persona.get_trajectory()
                    if not trajectory or len(trajectory) == 0:
                        continue

                    # Usar la última posición de la trayectoria
                    x, y = trajectory[-1]
                    """
                    # Dibujar bounding box si está disponible
                    if persona.get_current_bbox() is not None:
                        x1, y1, x2, y2 = persona.get_current_bbox()
                        # Validar coordenadas dentro del frame
                        x1 = max(0, min(int(x1), frame_width - 1))
                        y1 = max(0, min(int(y1), frame_height - 1))
                        x2 = max(0, min(int(x2), frame_width - 1))
                        y2 = max(0, min(int(y2), frame_height - 1))

                        # Asegurar que x2 > x1 y y2 > y1
                        if x2 > x1 and y2 > y1:
                            # Dibujar rectángulo del bounding box
                            cv2.rectangle(annotated_frame, (x1, y1),
                                          (x2, y2), (0, 255, 0), 2)

                            # Dibujar ID en la esquina superior izquierda del bbox
                            # Asegurar que el texto esté visible
                            text_y = max(y1 - 10, 15)
                            cv2.putText(annotated_frame, f"ID: {persona.get_id()}",
                                        (x1, text_y), cv2.FONT_HERSHEY_SIMPLEX,
                                        0.6, (0, 255, 0), 2)
                    else:
                        # Si no hay bbox, dibujar círculo
                        x_int = max(0, min(int(x1), frame_width - 1))
                        y_int = max(0, min(int(y1), frame_height - 1))

                        cv2.circle(annotated_frame, (x_int, y_int),
                                   10, (0, 255, 0), -1)

                        # Posición del texto
                        text_x = min(x_int + 15, frame_width - 50)
                        text_y = max(y_int - 15, 15)
                        cv2.putText(annotated_frame, f"ID: {persona.get_id()}",
                                    (text_x, text_y), cv2.FONT_HERSHEY_SIMPLEX,
                                    0.6, (255, 255, 255), 2)
                    """
                    # Dibujar trayectoria si tiene más de un punto
                    if len(trajectory) > 1:
                        trajectory_points = []
                        for pos in trajectory:
                            # Validar y limitar coordenadas
                            px = max(0, min(int(pos[0]), frame_width - 1))
                            py = max(0, min(int(pos[1]), frame_height - 1))
                            trajectory_points.append((px, py))

                        # Dibujar líneas de trayectoria
                        for i in range(1, len(trajectory_points)):
                            cv2.line(annotated_frame, trajectory_points[i-1],
                                     trajectory_points[i], (255, 0, 0), 2)
                    """
                except Exception as e:
                    print(
                        f"Error dibujando persona {getattr(persona, 'id_persona', 'desconocida')}: {e}")
                    continue

            # Mostrar información general con personas activas vs totales
            personas_activas_count = len(personas_activas)
            personas_totales_count = self.pool_personas.get_count()
            info_text = f"Activas: {personas_activas_count} | Total: {personas_totales_count} | DeepSORT"

            # Posición segura para el texto de información
            cv2.putText(annotated_frame, info_text, (10, 30),
                        cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)

            return annotated_frame

        except Exception as e:
            print(f"ERROR en draw_tracking_results: {e}")
            # Retornar frame original si hay error
            return frame.copy() if frame is not None else np.zeros((480, 640, 3), dtype=np.uint8)

    def get_all_entities(self):
        return self.pool_personas.get_all_entities()
