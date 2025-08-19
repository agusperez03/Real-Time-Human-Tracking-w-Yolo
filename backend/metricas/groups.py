from metricas.FrameData import FrameData
from metricas.persona import Persona
from typing import List, Optional, Tuple
import numpy as np
# Este archivo contiene la clase Group quien es un heredero de la clase Persona.


class Group(Persona):
    """
    Clase que representa un grupo de personas detectadas en el sistema de tracking.
    Hereda de Persona y añade funcionalidades específicas para manejar grupos.
    """

    # Variable de clase para asignar un ID único a cada grupo
    group_id = 1000  # ID único para cada grupo

    def __init__(self):
        """
        Inicializa un nuevo grupo de personas.
        """
        Group.group_id = Group.group_id + 1  # Incrementa el ID del grupo
        super().__init__(self.group_id, None, None, None)
        self.personas = []  # Lista de personas que forman parte del grupo

    def add_persona(self, Persona: Persona) -> None:
        """Añade una Persona al grupo."""
        self.personas.append(Persona)
        print(f"Persona {Persona.get_id()} añadida al grupo {self.group_id}.")

    def get_personas(self) -> List[Persona]:
        """Retorna la lista de personas que forman el grupo."""
        return self.personas.copy()

    def calc_trajectory(self):
        """
        Calcula la trayectoria del grupo como el promedio de las trayectorias de sus personas.
        Para ello se comparan las posiciones en el mismo instante de tiempo, de no coincidir el tiempo de comparación se descarta ese frame.
        Retorna un mapa de tiempo -> (x, y) representando la trayectoria del grupo.
        """
        if not self.personas:
            self.trajectory = {}
            return {}

        # Obtener todas las trayectorias de las personas
        # Lista de mapas: (tiempo -> (x, y))
        trajectories = [persona.get_trajectory() for persona in self.personas]

        # Filtrar trayectorias vacías
        trajectories = [traj for traj in trajectories if traj]

        if not trajectories:
            self.trajectory = {}
            return {}

        # Calcular el promedio de las posiciones en cada frame
        group_trajectory = {}
        all_times = set()
        for traj in trajectories:
            all_times.update(traj.keys())

        for i in all_times:
            # CORRECCIÓN: Verificar que la clave existe antes de acceder
            positions = []
            for traj in trajectories:
                if i in traj:  # Cambio aquí: usar 'in' en lugar de comparación
                    positions.append(traj[i])

            if len(positions) > 1:
                avg_x = np.mean([pos[0] for pos in positions])
                avg_y = np.mean([pos[1] for pos in positions])
                group_trajectory[i] = (avg_x, avg_y)

        self.trajectory = group_trajectory  # Guardar en el atributo de la clase
        return group_trajectory

    def calc_bbox(self):
        """
        Calcula el historial de bounding box del grupo como el mínimo y máximo de las aristas de los bboxes de sus personas.
        Para ello se comparan las bboxes en el mismo instante de tiempo, de no coincidir el tiempo de comparación se descarta ese frame.
        Retorna un mapa de tiempo -> (x1, y1, x2, y2) representando el bounding box del grupo.
        """
        if not self.personas:
            return {}

        # Obtener todos los bboxes de las personas
        bbox_histories = [persona.get_bbox_history()
                          for persona in self.personas]

        # Filtrar historiales vacíos
        bbox_histories = [hist for hist in bbox_histories if hist]

        if not bbox_histories:
            return {}

        group_bbox = {}
        all_times = set()
        for bbox_hist in bbox_histories:
            all_times.update(bbox_hist.keys())

        for i in all_times:
            # Obtener bboxes válidos en esta posición, si hay más de uno, calcular el bbox combinado sino descartar
            frame_bboxes = []
            for hist in bbox_histories:
                if i in hist:  # CORRECCIÓN: usar 'in' en lugar de comparación
                    frame_bboxes.append(hist[i])

            if len(frame_bboxes) > 1:
                # Calcular el bounding box combinado
                x1 = min(bbox[0] for bbox in frame_bboxes)
                y1 = min(bbox[1] for bbox in frame_bboxes)
                x2 = max(bbox[2] for bbox in frame_bboxes)
                y2 = max(bbox[3] for bbox in frame_bboxes)
                # CORRECCIÓN: usar [i] = en lugar de .append()
                group_bbox[i] = (x1, y1, x2, y2)

        self.bbox = group_bbox  # Guardar en el atributo de la clase
        return group_bbox

    def calc_metrics(self):
        """
        Calcula las métricas del grupo: trayectoria y bounding box y crea objetos FrameData que asocia a los tiempos en el mapa de frames.
        Llama a los métodos específicos para calcular estas métricas.
        """
        trajectories = self.calc_trajectory()
        bboxes = self.calc_bbox()

        # Crear objetos FrameData para cada tiempo en las trayectorias
        self.frames = {}
        for time, position in trajectories.items():
            bbox = bboxes.get(time)
            self.frames[time] = FrameData.crear(position, bbox)

    def get_current_bbox(self):
        """
        Override para retornar el bbox actual del grupo.
        """
        return getattr(self, 'current_bbox', None)

    def get_trajectory(self):
        """
        Override para retornar la trayectoria del grupo.
        """
        return getattr(self, 'trajectory', [])

    def get_bbox_history(self):
        """
        Override para retornar el historial de bboxes del grupo.
        """
        return getattr(self, 'bbox', [])

    def __str__(self) -> str:
        """
        Representación en cadena del grupo.
        """
        try:
            Persona_ids = [Persona.get_id() for Persona in self.personas]
            trajectory_len = len(self.trajectory) if hasattr(
                self, 'trajectory') and self.trajectory else 0
            bbox_len = len(self.bbox) if hasattr(
                self, 'bbox') and self.bbox else 0
            return f"Group ID: {self.id_Persona}, personas: {Persona_ids}, Trajectory Points: {trajectory_len}, BBox History: {bbox_len}"
        except Exception as e:
            return f"Group ID: {self.id_Persona}, Error: {str(e)}"

    def __repr__(self) -> str:
        """
        Representación técnica del grupo para debugging.
        """
        try:
            trajectory_len = len(getattr(self, 'trajectory', []))
            bbox_len = len(getattr(self, 'bbox', []))
            current_bbox_valid = getattr(
                self, 'current_bbox', None) is not None
            return f"Group(id={self.id_Persona}, personas_count={len(self.personas)}, trajectory_length={trajectory_len}, bbox_history_length={bbox_len}, current_bbox_valid={current_bbox_valid})"
        except Exception as e:
            return f"Group(id={self.id_Persona}, Error: {str(e)})"
