from typing import List, Tuple, Optional
from metricas.persona import Persona


class PoolPersonas:
    """
    Clase que gestiona el conjunto de personas detectadas en el sistema.
    Mantiene una colección de objetos Persona y proporciona métodos para
    buscar, añadir y gestionar las personas.
    """

    def __init__(self):
        """Inicializa el pool vacío de personas."""
        self.personas: List[Persona] = []

    def add_persona(self, id, id_tiempo_frame: float, position: Tuple[float, float], bbox: Optional[Tuple[float, float, float, float]] = None) -> Persona:
        """
        Crea y añade una nueva persona al pool.

        Args:
            position: Posición inicial (x, y) de la nueva persona
            bbox: Bounding box inicial (x1, y1, x2, y2) de la nueva persona

        Returns:
            La persona creada y añadida al pool
        """
        nueva_persona = Persona(id, id_tiempo_frame, position, bbox)
        nueva_persona.marcar_como_activa()
        self.personas.append(nueva_persona)

    def get_persona_by_id(self, persona_id) -> Optional[Persona]:
        """
        Busca una persona por su ID.

        Args:
            persona_id: ID de la persona a buscar

        Returns:
            La persona encontrada o None si no existe
        """
        for persona in self.personas:
            if persona.get_id() == persona_id:
                return persona
        return None

    def remove_persona(self, persona_id) -> bool:
        """
        Elimina una persona del pool por su ID.

        Args:
            persona_id: ID de la persona a eliminar

        Returns:
            True si se eliminó correctamente, False si no se encontró
        """
        for i, persona in enumerate(self.personas):
            if persona.id_persona == persona_id:
                del self.personas[i]
                return True
        return False

    def get_all_entities(self) -> List[Persona]:
        """
        Retorna una copia de la lista de todas las personas.

        Returns:
            Lista de todas las personas en el pool
        """
        return self.personas.copy()

    def get_count(self) -> int:
        """
        Retorna el número total de personas en el pool.

        Returns:
            Número de personas
        """
        return len(self.personas)

    def add_group(self, group: Persona) -> None:
        """
        Añade una Persona al pool.

        Args:
            group: Grupo a añadir al pool
        """
        self.personas.append(group)

    def get_groups(self) -> List[Persona]:
        """
        Retorna una lista de todas las personas en el pool.

        Returns:
            Lista de personas
        """
        groups = [p for p in self.personas if
                  # Asumiendo que los grupos tienen ID >= 1000
                  int(p.get_id()) >= 1000]
        return groups

    def clear(self) -> None:
        """Elimina todas las personas del pool."""
        self.personas.clear()
