"""
Estado del grafo LangGraph para generación de componentes Angular.
Simplificado para manejo de continuación de respuestas del LLM.
"""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from typing_extensions import TypedDict

# Tipos del dominio
ComponentStatus = Literal["pending", "generating", "completed", "failed"]
GenerationPhase = Literal["header", "hero", "services", "testimonials", "pricing", "team", "footer", "app", "shared"]


class ComponentCode(TypedDict):
    """Código de un componente individual"""

    name: str
    html: str
    typescript: str
    scss: str
    status: ComponentStatus
    token_count: int  # Tokens usados para generar este componente
    retry_count: int


class FigmaGroundTruth(TypedDict):
    """Datos extraídos de Figma"""

    metadata: Any
    variables: Any
    screenshot: str
    design_context: Optional[Any]
    available_assets: Optional[Dict[str, Any]]  # Assets disponibles + metadata
    asset_mapping_guide: Optional[str]  # Guía de mapeo para el LLM


class GenerationState(TypedDict, total=False):
    """Estado del grafo de generación"""

    # Configuración inicial
    session_id: str
    node_id: str
    base_prompt: str
    ground_truth: FigmaGroundTruth

    # Control de generación
    current_phase: GenerationPhase
    phases_to_generate: List[GenerationPhase]
    completed_phases: List[GenerationPhase]

    # Componentes generados
    components: Dict[str, ComponentCode]  # {component_name: ComponentCode}
    app_component: Optional[Dict[str, str]]  # HTML + TypeScript
    shared_styles: Optional[str]  # SCSS compartido

    # Control de iteración
    iteration: int
    max_iterations: int
    target_score: float
    current_score: float

    # Feedback de refinamiento
    refinement_feedback: str

    # Integración
    integration_completed: bool
    files_written: List[str]

    # Metadata
    total_tokens_used: int
    generation_errors: List[str]
    created_at: datetime
    updated_at: datetime


def create_initial_generation_state(
    node_id: str, ground_truth: FigmaGroundTruth, base_prompt: str, max_iterations: int = 3, target_score: float = 0.90
) -> GenerationState:
    """
    Crea el estado inicial para la generación de componentes.

    Args:
        node_id: ID del nodo de Figma
        ground_truth: Datos extraídos de Figma
        base_prompt: Prompt base desde prompt.md
        max_iterations: Máximo de iteraciones de refinamiento
        target_score: Score objetivo de similitud

    Returns:
        Estado inicial del grafo
    """
    import uuid

    now = datetime.now()

    # Lista de componentes a generar en orden
    phases: List[GenerationPhase] = ["header", "hero", "services", "testimonials", "pricing", "team", "footer", "app", "shared"]

    return GenerationState(
        session_id=str(uuid.uuid4()),
        node_id=node_id,
        base_prompt=base_prompt,
        ground_truth=ground_truth,
        current_phase="header",
        phases_to_generate=phases,
        completed_phases=[],
        components={},
        app_component=None,
        shared_styles=None,
        iteration=1,
        max_iterations=max_iterations,
        target_score=target_score,
        current_score=0.0,
        refinement_feedback="",
        integration_completed=False,
        files_written=[],
        total_tokens_used=0,
        generation_errors=[],
        created_at=now,
        updated_at=now,
    )
