"""
Main orchestrator usando LangGraph para generación iterativa de componentes Angular.
Estrategia: Generar componentes uno por uno para evitar respuestas incompletas del LLM.
"""

import asyncio
import json
from pathlib import Path

from src.angular_integrator import AngularIntegrator
from src.comparator import DesignComparator
from src.figma_client import FigmaClient
from src.graph_state import FigmaGroundTruth, create_initial_generation_state
from src.langgraph_generator import LangGraphAngularGenerator
from src.renderer import AngularRenderer


async def refinement_loop(
    generator: LangGraphAngularGenerator,
    node_id: str,
    ground_truth: FigmaGroundTruth,
    base_prompt: str,
    max_iterations: int = 3,
    target_score: float = 0.85,
):
    """
    Bucle iterativo de refinamiento usando LangGraph.

    Args:
        generator: Generador LangGraph
        node_id: ID del nodo de Figma
        ground_truth: Datos de verdad absoluta de Figma
        base_prompt: Prompt base desde prompt.md
        max_iterations: Número máximo de iteraciones
        target_score: Score objetivo de similitud (0-1)

    Returns:
        Diccionario con el mejor código generado y su informe
    """
    renderer = AngularRenderer(output_dir="output/screenshots")
    comparator = DesignComparator()

    best_code = None
    best_score = 0.0
    best_report = None

    for iteration in range(1, max_iterations + 1):
        print(f"\n{'=' * 60}")
        print(f"ITERATION {iteration}/{max_iterations}")
        print(f"{'=' * 60}")

        # Crear estado inicial para esta iteración
        state = create_initial_generation_state(
            node_id=node_id, ground_truth=ground_truth, base_prompt=base_prompt, max_iterations=max_iterations, target_score=target_score
        )

        state["iteration"] = iteration

        # Agregar feedback de iteraciones previas
        if iteration > 1 and best_report:
            feedback = best_report["summary_for_llm"]
            state["refinement_feedback"] = (
                f"## PREVIOUS ITERATION FEEDBACK (Iteration {iteration - 1})\n\n"
                f"{feedback}\n\n"
                f"Please address these specific issues in the new version while maintaining "
                f"all other aspects of the design that were correct."
            )

        # Generar todos los componentes usando LangGraph
        print(f"\n🤖 Generating components with LangGraph (iteration {iteration})...")
        final_state = await generator.generate_all_components(state)

        if final_state["generation_errors"]:
            print(f"⚠️  Warnings during generation: {len(final_state['generation_errors'])}")
            for error in final_state["generation_errors"]:
                print(f"   - {error}")

        # Convertir el estado de LangGraph al formato esperado por el renderer
        generated_code = _convert_state_to_code_format(final_state)

        if not generated_code or not generated_code.get("components"):
            print(f"❌ Code generation failed in iteration {iteration}")
            continue

        # Renderizar
        screenshot_filename = f"render_{node_id.replace(':', '-')}_iter{iteration}.png"
        screenshot_path = await renderer.render_and_capture(generated_code, screenshot_filename)
        print(f"✅ Screenshot: {screenshot_path}")

        # Comparar
        report = comparator.compare(ground_truth, screenshot_path)
        score = report["score"]
        print(f"\n📊 Score: {score} (Best so far: {best_score})")
        print(f"🔍 Issues: {report['total_issues']}")

        # Guardar informe
        report_filename = f"output/reports/comparison_{node_id.replace(':', '-')}_iter{iteration}.json"
        comparator.save_report(report, report_filename)

        # Actualizar el mejor resultado
        if score > best_score:
            best_code = generated_code
            best_score = score
            best_report = report
            print(f"✨ New best score: {best_score}")

        # ¿Alcanzamos el objetivo?
        if score >= target_score:
            print(f"\n🎯 Target score reached! ({score} >= {target_score})")
            break

    print(f"\n{'=' * 60}")
    print(f"REFINEMENT COMPLETE")
    print(f"{'=' * 60}")
    print(f"Best Score: {best_score}")
    print(f"Iterations: {iteration}")

    return {
        "code": best_code,
        "score": best_score,
        "report": best_report,
        "iterations": iteration,
    }


def _convert_state_to_code_format(state) -> dict:
    """
    Convierte el estado de LangGraph al formato esperado por el integrador y renderer.

    Args:
        state: Estado final de LangGraph

    Returns:
        Diccionario con formato {components: {name: {html, typescript, scss}}, app: {...}, shared: {...}}
    """
    result = {"components": {}, "app": {}, "shared": {}}

    # Convertir componentes
    for component_name, component_data in state["components"].items():
        if component_data["status"] == "completed":
            result["components"][component_name] = {
                "html": component_data["html"],
                "typescript": component_data["typescript"],
                "scss": component_data["scss"],
            }

    # App component
    if state.get("app_component"):
        result["app"] = state["app_component"]

    # Shared styles
    if state.get("shared_styles"):
        result["shared"]["scss"] = state["shared_styles"]

    return result


async def main():
    """
    Main function to orchestrate the Figma to Angular conversion process using LangGraph.
    """
    try:
        # Inicializar el generador LangGraph
        print("🤖 Initializing LangGraph Angular Generator...")
        generator = LangGraphAngularGenerator()

        # Cargar el prompt base
        base_prompt = generator.load_base_prompt("prompt.md")
        print(f"📄 Base prompt loaded ({len(base_prompt)} characters)")

        # Node ID from the provided Figma URL
        test_node_id = "6080:2907"

        # 1. Fetch Ground Truth from Figma
        print("\n📥 Fetching ground truth from Figma...")
        async with FigmaClient() as figma_client:
            print("\n🚀 FigmaClient is active.")
            figma_data = await figma_client.get_ground_truth(test_node_id)

            # También obtener el design_context completo
            design_context = await figma_client.get_design_context(test_node_id)
            if design_context:
                figma_data["design_context"] = design_context

            print(f"✅ Ground truth data retrieved")

        # Convertir a FigmaGroundTruth
        ground_truth: FigmaGroundTruth = {
            "metadata": figma_data.get("metadata"),
            "variables": figma_data.get("variables"),
            "screenshot": figma_data.get("screenshot", ""),
            "design_context": figma_data.get("design_context"),
        }

        # 2. Start the iterative refinement process using LangGraph
        print("\n🔄 Starting iterative refinement loop with LangGraph...")
        result = await refinement_loop(
            generator=generator,
            node_id=test_node_id,
            ground_truth=ground_truth,
            base_prompt=base_prompt,
            max_iterations=3,
            target_score=0.90,
        )

        # Resultados finales
        print(f"\n{'=' * 60}")
        print(f"FINAL RESULTS")
        print(f"{'=' * 60}")
        print(f"✅ Final Score: {result['score']}")
        print(f"🔢 Total Iterations: {result['iterations']}")

        if result["code"]:
            print(f"📄 Best code generated successfully")

            # Guardar el código en JSON para referencia
            output_dir = Path("output/final_code")
            output_dir.mkdir(parents=True, exist_ok=True)

            code_file = output_dir / f"{test_node_id.replace(':', '-')}_final.json"
            with open(code_file, "w", encoding="utf-8") as f:
                json.dump(result["code"], f, indent=2, ensure_ascii=False)

            print(f"💾 Final code saved to: {code_file}")

            # Integrar automáticamente en el proyecto Angular
            print(f"\n{'=' * 60}")
            print(f"INTEGRATING CODE INTO ANGULAR PROJECT")
            print(f"{'=' * 60}")

            try:
                integrator = AngularIntegrator()

                # Crear backup de archivos existentes
                print("\n📦 Creating backup of existing files...")
                backups = integrator.create_backup()

                # Integrar el código generado
                print("\n🔧 Integrating generated code...")
                written_files = integrator.integrate_code(result["code"], component_name="app")

                print(f"\n{'=' * 60}")
                print(f"INTEGRATION COMPLETE")
                print(f"{'=' * 60}")
                print(f"✅ Files updated:")
                for file_type, file_path in written_files.items():
                    print(f"   - {file_type}: {file_path}")

                if backups:
                    print(f"\n📦 Backups created in: output/backups/")

                print(f"\n🚀 You can now run the Angular project:")
                print(f"   cd demo-mcp-figma-angular")
                print(f"   npm start")

            except Exception as e:
                print(f"\n⚠️  Warning: Could not integrate code into Angular project: {e}")
                print(f"   The code has been saved to: {code_file}")
                print(f"   You can integrate it manually.")

    except FileNotFoundError:
        print("\nExecution failed: The MCP server command was not found.")
        print("Please ensure the Figma MCP server is installed and in your PATH.")
    except Exception as e:
        print(f"\nAn unexpected error occurred in the main orchestration: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

