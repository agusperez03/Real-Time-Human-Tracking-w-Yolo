from metricas.persona import Persona
from metricas.pool_personas import PoolPersonas
from metricas.groups import Group
import numpy as np

# Este archivo funcionara como "tracker" de grupos ya que es el encargado de crear y asignar entidades a los grupos.
class TrackerGroup:
    """
    Clase que gestiona el tracking de grupos de personas.
    Permite crear grupos, añadir personas y calcular trayectorias y bounding boxes.
    """
    
    def __init__(self, pool: PoolPersonas):
        """Inicializa el tracker de grupos."""
        self.pool = pool

    def _define_groups(self, frame_similarity_threshold: float = 90.0, trajectory_similarity_threshold: float = 400.0) -> list[Group]:
        """
        Define grupos basándose en similitud de frames y trayectorias (dos fases).
        
        Fase 1: Calcula similitud de frames (qué tan frecuente aparecen juntas)
        Fase 2: Para entidades con alta similitud de frames, compara sus trayectorias espaciales
        
        Args:
            frame_similarity_threshold: Porcentaje mínimo de frames compartidos (0-100)
            trajectory_similarity_threshold: Distancia máxima promedio entre trayectorias
            
        Returns:
            Lista de grupos formados
        """
        entities = self.pool.get_all_entities()
        
        if len(entities) < 2:
            return []
        
        # FASE 1: Calcular matriz de similitud de frames
        n_entities = len(entities)
        frame_similarity_matrix = np.zeros((n_entities, n_entities))
        trajectory_similarity_matrix = np.full((n_entities, n_entities), float('inf'))

        for i in range(n_entities):
            for j in range(i + 1, n_entities):
                # Calcular similitud de frames (porcentaje de frames compartidos)
                frame_sim = self._calc_frame_similarity(entities[i], entities[j])
                frame_similarity_matrix[i][j] = frame_sim
                frame_similarity_matrix[j][i] = frame_sim
                
                # FASE 2: Solo si pasan el filtro de frames, calcular similitud de trayectorias
                if frame_sim >= frame_similarity_threshold:
                    traj_sim = self._calc_spatial_trajectory_similarity(entities[i], entities[j])
                    trajectory_similarity_matrix[i][j] = traj_sim
                    trajectory_similarity_matrix[j][i] = traj_sim
        
        # Algoritmo de clustering por componentes conexas
        visited = [False] * n_entities
        groups = []
        
        print(f"Frame similarity matrix:\n{frame_similarity_matrix}")
        print(f"Trajectory similarity matrix:\n{trajectory_similarity_matrix}")
        print(f"Minimo valor de trayectoria en el video: {trajectory_similarity_matrix.min()}")

        for i in range(n_entities):
            if not visited[i]:
                # Encontrar todas las entidades conectadas a esta (usando ambas matrices)
                connected_entities = self._find_connected_entities(
                    i, frame_similarity_matrix, trajectory_similarity_matrix, 
                    frame_similarity_threshold, trajectory_similarity_threshold, visited
                )
                
                # Crear grupo solo si hay más de una entidad
                if len(connected_entities) > 1:
                    # El grupo se creara con los frames de las entidades conectadas
                    group = Group()
                    for entity_idx in connected_entities:
                        group.add_persona(entities[entity_idx])
                    
                    # Calcular trajectory y bbox del grupo después de añadir entidades
                    group.calc_metrics()
                    groups.append(group)
        
        return groups
    
    def _calc_frame_similarity(self, entity1: Persona, entity2: Persona) -> float:
        """
        Calcula el porcentaje de frames compartidos entre dos entidades.
        
        Args:
            entity1, entity2: Entidades a comparar
            
        Returns:
            Porcentaje de frames compartidos (0-100)
        """
        traj1 = entity1.get_trajectory()
        traj2 = entity2.get_trajectory()
        
        if not traj1 or not traj2:
            return 0.0
        
        # Obtener todos los tiempos únicos en ambas trayectorias
        times_1 = set(traj1.keys())
        times_2 = set(traj2.keys())
        
        # Frames compartidos
        intersection_times = times_1.intersection(times_2)
        
        # Total de frames únicos
        total_frames = len(times_1)
        
        if len(intersection_times) == 0:
            return 0.0
        
        # Porcentaje de frames compartidos
        return (len(intersection_times) / total_frames) * 100

    def _calc_spatial_trajectory_similarity(self, entity1: Persona, entity2: Persona, 
                                       threshold: float = 30.0, steepness: float = 0.2) -> float:
        """
        Calcula la similitud espacial con penalización sigmoidea.
        
        Args:
            threshold: Distancia a partir de la cual se penaliza más agresivamente
            steepness: Qué tan agresiva es la penalización (0.05-0.2)
        """
        traj1 = entity1.get_trajectory()
        traj2 = entity2.get_trajectory()
        
        if not traj1 or not traj2:
            return float('inf')
        
        times_1 = set(traj1.keys())
        times_2 = set(traj2.keys())
        intersection_times = times_1.intersection(times_2)
        
        if not intersection_times:
            return float('inf')
        
        distances = []
        for time in intersection_times:
            pos1 = traj1[time]
            pos2 = traj2[time]
            
            # Distancia euclidiana
            distance = np.sqrt((pos1[0] - pos2[0])**2 + (pos1[1] - pos2[1])**2)
            
            # Función sigmoidea para penalización suave pero creciente
            # penalty = 1 + sigmoid((distance - threshold) * steepness)
            sigmoid_value = 1 / (1 + np.exp(-(distance - threshold) * steepness))
            penalty = 1 + sigmoid_value  # penalty entre 1 y 2
            
            penalized_distance = distance * penalty
            distances.append(penalized_distance)
        
        return np.mean(distances)

    def _calc_trajectory_similarity(self, entity1: Persona, entity2: Persona) -> float:
        """
        FUNCIÓN LEGACY - Mantener por compatibilidad pero ya no se usa en el nuevo sistema
        """
        traj1 = entity1.get_trajectory()
        traj2 = entity2.get_trajectory()
        
        if not traj1 or not traj2:
            return float('inf')
        
        # Obtener todos los tiempos únicos en ambas trayectorias
        times_1 = set(traj1.keys())
        times_2 = set(traj2.keys())

        len_1 = len(times_1)
        len_2 = len(times_2)

        max_len = max(len_1, len_2)

        intersection_times = times_1.intersection(times_2)

        if not intersection_times:
            return 100
        
        similarity_percentage = (len(intersection_times) / max_len) * 100

        return 100 - similarity_percentage  # Convertir a distancia (0 = idénticas, 100 = completamente diferentes)



    def _find_connected_entities(self, start_idx: int, frame_similarity_matrix: np.ndarray,
                                trajectory_similarity_matrix: np.ndarray, frame_threshold: float,
                                trajectory_threshold: float, visited: list[bool]) -> list[int]:
        """
        Encuentra entidades conectadas usando ambos criterios: frames compartidos Y similitud espacial.
        
        Args:
            start_idx: Índice de la entidad inicial
            frame_similarity_matrix: Matriz de similitud de frames
            trajectory_similarity_matrix: Matriz de similitud espacial de trayectorias
            frame_threshold: Umbral mínimo para similitud de frames
            trajectory_threshold: Umbral máximo para distancia de trayectorias
            visited: Lista de entidades ya visitadas
            
        Returns:
            Lista de índices de entidades conectadas
        """
        connected = []
        queue = [start_idx]
        visited[start_idx] = True

        while queue:
            current_idx = queue.pop(0)
            connected.append(current_idx)

            # Buscar vecinos no visitados que cumplan AMBOS criterios
            for neighbor_idx in range(len(frame_similarity_matrix)):
                if (not visited[neighbor_idx] and
                    frame_similarity_matrix[current_idx][neighbor_idx] >= frame_threshold and
                    trajectory_similarity_matrix[current_idx][neighbor_idx] <= trajectory_threshold):
                    visited[neighbor_idx] = True
                    queue.append(neighbor_idx)

        return connected

    def _add_persona_to_group(self, persona: Persona, group: Group):
        """Añade una Persona a un grupo específico."""
        group.add_persona(persona)

    def _add_groups(self, groups: list[Group]):
        """
        Añade los grupos al pool de personas.

        Args:
            groups: Lista de grupos a añadir al pool
        """
        for group in groups:
            self.pool.add_group(group)

    def _calculate_trajectory_similarity_threshold(self) -> float:
        """
        Calcula el umbral de similitud basado en el promedio de las dimensiones de las bboxes de las personas en el pool.
        """
        entities = self.pool.get_all_entities()
        if not entities:
            return 400.0  # Valor por defecto si no hay entidades

        # Extraer todas las bboxes de todos los historiales
        all_bboxes = []
        for persona in entities:
            bbox_history = persona.get_bbox_history()
            if bbox_history:
                # Agregar todas las bboxes del historial de esta persona
                all_bboxes.extend(bbox_history.values())
        
        if not all_bboxes:
            return 400.0  # Valor por defecto si no hay bboxes
        
        # Convertir a array numpy para calcular estadísticas
        bbox_array = np.array(all_bboxes)  # Shape: (n_bboxes, 4)
        
        # Calcular dimensiones promedio de las bboxes
        avg_width = np.mean(bbox_array[:, 2] - bbox_array[:, 0])   # x2 - x1
        avg_height = np.mean(bbox_array[:, 3] - bbox_array[:, 1])  # y2 - y1
        
        # Usar la dimensión mayor como base para el threshold
        # Multiplicar por un factor para ser más permisivo (ej: 1.5x el tamaño promedio)
        threshold = max(avg_width, avg_height) * 1.5
        
        print(f"[BACKEND] Dimensiones promedio bbox: {avg_width:.1f}x{avg_height:.1f} → threshold: {threshold:.1f}")
        return threshold

    def create_and_add_groups(self, frame_similarity_threshold: float = 95.0) -> int:
        """
        Método que define grupos usando similitud de frames y trayectorias, y los añade al pool.
        
        Args:
            frame_similarity_threshold: Porcentaje mínimo de frames compartidos (0-100)
            trajectory_similarity_threshold: Distancia máxima promedio entre trayectorias
            
        Returns:
            Número de grupos creados
        """

        trajectory_similarity_threshold = self._calculate_trajectory_similarity_threshold()

        groups = self._define_groups(frame_similarity_threshold, trajectory_similarity_threshold)
        self._add_groups(groups)
        return len(groups)
