import asyncio
import os
import tempfile
from pathlib import Path

from playwright.async_api import async_playwright


class AngularRenderer:
    """
    Renderiza código Angular en un navegador headless y captura screenshots.
    """

    def __init__(self, output_dir="screenshots"):
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)

    async def render_and_capture(self, code_content: dict, output_filename: str) -> str:
        """
        Renderiza el código generado y captura una screenshot.

        Args:
            code_content: Diccionario con el código generado. Puede contener:
                         - Código simple: {'html': '...', 'css': '...', 'typescript': '...'}
                         - Multi-componente: {'components': {...}, 'app': {...}, 'shared': {...}}
            output_filename: Nombre del archivo de salida para la screenshot.

        Returns:
            Ruta completa al archivo de screenshot generado.
        """
        print(f"Rendering code for screenshot: {output_filename}")

        # Detectar si es multi-componente y combinar el HTML/CSS
        if "components" in code_content:
            html_content, css_content = self._combine_multi_component(code_content)
        else:
            # Extraer el contenido HTML y CSS del código generado (modo simple)
            html_content = self._extract_html(code_content)
            css_content = self._extract_css(code_content)

        # Crear un documento HTML completo
        full_html = self._build_full_html(html_content, css_content)

        # Guardar en un archivo temporal
        with tempfile.NamedTemporaryFile(mode="w", delete=False, suffix=".html", encoding="utf-8") as temp_file:
            temp_file.write(full_html)
            temp_html_path = temp_file.name

        screenshot_path = self.output_dir / output_filename

        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                page = await browser.new_page()

                # Cargar el archivo HTML
                await page.goto(f"file://{temp_html_path}")

                # Esperar a que la página esté completamente cargada
                await page.wait_for_load_state("networkidle")

                # Obtener las dimensiones del contenido
                body = page.locator("body")
                bounding_box = await body.bounding_box()

                if bounding_box:
                    # Ajustar el viewport al tamaño del contenido
                    width = int(bounding_box["width"]) + 40
                    height = int(bounding_box["height"]) + 40
                    await page.set_viewport_size({"width": width, "height": height})

                # Capturar la screenshot
                await page.screenshot(path=str(screenshot_path), full_page=True)
                await browser.close()

            print(f"Screenshot saved to: {screenshot_path}")
            return str(screenshot_path)

        finally:
            # Limpiar el archivo temporal
            try:
                os.unlink(temp_html_path)
            except Exception as e:
                print(f"Warning: Could not delete temporary file {temp_html_path}: {e}")

    def _combine_multi_component(self, code_content: dict) -> tuple[str, str]:
        """
        Combina múltiples componentes en HTML y CSS unificados para renderizado.

        Args:
            code_content: {'components': {...}, 'app': {...}, 'shared': {...}}

        Returns:
            (html_content, css_content)
        """
        # Usar el HTML del app component que ya tiene todos los selectores
        html_content = ""
        if code_content.get("app", {}).get("html"):
            html_content = code_content["app"]["html"]

        # Combinar todos los estilos CSS/SCSS
        css_parts = []

        # 1. Estilos compartidos (variables, tokens)
        if code_content.get("shared", {}).get("scss"):
            css_parts.append("/* === SHARED STYLES === */")
            css_parts.append(code_content["shared"]["scss"])

        # 2. Estilos de cada componente
        for comp_name, comp_data in code_content.get("components", {}).items():
            if comp_data.get("scss"):
                css_parts.append(f"\n/* === {comp_name.upper()} COMPONENT === */")
                css_parts.append(comp_data["scss"])

        css_content = "\n\n".join(css_parts)

        print(f"   📦 Combined {len(code_content.get('components', {}))} components for rendering")
        return html_content, css_content

    def _extract_html(self, code_content: dict) -> str:
        """
        Extrae el contenido HTML del resultado de get_design_context.
        """
        # El formato exacto depende de la respuesta del MCP server
        # Podría ser code_content['html'], code_content['template'], etc.
        if isinstance(code_content, dict):
            # Intentar varias claves posibles
            for key in ["html", "template", "markup", "content"]:
                if key in code_content:
                    return code_content[key]

            # Si no encontramos una clave específica, buscar en 'code' o similar
            if "code" in code_content:
                code = code_content["code"]
                if isinstance(code, dict):
                    return self._extract_html(code)
                return str(code)

        # Si code_content es un string, asumimos que es HTML
        if isinstance(code_content, str):
            return code_content

        # Último recurso: convertir a string
        return str(code_content)

    def _extract_css(self, code_content: dict) -> str:
        """
        Extrae el contenido CSS del resultado de get_design_context.
        """
        if isinstance(code_content, dict):
            # Intentar varias claves posibles
            for key in ["css", "styles", "scss", "styling"]:
                if key in code_content:
                    return code_content[key]

            # Si hay un objeto 'code', buscar dentro
            if "code" in code_content and isinstance(code_content["code"], dict):
                return self._extract_css(code_content["code"])

        return ""

    def _build_full_html(self, html_content: str, css_content: str) -> str:
        """
        Construye un documento HTML completo con el contenido y estilos proporcionados.
        """
        # Si el HTML ya es un documento completo, devolverlo tal cual
        if "<!DOCTYPE" in html_content.upper() or "<HTML" in html_content.upper():
            return html_content

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Rendered Component</title>
    <style>
        body {{
            margin: 0;
            padding: 20px;
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
        }}
        {css_content}
    </style>
</head>
<body>
    {html_content}
</body>
</html>
"""


async def main():
    """
    Función de prueba para el renderizador.
    """
    # Mock data similar a lo que Figma podría devolver
    mock_code = {
        "html": """
        <div class="flex flex-col items-center justify-center min-h-screen bg-gradient-to-br from-blue-50 to-indigo-100">
            <div class="bg-white rounded-lg shadow-xl p-8 max-w-md">
                <h1 class="text-3xl font-bold text-gray-800 mb-4">VetCare</h1>
                <p class="text-gray-600 mb-6">Professional Pet Care & Veterinary Services</p>
                <button class="w-full bg-indigo-600 text-white py-3 px-6 rounded-lg hover:bg-indigo-700 transition-colors">
                    Book Appointment
                </button>
            </div>
        </div>
        """,
        "css": """
        .custom-shadow {
            box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.1);
        }
        """,
    }

    renderer = AngularRenderer(output_dir="test_screenshots")
    try:
        screenshot_path = await renderer.render_and_capture(mock_code, "test_render.png")
        print(f"\n✅ Test render successful!")
        print(f"📸 Screenshot saved at: {screenshot_path}")
    except Exception as e:
        print(f"\n❌ An error occurred during rendering test: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
