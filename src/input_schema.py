"""
Schema de entrada para el grafo de LangGraph Studio.
Define los parámetros que el usuario puede proporcionar.
"""

from typing_extensions import TypedDict


class InputState(TypedDict, total=False):
    """
    Parámetros de entrada que el usuario puede proporcionar desde LangGraph Studio.
    Todos los campos son opcionales con valores por defecto.
    """

    node_id: str  # ID del nodo de Figma (default: "6080:2907")
    max_iterations: int  # Número máximo de iteraciones de refinamiento (default: 3)
    target_score: float  # Score objetivo de similitud (default: 0.90)

