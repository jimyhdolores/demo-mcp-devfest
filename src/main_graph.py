"""
Grafo principal del sistema de conversión Figma → Angular usando LangGraph.
Punto de entrada definido en langgraph.json para LangGraph Studio.
"""

from src.langgraph_generator import LangGraphAngularGenerator

# Instancia singleton del generador (se crea solo una vez)
_generator_instance = None


def _get_generator() -> LangGraphAngularGenerator:
    """
    Obtiene la instancia singleton del generador.
    Evita reinicializar el retriever en cada petición de LangGraph Studio.
    """
    global _generator_instance
    if _generator_instance is None:
        _generator_instance = LangGraphAngularGenerator()
    return _generator_instance


def create_agent():
    """
    Crea y compila el grafo del generador Angular.
    Esta función es referenciada en langgraph.json.

    Returns:
        Grafo compilado del generador Angular
    """
    # Obtener el generador singleton
    generator = _get_generator()

    # Retornar el grafo ya compilado
    return generator.graph


# Alias para compatibilidad
figma_to_angular_agent = create_agent()
