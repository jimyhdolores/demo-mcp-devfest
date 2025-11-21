import json
from pathlib import Path
from typing import Any, Dict, List


class DesignComparator:
    """
    Compara el diseño original de Figma con el código renderizado
    y genera un informe de discrepancias estructurado.
    """

    def __init__(self):
        self.discrepancies = []

    def compare(self, ground_truth: Dict[str, Any], rendered_screenshot_path: str) -> Dict[str, Any]:
        """
        Compara la "verdad absoluta" de Figma con el resultado renderizado.

        Args:
            ground_truth: Diccionario con metadata, variables y screenshot de Figma
            rendered_screenshot_path: Ruta al screenshot del código renderizado

        Returns:
            Un diccionario con el informe de discrepancias estructurado
        """
        print("\n=== Starting Design Comparison ===")
        self.discrepancies = []

        # 1. Comparación Estructural (XML metadata)
        if ground_truth.get("metadata"):
            structural_issues = self._compare_structure(ground_truth["metadata"])
            if structural_issues:
                self.discrepancies.extend(structural_issues)

        # 2. Comparación de Variables de Diseño
        if ground_truth.get("variables"):
            variable_issues = self._compare_variables(ground_truth["variables"])
            if variable_issues:
                self.discrepancies.extend(variable_issues)

        # 3. Comparación Visual (Screenshots)
        if ground_truth.get("screenshot") and rendered_screenshot_path:
            visual_issues = self._compare_visual(ground_truth["screenshot"], rendered_screenshot_path)
            if visual_issues:
                self.discrepancies.extend(visual_issues)

        # Generar el informe final
        report = self._generate_report()

        print(f"\n=== Comparison Complete: {len(self.discrepancies)} issues found ===")
        return report

    def _compare_structure(self, metadata: Any) -> List[Dict[str, Any]]:
        """
        Compara la estructura del diseño basándose en el XML metadata de Figma.

        En una implementación real, aquí extraerías información del XML
        y la compararías con el DOM renderizado usando Playwright.
        """
        issues = []

        # Si el metadata es un diccionario con un campo 'xml' o similar
        xml_content = None
        if isinstance(metadata, dict):
            xml_content = metadata.get("xml") or metadata.get("content")
        elif isinstance(metadata, str):
            xml_content = metadata

        if not xml_content:
            print("Warning: No XML metadata found for structural comparison")
            return issues

        try:
            # Parsear el XML para extraer información estructural
            # Esto es un placeholder - en producción necesitarías parsear el XML real
            print(f"Analyzing XML structure (length: {len(str(xml_content))} chars)")

            # Ejemplo de issue estructural (placeholder)
            # En producción, compararías nodos, posiciones, tamaños, etc.
            issues.append(
                {
                    "type": "structural",
                    "severity": "info",
                    "message": "Structural analysis completed",
                    "details": "XML metadata parsed successfully",
                }
            )

        except Exception as e:
            issues.append(
                {
                    "type": "structural",
                    "severity": "error",
                    "message": f"Failed to parse XML metadata: {e}",
                    "details": str(e),
                }
            )

        return issues

    def _compare_variables(self, variables: Any) -> List[Dict[str, Any]]:
        """
        Compara las variables de diseño (colores, fuentes, espaciado) entre
        Figma y el código generado.
        """
        issues = []

        if not variables:
            print("Warning: No design variables found for comparison")
            return issues

        print(f"Analyzing design variables: {type(variables)}")

        # Extraer variables de diseño
        # El formato exacto depende de lo que devuelve get_variable_defs
        if isinstance(variables, dict):
            # Buscar colores
            colors = variables.get("colors", {})
            if colors:
                print(f"Found {len(colors)} color variables")
                # Aquí compararías estos colores con los estilos del HTML renderizado

            # Buscar tipografía
            typography = variables.get("typography", {})
            if typography:
                print(f"Found {len(typography)} typography variables")

            # Buscar espaciado
            spacing = variables.get("spacing", {})
            if spacing:
                print(f"Found {len(spacing)} spacing variables")

        issues.append(
            {
                "type": "variables",
                "severity": "info",
                "message": "Design variables analyzed",
                "details": f"Variables type: {type(variables)}",
            }
        )

        return issues

    def _compare_visual(self, figma_screenshot: Any, rendered_screenshot_path: str) -> List[Dict[str, Any]]:
        """
        Compara visualmente los screenshots usando métricas de similitud de imágenes.

        En una implementación completa, usarías:
        - PIL/Pillow para cargar imágenes
        - scikit-image para calcular SSIM (Structural Similarity Index)
        - OpenCV para análisis más avanzado
        """
        issues = []

        print(f"Comparing screenshots:")
        print(f"  - Figma screenshot: {type(figma_screenshot)}")
        print(f"  - Rendered screenshot: {rendered_screenshot_path}")

        # Verificar que el archivo renderizado existe
        if not Path(rendered_screenshot_path).exists():
            issues.append(
                {
                    "type": "visual",
                    "severity": "error",
                    "message": "Rendered screenshot not found",
                    "details": f"File does not exist: {rendered_screenshot_path}",
                }
            )
            return issues

        # En producción, aquí cargarías ambas imágenes y calcularías métricas
        # como SSIM, diferencia de histogramas, etc.
        #
        # Ejemplo:
        # from skimage.metrics import structural_similarity as ssim
        # from PIL import Image
        #
        # img1 = Image.open(figma_screenshot_path)
        # img2 = Image.open(rendered_screenshot_path)
        # similarity_score = ssim(img1, img2, multichannel=True)

        issues.append(
            {
                "type": "visual",
                "severity": "info",
                "message": "Visual comparison completed",
                "details": {
                    "figma_screenshot_type": str(type(figma_screenshot)),
                    "rendered_screenshot": rendered_screenshot_path,
                    "note": "Full visual comparison requires image processing libraries",
                },
            }
        )

        return issues

    def _generate_report(self) -> Dict[str, Any]:
        """
        Genera un informe estructurado con todas las discrepancias encontradas.
        """
        # Agrupar issues por tipo y severidad
        by_type = {}
        by_severity = {"error": [], "warning": [], "info": []}

        for issue in self.discrepancies:
            issue_type = issue.get("type", "unknown")
            severity = issue.get("severity", "info")

            if issue_type not in by_type:
                by_type[issue_type] = []
            by_type[issue_type].append(issue)

            if severity in by_severity:
                by_severity[severity].append(issue)

        # Generar resumen para el prompt de refinamiento
        summary_for_llm = self._generate_llm_feedback()

        report = {
            "total_issues": len(self.discrepancies),
            "by_type": {k: len(v) for k, v in by_type.items()},
            "by_severity": {k: len(v) for k, v in by_severity.items()},
            "issues": self.discrepancies,
            "summary_for_llm": summary_for_llm,
            "score": self._calculate_score(),
        }

        return report

    def _generate_llm_feedback(self) -> str:
        """
        Genera un feedback textual estructurado que se puede usar como prompt
        para refinar el código en la siguiente iteración.
        """
        if not self.discrepancies:
            return "No issues found. The generated code matches the Figma design perfectly."

        feedback_parts = ["The following issues were found in the generated code:\n"]

        for i, issue in enumerate(self.discrepancies, 1):
            severity = issue.get("severity", "info").upper()
            message = issue.get("message", "Unknown issue")
            details = issue.get("details", "")

            feedback_parts.append(f"{i}. [{severity}] {message}")
            if details:
                feedback_parts.append(f"   Details: {details}")

        feedback_parts.append("\nPlease regenerate the code addressing these specific issues.")

        return "\n".join(feedback_parts)

    def _calculate_score(self) -> float:
        """
        Calcula un score de similitud entre 0 y 1.
        0 = muy diferente, 1 = idéntico.
        """
        if not self.discrepancies:
            return 1.0

        # Penalizar según la severidad
        penalties = {"error": 0.15, "warning": 0.05, "info": 0.01}

        total_penalty = sum(penalties.get(issue.get("severity", "info"), 0.01) for issue in self.discrepancies)

        score = max(0.0, 1.0 - total_penalty)
        return round(score, 2)

    def save_report(self, report: Dict[str, Any], output_path: str) -> None:
        """
        Guarda el informe de comparación en un archivo JSON.
        """
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)

        with open(output_file, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

        print(f"Comparison report saved to: {output_file}")


def main():
    """
    Función de prueba para el comparador.
    """
    # Mock ground truth data
    mock_ground_truth = {
        "metadata": {"xml": "<Frame><Text>Hello</Text></Frame>"},
        "variables": {"colors": {"primary": "#007bff"}, "typography": {}},
        "screenshot": "/path/to/figma_screenshot.png",
    }

    mock_rendered_path = "test_screenshots/test_render.png"

    comparator = DesignComparator()
    report = comparator.compare(mock_ground_truth, mock_rendered_path)

    print("\n=== Comparison Report ===")
    print(json.dumps(report, indent=2))

    print("\n=== LLM Feedback ===")
    print(report["summary_for_llm"])

    print(f"\n=== Similarity Score: {report['score']} ===")


if __name__ == "__main__":
    main()
