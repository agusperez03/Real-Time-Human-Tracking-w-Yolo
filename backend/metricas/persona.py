from typing import List, Tuple, Optional
import numpy as np
from metricas.FrameData import FrameData as fd

# Milisegundos mínimos para considerar que una persona está quieta
MILISEGUNDOS_MINIMOS = 2000


class Persona:
    """
    Clase que representa una persona detectada en el sistema de tracking.
    Almacena información sobre la identidad, posición, trayectoria y bounding boxes de una persona.
    """

    def __init__(self, id, id_tiempo_frame: Optional[float], position: Tuple[float, float], bbox: Optional[Tuple[float, float, float, float]] = None):
        """
        Inicializa una nueva persona con una posición inicial y bounding box.

        Args:
            position: Tupla (x, y) con la posición inicial de la persona
            bbox: Tupla (x1, y1, x2, y2) con las coordenadas del bounding box
        """
        self.id_persona = id

        if id_tiempo_frame:
            self.frames = {
                # posicion actual, bbox actual, si esta quieto, y su angulo inicial
                id_tiempo_frame: fd.crear(position, bbox)
            }
        else:
            self.frames = None

        self.activa_en_frame_actual = True  # Nueva propiedad para tracking activo

    def update_position(self, ts_ms: float, new_position: Tuple[float, float], new_bbox: Optional[Tuple[float, float, float, float]] = None) -> None:
        """
        Actualiza la posición actual de la persona y añade a la trayectoria.
        También actualiza el bounding box si se proporciona.
        Marca la persona como activa en el frame actual.

        Args:
            new_position: Nueva posición (x, y) de la persona
            new_bbox: Nuevo bounding box (x1, y1, x2, y2) de la persona
        """
        # calcular angulo
        # calcular si esta moviendose
        # Añade el frame actual
        self.frames[ts_ms] = fd.crear(
            new_position, new_bbox, self.movimiento(ts_ms, new_position), self.calcular_angulo(new_position))

    def get_id(self):
        """
        Retorna el ID de la persona.

        Returns:
            ID de la persona
        """
        return self.id_persona

    def get_frames(self) -> dict[float, fd]:
        return self.frames.copy()

    def get_trajectory(self) -> dict[float, Tuple[float, float]]:
        """
        Retorna un mapa completo de posiciones por las que ha pasado la persona con la key siendo el tiempo asociado.

        Returns:
            Mapa de tiempo -> (x, y) representando la trayectoria
        """
        trajectory = {}
        for frame in self.frames:
            trajectory[frame] = self.frames[frame].get_position()
        return trajectory

    def get_bbox_history(self) -> dict[float, Optional[Tuple[float, float, float, float]]]:
        """
        Retorna el historial completo de bounding boxes de la persona en un mapa.

        Returns:
            Mapa de tiempo -> (x1, y1, x2, y2) representando los bounding boxes
        """
        bbox_history = {}
        for frame in self.frames:
            bbox_history[frame] = self.frames[frame].get_bbox()
        return bbox_history

    def get_angulo_history(self) -> dict[float, float]:
        """
        Retorna el historial completo de ángulos de la persona en un mapa.

        Returns:
            Mapa de tiempo -> ángulo representando los ángulos
        """
        angulo_history = {}
        for frame in self.frames:
            angulo_history[frame] = self.frames[frame].get_angulo()
        return angulo_history

    def get_current_bbox(self) -> Optional[Tuple[float, float, float, float]]:
        """
        Retorna el bounding box actual de la persona.

        Returns:
            Tupla (x1, y1, x2, y2) del bounding box actual o None
        """
        return self.frames.get(max(self.frames)).get_bbox()

    def get_bbox_area(self) -> float:
        """
        Calcula el área del bounding box actual.

        Returns:
            Área del bounding box en píxeles cuadrados, 0 si no hay bbox
        """
        if self.frames.get(max(self.frames)).get_bbox() is None:
            return 0.0

        x1, y1, x2, y2 = self.frames.get(max(self.frames)).get_bbox()
        width = abs(x2 - x1)
        height = abs(y2 - y1)
        return width * height

    def seEstaMoviendo(self) -> bool:
        self.frames.get(max(self.frames)).get_movimiento

    def detenerse(self) -> None:
        self.frames.get(max(self.frames)).set_movimiento(False)

    def moverse(self) -> None:
        self.frames.get(max(self.frames)).set_movimiento(True)

    def marcar_como_inactiva(self) -> None:
        """
        Marca la persona como inactiva en el frame actual.
        Se usa cuando la persona no fue detectada en el frame actual.
        """
        self.activa_en_frame_actual = False

    def marcar_como_activa(self) -> None:
        """
        Marca la persona como activa en el frame actual.
        Se usa cuando la persona no fue detectada en el frame actual.
        """
        self.activa_en_frame_actual = True

    def esta_activa(self) -> bool:
        """
        Retorna True si la persona está activa en el frame actual.

        Returns:
            True si la persona fue detectada en el frame actual, False en caso contrario
        """
        return self.activa_en_frame_actual

    def movimiento(self, ts_ms: float, new_position: Tuple[float, float]) -> bool:

        ms_min = ts_ms - MILISEGUNDOS_MINIMOS
        umbral = 10  # movimiento

        px = new_position[0]
        py = new_position[1]

        tiempos_ordenados = sorted(self.frames.keys(), reverse=True)
        tiempo_indice = ts_ms
        i = 0

        movimiento = True
        if ((len(tiempos_ordenados) == 0) or (ts_ms-min(self.frames.keys()) < 2000)):
            return movimiento
        else:
            movimiento = False  # Se detuvo

        while ((tiempo_indice > ms_min) and (not movimiento) and (i < len(tiempos_ordenados))):
            pos = self.frames[tiempos_ordenados[i]].get_position()
            distancia_x = abs(pos[0] - px)
            distancia_y = abs(pos[1] - py)

            if ((distancia_x <= umbral) and (distancia_y <= umbral)):
                movimiento = False  # Se detuvo
                tiempo_indice = tiempos_ordenados[i]
                i += 1
            else:
                movimiento = True  # Sigue en movimiento

        return movimiento

    def calcular_angulo(self, new_position: Tuple[float, float]) -> float:
        """
        Calcula el ángulo de movimiento con respecto al eje X.
        0°  → derecha, 90° → arriba, -90° → abajo, 180°/-180° → izquierda.

        Se compara la posición actual (`new_position`) con la de
        **cinco frames antes** (si existen al menos 6 frames en total).
        """
        # 1. Frames ordenados ASCENDENTE por índice/tiempo
        ordered_frames = [v for _, v in sorted(self.frames.items(),
                                               key=lambda item: item[0])]

        total = len(ordered_frames)
        if total < 50:                      # Menos de 50 frames → referencia = primer frame
            return 0.0
        else:                              # Referencia = frame de hace 50 posiciones
            x0, y0 = ordered_frames[-50].get_position()

        x1, y1 = new_position

        dx = x1 - x0
        dy = y0 - y1          # ← invertimos Y (imagen → cartesiano)

        if dx == 0 and dy == 0:
            return 0.0        # Sin movimiento

        # Ángulo en grados dentro de (-180, 180]
        ang = np.degrees(np.arctan2(dy, dx))

        # Si prefieres rango 0-360:  ang = (ang + 360) % 360
        return ang
