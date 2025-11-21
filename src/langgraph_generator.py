"""
Generador de código Angular usando LangChain + LangGraph.
Estrategia: Generar componentes uno por uno para evitar respuestas incompletas.
"""

import logging
import os
from pathlib import Path
from typing import Any, Dict, Optional

from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.graph import END, StateGraph

from src.angular_context_retriever import AngularProjectRetriever
from src.graph_state import ComponentCode, GenerationState

load_dotenv()

logger = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO)


class LangGraphAngularGenerator:
    """
    Generador de código Angular usando LangGraph para manejo de componentes individuales
    y continuación automática de respuestas.
    """

    def __init__(self, model_name: str = "gemini-2.5-pro", project_path: str = "demo-mcp-figma-angular"):
        """
        Inicializa el generador con LangChain.

        Args:
            model_name: Modelo de Gemini a usar
            project_path: Ruta al proyecto Angular para contexto
        """
        self.model_name = model_name
        self.project_path = project_path
        self._llm = None
        self._project_retriever = None

        logger.info(f"✅ LangGraph Generator initialized with model: {model_name}")

        # Crear el grafo
        self.graph = self._create_graph()

    @property
    def llm(self):
        """Lazy initialization del LLM."""
        if self._llm is None:
            api_key = os.getenv("GOOGLE_API_KEY")
            if not api_key:
                raise ValueError("GOOGLE_API_KEY no configurada")

            self._llm = ChatGoogleGenerativeAI(
                model=self.model_name,
                temperature=0.2,
            )
            logger.info(f"🔧 LLM initialized: {self.model_name}")
        return self._llm

    @property
    def project_retriever(self):
        """Lazy initialization del retriever."""
        if self._project_retriever is None:
            try:
                self._project_retriever = AngularProjectRetriever(self.project_path)
                logger.info("🔧 Angular project retriever initialized")
            except Exception as e:
                logger.warning(f"⚠️  Could not initialize project retriever: {e}")
                self._project_retriever = None
        return self._project_retriever

    def _create_graph(self) -> Any:
        """
        Crea el grafo de LangGraph para generación de componentes.

        Returns:
            Grafo compilado
        """
        workflow = StateGraph(GenerationState)

        # Nodos del grafo
        workflow.add_node("initialize_state", self._initialize_state)
        workflow.add_node("generate_component", self._generate_single_component)
        workflow.add_node("check_completion", self._check_completion)
        workflow.add_node("integrate_code", self._integrate_code)

        # Flujo del grafo
        workflow.set_entry_point("initialize_state")
        workflow.add_edge("initialize_state", "generate_component")
        workflow.add_edge("generate_component", "check_completion")

        # Decisión: ¿Continuar con el siguiente componente o terminar?
        workflow.add_conditional_edges(
            "check_completion",
            self._should_continue,
            {
                "continue": "generate_component",  # Generar siguiente componente
                "integrate": "integrate_code",  # Todos los componentes completados, integrar
            },
        )

        workflow.add_edge("integrate_code", END)

        return workflow.compile()

    async def _initialize_state(self, state: Dict[str, Any]) -> GenerationState:
        """
        Inicializa el estado completo desde el input del usuario.
        Este nodo transforma el input simple de LangGraph Studio en el estado completo.

        Args:
            state: Input del usuario (puede ser parcial)

        Returns:
            Estado completo inicializado
        """
        from src.figma_client import FigmaClient
        from src.graph_state import create_initial_generation_state

        logger.info("🔧 Initializing state from user input...")

        # Extraer parámetros del input (con defaults)
        node_id = state.get("node_id", "6080:2907")
        max_iterations = state.get("max_iterations", 3)
        target_score = state.get("target_score", 0.90)

        # Obtener ground truth de Figma
        logger.info(f"📥 Fetching ground truth from Figma for node: {node_id}")
        async with FigmaClient() as figma_client:
            figma_data = await figma_client.get_ground_truth(node_id)

            # Obtener design context con parámetros específicos para Angular
            design_context = await figma_client.get_design_context(
                node_id=node_id,
                client_frameworks="angular",
                client_languages="typescript,html,scss",
                force_code=False,
            )
            if design_context:
                figma_data["design_context"] = design_context

            # Obtener assets disponibles y crear guía de mapeo
            available_assets = FigmaClient.get_available_assets(self.project_path)
            asset_mapping_guide = FigmaClient.create_asset_mapping_guide(figma_data.get("metadata"), available_assets)

        ground_truth = {
            "metadata": figma_data.get("metadata"),
            "variables": figma_data.get("variables"),
            "screenshot": figma_data.get("screenshot", ""),
            "design_context": figma_data.get("design_context"),
            "available_assets": available_assets,
            "asset_mapping_guide": asset_mapping_guide,
        }

        # Cargar prompt base
        base_prompt = self.load_base_prompt("prompt.md")

        # Crear estado completo
        initialized_state = create_initial_generation_state(
            node_id=node_id, ground_truth=ground_truth, base_prompt=base_prompt, max_iterations=max_iterations, target_score=target_score
        )

        logger.info(f"✅ State initialized for node {node_id}")

        return initialized_state

    async def _generate_single_component(self, state: GenerationState) -> GenerationState:
        """
        Genera UN componente individual con lógica de continuación si se trunca.

        Args:
            state: Estado actual del grafo

        Returns:
            Estado actualizado con el componente generado
        """
        current_phase = state["current_phase"]
        logger.info(f"\n🎨 Generando componente: {current_phase}")

        try:
            # Construir prompt específico para este componente (ahora es async)
            prompt = await self._build_component_prompt(state, current_phase)

            # Invocar el LLM
            response = await self.llm.ainvoke(prompt)
            full_response = response.content

            # Guardar respuesta inicial
            self._save_component_response(full_response, current_phase, state["iteration"], attempt=1)

            # Verificar si la respuesta está truncada y pedir continuación
            continuation_attempts = 0
            max_continuations = 3

            while self._is_response_truncated(full_response, current_phase) and continuation_attempts < max_continuations:
                continuation_attempts += 1
                logger.info(
                    f"⚠️  Response appears truncated, requesting continuation (attempt {continuation_attempts}/{max_continuations})..."
                )

                continuation_prompt = self._build_continuation_prompt(full_response, current_phase)
                continuation_response = await self.llm.ainvoke(continuation_prompt)

                # Concatenar respuesta
                full_response += "\n" + continuation_response.content

                # Guardar continuación
                self._save_component_response(
                    continuation_response.content, current_phase, state["iteration"], attempt=continuation_attempts + 1
                )

            # Extraer código de la respuesta completa
            component_code = self._extract_component_code(full_response, current_phase)

            # Manejar casos especiales
            if current_phase == "app":
                # Guardar en app_component
                state["app_component"] = component_code
                logger.info(f"✅ App component generado exitosamente")
            elif current_phase == "shared":
                # Guardar solo SCSS en shared_styles
                state["shared_styles"] = component_code.get("scss", "")
                logger.info(f"✅ Shared styles generados exitosamente")
            else:
                # Validar que el código esté completo para componentes normales
                if not self._is_component_complete(component_code):
                    logger.warning(f"⚠️  Component {current_phase} may be incomplete")
                    state["generation_errors"].append(f"{current_phase}: Component code may be incomplete")

                # Actualizar estado
                state["components"][current_phase] = ComponentCode(
                    name=current_phase,
                    html=component_code.get("html", ""),
                    typescript=component_code.get("typescript", ""),
                    scss=component_code.get("scss", ""),
                    status="completed",
                    token_count=len(full_response),
                    retry_count=continuation_attempts,
                )

            # Marcar fase como completada
            state["completed_phases"].append(current_phase)

            logger.info(f"✅ Componente {current_phase} generado exitosamente ({continuation_attempts} continuaciones)")

        except Exception as e:
            logger.error(f"❌ Error generando componente {current_phase}: {e}")
            state["generation_errors"].append(f"{current_phase}: {str(e)}")

        return state

    async def _build_component_prompt(self, state: GenerationState, component_name: str) -> str:
        """
        Construye el prompt para generar un componente específico.
        NOTA: Ahora es async para permitir búsqueda vectorial asíncrona.

        Args:
            state: Estado actual
            component_name: Nombre del componente a generar

        Returns:
            Prompt formateado
        """
        base_prompt = state["base_prompt"]
        ground_truth = state["ground_truth"]
        refinement_feedback = state["refinement_feedback"]

        # Determinar tipo de componente
        is_app_component = component_name == "app"
        is_shared_styles = component_name == "shared"

        # Prompt específico para componente individual
        prompt_parts = [
            "# SYSTEM INSTRUCTIONS",
            base_prompt if not (is_app_component or is_shared_styles) else "",
            "\n---\n",
            "# FIGMA DESIGN DATA",
            f"Node ID: {state['node_id']}",
        ]

        # Agregar datos de Figma al contexto
        if ground_truth.get("metadata"):
            prompt_parts.extend(
                [
                    "\n## Design Metadata (XML Structure):",
                    "```xml",
                    str(ground_truth["metadata"])[:2000],  # Limitar para no exceder tokens
                    "```",
                ]
            )

        if ground_truth.get("variables"):
            prompt_parts.extend(
                [
                    "\n## Design Variables (Colors, Typography, Spacing):",
                    "```json",
                    str(ground_truth["variables"])[:2000],  # Limitar para no exceder tokens
                    "```",
                ]
            )

        if ground_truth.get("design_context"):
            prompt_parts.extend(
                [
                    "\n## Full Design Context:",
                    str(ground_truth["design_context"])[:3000],  # Limitar para no exceder tokens
                ]
            )

        if ground_truth.get("screenshot"):
            prompt_parts.append("\n📸 Screenshot reference is available for visual comparison.")

        # Agregar guía de mapeo de assets (CRÍTICO para evitar nombres inventados)
        if ground_truth.get("asset_mapping_guide"):
            prompt_parts.extend(["\n---\n", ground_truth["asset_mapping_guide"], "\n---\n"])

        # Agregar contexto del proyecto Angular existente
        if self.project_retriever:
            prompt_parts.extend(
                [
                    "\n---\n",
                    "# ANGULAR PROJECT CONTEXT",
                ]
            )

            # Estructura del proyecto
            project_structure = self.project_retriever.get_project_structure_summary()
            if project_structure:
                prompt_parts.extend(["\n## Project Structure:", project_structure])

            # Componentes existentes
            existing_components = self.project_retriever.get_existing_components_summary()
            if existing_components:
                prompt_parts.extend(["\n## Existing Components:", existing_components])

            # Buscar contexto relevante para este componente específico (async)
            search_query = f"Angular component {component_name} structure styles patterns"
            relevant_context = await self.project_retriever.search_async(search_query)
            if relevant_context and "not available" not in relevant_context.lower():
                prompt_parts.extend(
                    [
                        f"\n## Relevant Code Patterns for '{component_name}':",
                        relevant_context[:1500],  # Limitar para no exceder tokens
                    ]
                )

        # Instrucciones específicas según el tipo de componente
        if is_app_component:
            # Componente principal que integra todos los demás
            prompt_parts.extend(
                [
                    "\n---\n",
                    "# TASK: Generate the MAIN APP COMPONENT",
                    "\nGenerate the main app.ts file that imports and uses ALL the previously generated components:",
                    f"\n**Previously generated components**: {', '.join([p for p in state['completed_phases'] if p not in ['app', 'shared']])}",
                    "\n## OUTPUT FORMAT",
                    "### HTML (app.html)",
                    "```html",
                    "<app-header></app-header>",
                    "<main>",
                    "  <app-hero></app-hero>",
                    "  <app-services></app-services>",
                    "  <app-testimonials></app-testimonials>",
                    "  <app-pricing></app-pricing>",
                    "  <app-team></app-team>",
                    "</main>",
                    "<app-footer></app-footer>",
                    "```",
                    "\n### TypeScript (app.ts)",
                    "```typescript",
                    "import { Component } from '@angular/core';",
                    "import { HeaderComponent } from './components/header/header';",
                    "// ... import ALL components",
                    "",
                    "@Component({",
                    "  selector: 'app-root',",
                    "  standalone: true,",
                    "  imports: [HeaderComponent, HeroComponent, ...], // ALL components",
                    "  templateUrl: './app.html',",
                    "  styleUrl: './app.scss',",
                    "})",
                    "export class App {}",
                    "```",
                    "\n### SCSS (app.scss)",
                    "```scss",
                    "// Global app container styles",
                    "```",
                    "\nIMPORTANT:",
                    "- Import ALL 7 components (header, hero, services, testimonials, pricing, team, footer)",
                    "- Add ALL component selectors to the template",
                    "- Add ALL components to the imports array",
                ]
            )
        elif is_shared_styles:
            # Estilos globales
            prompt_parts.extend(
                [
                    "\n---\n",
                    "# TASK: Generate GLOBAL STYLES (styles.scss)",
                    "\nGenerate the complete global styles file with:",
                    "- CSS custom properties (variables) for colors, fonts, spacing",
                    "- Reset/normalize styles",
                    "- Global typography",
                    "- Import of 'Inter Tight' font",
                    "\n## OUTPUT FORMAT",
                    "### SCSS (styles.scss)",
                    "```scss",
                    "// Design tokens",
                    ":root {",
                    "  --primary-color: #ff9900;",
                    "  --black-color: #1b1b1b;",
                    "  --text-color: #575757;",
                    "  --white-color: #ffffff;",
                    "  // ... all design variables",
                    "}",
                    "",
                    "// Reset",
                    "* { margin: 0; padding: 0; box-sizing: border-box; }",
                    "",
                    "// Global styles",
                    "body { font-family: 'Inter Tight', sans-serif; }",
                    "```",
                    "\nIMPORTANT:",
                    "- Define ALL color variables from the Figma design",
                    "- Include complete reset/normalize CSS",
                    "- Import 'Inter Tight' font from Google Fonts",
                    "- NO component-specific styles (those go in component .scss files)",
                ]
            )
        else:
            # Componente normal
            prompt_parts.extend(
                [
                    "\n---\n",
                    f"# TASK: Generate ONLY the '{component_name}' component",
                    f"\nGenerate a complete, production-ready Angular 20 standalone component for: **{component_name}**",
                    "\n## OUTPUT FORMAT",
                    f"## COMPONENT: {component_name}",
                    f"### HTML ({component_name}.html)",
                    "```html",
                    "<!-- Complete HTML here -->",
                    "```",
                    f"### TypeScript ({component_name}.ts)",
                    "```typescript",
                    "// Complete TypeScript here",
                    "```",
                    f"### SCSS ({component_name}.scss)",
                    "```scss",
                    "// Complete SCSS here",
                    "```",
                    "\nIMPORTANT:",
                    "- Generate COMPLETE code for THIS component ONLY",
                    "- Include ALL imports, decorators, and dependencies",
                    "- Match the Figma design EXACTLY using the metadata and variables provided",
                    "- Use proper selector (app-" + component_name + ")",
                    "- Follow Angular 20 best practices",
                    "- 🚫 DO NOT use Tailwind CSS - Generate complete SCSS",
                ]
            )

        if refinement_feedback:
            prompt_parts.extend(["\n---\n", "# REFINEMENT FEEDBACK", refinement_feedback])

        return "\n".join(prompt_parts)

    def _extract_component_code(self, response_text: str, component_name: str) -> Dict[str, str]:
        """
        Extrae HTML, TypeScript y SCSS de la respuesta del LLM.

        Args:
            response_text: Respuesta completa del LLM
            component_name: Nombre del componente (usado para casos especiales)

        Returns:
            Diccionario con html, typescript, scss
        """
        import re

        code = {"html": "", "typescript": "", "scss": ""}

        # Para 'shared', solo extraer SCSS (estilos globales)
        if component_name == "shared":
            scss_match = re.search(r"```scss\n(.*?)\n```", response_text, re.DOTALL | re.IGNORECASE)
            if scss_match:
                code["scss"] = scss_match.group(1).strip()
            return code

        # Para componentes normales, extraer todos los archivos
        # Extraer HTML
        html_match = re.search(r"```html\n(.*?)\n```", response_text, re.DOTALL | re.IGNORECASE)
        if html_match:
            code["html"] = html_match.group(1).strip()

        # Extraer TypeScript
        ts_match = re.search(r"```typescript\n(.*?)\n```", response_text, re.DOTALL | re.IGNORECASE)
        if ts_match:
            code["typescript"] = ts_match.group(1).strip()

        # Extraer SCSS
        scss_match = re.search(r"```scss\n(.*?)\n```", response_text, re.DOTALL | re.IGNORECASE)
        if scss_match:
            code["scss"] = scss_match.group(1).strip()

        return code

    def _save_component_response(self, response_text: str, component_name: str, iteration: int, attempt: int = 1) -> None:
        """
        Guarda la respuesta del LLM para este componente.

        Args:
            response_text: Respuesta del LLM
            component_name: Nombre del componente
            iteration: Número de iteración
            attempt: Número de intento (para continuaciones)
        """
        output_dir = Path("output/llm_responses/components")
        output_dir.mkdir(parents=True, exist_ok=True)

        suffix = f"_attempt{attempt}" if attempt > 1 else ""
        output_file = output_dir / f"{component_name}_iter{iteration}{suffix}.txt"

        with open(output_file, "w", encoding="utf-8") as f:
            f.write(response_text)

        logger.info(f"💾 Response saved: {output_file}")

    def _is_response_truncated(self, response_text: str, component_name: str = "") -> bool:
        """
        Verifica si la respuesta del LLM parece estar truncada.

        Args:
            response_text: Texto de la respuesta
            component_name: Nombre del componente (para casos especiales)

        Returns:
            True si parece truncada, False en caso contrario
        """
        if not response_text:
            return True

        # Caso especial: 'shared' solo necesita SCSS
        if component_name == "shared":
            has_scss = "```scss" in response_text
            if not has_scss:
                logger.info("🔍 Truncation detected: Missing SCSS for shared styles")
                return True
            # Verificar que el bloque SCSS esté completo
            total_backticks = response_text.count("```")
            if total_backticks % 2 != 0:
                logger.info(f"🔍 Truncation detected: Odd number of code blocks ({total_backticks})")
                return True
            return False

        # Para componentes normales, verificar las 3 secciones obligatorias
        has_html = "```html" in response_text
        has_typescript = "```typescript" in response_text
        has_scss = "```scss" in response_text

        if not (has_html and has_typescript and has_scss):
            logger.info(f"🔍 Truncation detected: Missing sections - HTML:{has_html}, TS:{has_typescript}, SCSS:{has_scss}")
            return True

        # Contar todos los bloques ``` (tanto aperturas como cierres)
        total_backticks = response_text.count("```")

        # Debe haber un número par (cada apertura tiene su cierre)
        if total_backticks % 2 != 0:
            logger.info(f"🔍 Truncation detected: Odd number of code blocks ({total_backticks})")
            return True

        # Verificar que el último ``` es un cierre (no una apertura)
        last_backtick_pos = response_text.rfind("```")
        if last_backtick_pos > 0:
            # Contar cuántos ``` hay antes del último
            backticks_before = response_text[:last_backtick_pos].count("```")
            # Si hay un número par antes, el último es apertura (malo)
            if backticks_before % 2 == 0:
                logger.info("🔍 Truncation detected: Last ``` is an opening, not a closing")
                return True

        return False

    def _build_continuation_prompt(self, previous_response: str, component_name: str) -> str:
        """
        Construye un prompt para solicitar la continuación de una respuesta truncada.

        Args:
            previous_response: Respuesta anterior (posiblemente truncada)
            component_name: Nombre del componente

        Returns:
            Prompt para continuación
        """
        return f"""# CONTINUATION REQUEST

You were generating the Angular component '{component_name}' but the response was cut off.

Here's what you generated so far:
---
{previous_response[-1500:]}  # Últimos 1500 caracteres para contexto
---

Please CONTINUE from where you left off. Complete the remaining code blocks:
- If HTML block is incomplete, finish it
- If TypeScript block is incomplete, finish it  
- If SCSS block is incomplete, finish it

DO NOT repeat code already generated. Just continue and complete what's missing.
"""

    def _is_component_complete(self, component_code: Dict[str, str], component_name: str = "") -> bool:
        """
        Verifica si un componente tiene todos sus archivos con contenido válido.

        Args:
            component_code: Diccionario con html, typescript, scss
            component_name: Nombre del componente (para casos especiales)

        Returns:
            True si el componente parece completo
        """
        # Caso especial: shared solo necesita SCSS
        if component_name == "shared":
            if not component_code.get("scss") or len(component_code["scss"]) < 100:
                logger.warning("⚠️  Shared SCSS is missing or too short")
                return False
            return True

        # Verificar que todos los archivos tengan contenido
        if not component_code.get("html") or len(component_code["html"]) < 50:
            logger.warning("⚠️  HTML is missing or too short")
            return False

        if not component_code.get("typescript") or len(component_code["typescript"]) < 100:
            logger.warning("⚠️  TypeScript is missing or too short")
            return False

        if not component_code.get("scss") or len(component_code["scss"]) < 20:
            logger.warning("⚠️  SCSS is missing or too short")
            return False

        # Verificar que el TypeScript tenga decorador @Component
        if "@Component" not in component_code["typescript"]:
            logger.warning("⚠️  TypeScript missing @Component decorator")
            return False

        return True

    async def _check_completion(self, state: GenerationState) -> GenerationState:
        """
        Verifica si hay más componentes por generar.

        Args:
            state: Estado actual

        Returns:
            Estado actualizado
        """
        remaining_phases = [phase for phase in state["phases_to_generate"] if phase not in state["completed_phases"]]

        if remaining_phases:
            # Actualizar al siguiente componente
            state["current_phase"] = remaining_phases[0]
            logger.info(f"📋 Componentes restantes: {len(remaining_phases)}")
        else:
            logger.info("✅ Todos los componentes han sido generados")

        return state

    def _should_continue(self, state: GenerationState) -> str:
        """
        Decide si continuar generando componentes o integrar el código.

        Args:
            state: Estado actual

        Returns:
            "continue" o "integrate"
        """
        remaining_phases = [phase for phase in state["phases_to_generate"] if phase not in state["completed_phases"]]

        if remaining_phases:
            return "continue"
        else:
            return "integrate"

    async def _integrate_code(self, state: GenerationState) -> GenerationState:
        """
        Integra el código generado en el proyecto Angular.

        Args:
            state: Estado con todos los componentes generados

        Returns:
            Estado actualizado con información de integración
        """
        import json
        from pathlib import Path

        from src.angular_integrator import AngularIntegrator

        logger.info("\n" + "=" * 60)
        logger.info("🔧 INTEGRATING CODE INTO ANGULAR PROJECT")
        logger.info("=" * 60)

        try:
            # Convertir componentes al formato esperado
            generated_code = {"components": {}, "app": {}, "shared": {}}

            for component_name, component_data in state["components"].items():
                if component_data["status"] == "completed":
                    generated_code["components"][component_name] = {
                        "html": component_data["html"],
                        "typescript": component_data["typescript"],
                        "scss": component_data["scss"],
                    }

            if state.get("app_component"):
                generated_code["app"] = state["app_component"]

            if state.get("shared_styles"):
                generated_code["shared"]["scss"] = state["shared_styles"]

            # Guardar código en JSON
            output_dir = Path("output/final_code")
            output_dir.mkdir(parents=True, exist_ok=True)

            code_file = output_dir / f"{state['node_id'].replace(':', '-')}_final.json"
            with open(code_file, "w", encoding="utf-8") as f:
                json.dump(generated_code, f, indent=2, ensure_ascii=False)

            logger.info(f"💾 Code saved to: {code_file}")

            # Integrar en el proyecto Angular
            integrator = AngularIntegrator()

            logger.info("📦 Creating backup of existing files...")
            backups = integrator.create_backup()

            logger.info("🔧 Writing files to Angular project...")
            written_files = integrator.integrate_code(generated_code, component_name="app")

            logger.info("\n" + "=" * 60)
            logger.info("✅ INTEGRATION COMPLETE")
            logger.info("=" * 60)
            logger.info(f"Files written: {len(written_files)}")
            for file_type, file_path in written_files.items():
                logger.info(f"   - {file_type}: {file_path}")

            if backups:
                logger.info(f"\n📦 Backups created in: output/backups/")

            # Actualizar estado
            state["integration_completed"] = True
            state["files_written"] = list(written_files.keys())

        except Exception as e:
            logger.error(f"❌ Integration failed: {e}")
            state["generation_errors"].append(f"Integration error: {str(e)}")
            state["integration_completed"] = False

        return state

    async def generate_all_components(self, state: GenerationState) -> Dict[str, Any]:
        """
        Ejecuta el grafo para generar todos los componentes.

        Args:
            state: Estado inicial

        Returns:
            Estado final con todos los componentes generados
        """
        logger.info("\n" + "=" * 60)
        logger.info("🚀 STARTING LANGGRAPH GENERATION")
        logger.info("=" * 60)

        # Ejecutar el grafo
        final_state = await self.graph.ainvoke(state)

        logger.info("\n" + "=" * 60)
        logger.info("✅ LANGGRAPH GENERATION COMPLETE")
        logger.info(f"   Components generated: {len(final_state['completed_phases'])}")
        logger.info(f"   Errors: {len(final_state['generation_errors'])}")
        logger.info("=" * 60)

        return final_state

    def load_base_prompt(self, prompt_file: str = "prompt.md") -> str:
        """
        Carga el prompt base desde un archivo.

        Args:
            prompt_file: Ruta al archivo de prompt

        Returns:
            Contenido del prompt
        """
        prompt_path = Path(prompt_file)
        if not prompt_path.exists():
            logger.warning(f"⚠️  Prompt file {prompt_file} not found")
            return ""

        with open(prompt_path, "r", encoding="utf-8") as f:
            return f.read()
