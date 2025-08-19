from typing import List, Optional, Tuple
from pydantic import BaseModel


class FrameData(BaseModel):
    """
    Clase que representa los datos de un frame para una persona.

    Contiene la posición, bounding box opcional, si está activa y el tiempo del frame.
    """
    position: Tuple[float,
                    float]
    bbox: Optional[Tuple[float, float, float, float]] = None
    movimiento: bool = True
    angulo: float = 0.0

    @classmethod
    def crear(
        cls,
        position: Tuple[float, float],
        bbox: Optional[Tuple[float, float, float, float]] = None,
        movimiento: bool = True,
        angulo: float = 0.0
    ) -> "FrameData":
        """Fábrica cómoda que delega en el constructor validado de Pydantic."""
        return cls(
            position=position,
            bbox=bbox,
            movimiento=movimiento,
            angulo=angulo,
        )

    def get_position(self) -> Tuple[float, float]:
        """
        Retorna la posición del frame.

        Returns:
            Tupla (x, y) con la posición
        """
        return self.position

    def get_bbox(self) -> Optional[Tuple[float, float, float, float]]:
        """
        Retorna el bounding box del frame.

        Returns:
            Tupla (x1, y1, x2, y2) con las coordenadas del bounding box o None si no está definido
        """
        return self.bbox

    def get_movimiento(self) -> bool:
        """
        Indica si la persona está en movimiento en este frame.

        Returns:
            True si está en movimiento, False si está quieta
        """
        return self.movimiento

    def get_angulo(self) -> float:
        """
        Retorna el ángulo de movimiento de la persona en este frame.

        Returns:
            Ángulo en radianes
        """
        return self.angulo

    def set_movimiento(self, movimiento: bool) -> None:
        """
        Actualiza el estado de movimiento de la persona en este frame.

        Args:
            movimiento: True si está en movimiento, False si está quieta
        """
        self.movimiento = movimiento

    def set_angulo(self, angulo: float) -> None:
        """
        Actualiza el ángulo de movimiento de la persona en este frame.

        Args:
            angulo: Nuevo ángulo
        """
        self.angulo = angulo
