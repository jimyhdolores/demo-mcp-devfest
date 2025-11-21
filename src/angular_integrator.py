"""
Integrador de código Angular generado al proyecto demo-mcp-figma-angular.
"""

from pathlib import Path
from typing import Any, Dict


class AngularIntegrator:
    """
    Integra el código generado por Gemini en el proyecto Angular.
    """

    def __init__(self, angular_project_path: str = "demo-mcp-figma-angular"):
        self.project_path = Path(angular_project_path)
        self.app_path = self.project_path / "src" / "app"

        # Verificar que el proyecto Angular existe
        if not self.project_path.exists():
            raise ValueError(f"Angular project not found at: {self.project_path}")

        if not self.app_path.exists():
            raise ValueError(f"Angular app directory not found at: {self.app_path}")

    def integrate_code(self, generated_code: Dict[str, Any], component_name: str = "app") -> Dict[str, str]:
        """
        Integra el código generado en el proyecto Angular.
        Soporta tanto código simple como múltiples componentes.

        Args:
            generated_code:
                - Para código simple: {'html': '...', 'typescript': '...', 'scss': '...'}
                - Para multi-componente: {'components': {...}, 'app': {...}, 'shared': {...}}
            component_name: Nombre del componente (default: 'app' para el componente principal)

        Returns:
            Diccionario con las rutas de los archivos escritos
        """
        if not generated_code:
            raise ValueError("No code provided to integrate")

        written_files = {}

        # Detectar si es multi-componente
        if "components" in generated_code:
            written_files = self._integrate_multi_component(generated_code)
        else:
            # Integración simple (código único)
            # 1. Integrar HTML
            if generated_code.get("html"):
                html_path = self._write_html(generated_code["html"], component_name)
                written_files["html"] = str(html_path)

            # 2. Integrar TypeScript
            if generated_code.get("typescript"):
                ts_path = self._write_typescript(generated_code["typescript"], component_name)
                written_files["typescript"] = str(ts_path)

            # 3. Integrar SCSS
            if generated_code.get("scss"):
                scss_path = self._write_scss(generated_code["scss"], component_name)
                written_files["scss"] = str(scss_path)

        return written_files

    def _integrate_multi_component(self, generated_code: Dict[str, Any]) -> Dict[str, str]:
        """
        Integra múltiples componentes en el proyecto Angular.

        Args:
            generated_code: {
                'components': {'header': {...}, 'hero': {...}, ...},
                'app': {'html': '...', 'typescript': '...'},
                'shared': {'scss': '...'}
            }

        Returns:
            Diccionario con todas las rutas escritas
        """
        written_files = {}
        components_dir = self.app_path / "components"
        components_dir.mkdir(exist_ok=True)

        print("\n🏗️  Integrating multiple components...")

        # 1. Integrar cada componente individual
        for comp_name, comp_code in generated_code.get("components", {}).items():
            print(f"\n   📦 Creating component: {comp_name}")

            # Crear directorio del componente
            comp_dir = components_dir / comp_name
            comp_dir.mkdir(exist_ok=True)

            # Escribir archivos del componente
            if comp_code.get("html"):
                html_path = comp_dir / f"{comp_name}.html"
                with open(html_path, "w", encoding="utf-8") as f:
                    f.write(comp_code["html"])
                written_files[f"{comp_name}_html"] = str(html_path)
                print(f"      ✓ {html_path.relative_to(self.project_path)}")

            if comp_code.get("typescript"):
                ts_path = comp_dir / f"{comp_name}.ts"
                cleaned_ts = self._clean_typescript_for_angular(comp_code["typescript"], comp_name)
                with open(ts_path, "w", encoding="utf-8") as f:
                    f.write(cleaned_ts)
                written_files[f"{comp_name}_ts"] = str(ts_path)
                print(f"      ✓ {ts_path.relative_to(self.project_path)}")

            if comp_code.get("scss"):
                scss_path = comp_dir / f"{comp_name}.scss"
                with open(scss_path, "w", encoding="utf-8") as f:
                    f.write(comp_code["scss"])
                written_files[f"{comp_name}_scss"] = str(scss_path)
                print(f"      ✓ {scss_path.relative_to(self.project_path)}")

        # 2. Integrar el componente principal (app)
        if generated_code.get("app"):
            print(f"\n   📦 Updating main app component")
            app_code = generated_code["app"]

            if app_code.get("html"):
                html_path = self._write_html(app_code["html"], "app")
                written_files["app_html"] = str(html_path)

            if app_code.get("typescript"):
                ts_path = self._write_typescript(app_code["typescript"], "app")
                written_files["app_ts"] = str(ts_path)

        # 3. Integrar estilos compartidos
        if generated_code.get("shared", {}).get("scss"):
            print(f"\n   📦 Creating shared styles")
            styles_path = self.project_path / "src" / "styles.scss"
            with open(styles_path, "w", encoding="utf-8") as f:
                f.write(generated_code["shared"]["scss"])
            written_files["shared_scss"] = str(styles_path)
            print(f"      ✓ {styles_path.relative_to(self.project_path)}")

        print(f"\n✅ Multi-component integration complete!")
        print(f"   - Components: {len(generated_code.get('components', {}))}")
        print(f"   - Files written: {len(written_files)}")

        return written_files

    def _write_html(self, html_content: str, component_name: str) -> Path:
        """
        Escribe el contenido HTML en el archivo del componente.
        """
        html_file = self.app_path / f"{component_name}.html"

        # Limpiar el HTML (remover DOCTYPE y tags html/body si existen)
        cleaned_html = self._clean_html_for_angular(html_content)

        with open(html_file, "w", encoding="utf-8") as f:
            f.write(cleaned_html)

        print(f"✅ HTML written to: {html_file}")
        return html_file

    def _write_typescript(self, ts_content: str, component_name: str) -> Path:
        """
        Escribe el contenido TypeScript en el archivo del componente.
        """
        ts_file = self.app_path / f"{component_name}.ts"

        # Si el código TypeScript no tiene la estructura completa del componente,
        # intentar extraer solo la clase o usar el contenido tal cual
        cleaned_ts = self._clean_typescript_for_angular(ts_content, component_name)

        with open(ts_file, "w", encoding="utf-8") as f:
            f.write(cleaned_ts)

        print(f"✅ TypeScript written to: {ts_file}")
        return ts_file

    def _write_scss(self, scss_content: str, component_name: str) -> Path:
        """
        Escribe el contenido SCSS en el archivo del componente.
        """
        scss_file = self.app_path / f"{component_name}.scss"

        with open(scss_file, "w", encoding="utf-8") as f:
            f.write(scss_content)

        print(f"✅ SCSS written to: {scss_file}")
        return scss_file

    def _clean_html_for_angular(self, html_content: str) -> str:
        """
        Limpia el HTML para que sea compatible con Angular template.

        - Remueve DOCTYPE
        - Remueve tags <html>, <head>, <body>
        - Extrae solo el contenido del body
        """
        import re

        # Remover comentarios HTML excesivos si existen
        html_content = re.sub(r"<!--.*?-->", "", html_content, flags=re.DOTALL)

        # Si es un documento HTML completo, extraer solo el contenido del body
        body_match = re.search(r"<body[^>]*>(.*?)</body>", html_content, re.DOTALL | re.IGNORECASE)
        if body_match:
            html_content = body_match.group(1).strip()
        else:
            # Si no hay body, remover DOCTYPE y tags html/head
            html_content = re.sub(r"<!DOCTYPE[^>]*>", "", html_content, flags=re.IGNORECASE)
            html_content = re.sub(r"<html[^>]*>|</html>", "", html_content, flags=re.IGNORECASE)
            html_content = re.sub(r"<head>.*?</head>", "", html_content, flags=re.DOTALL | re.IGNORECASE)
            html_content = re.sub(r"<body[^>]*>|</body>", "", html_content, flags=re.IGNORECASE)

        return html_content.strip()

    def _clean_typescript_for_angular(self, ts_content: str, component_name: str) -> str:
        """
        Limpia y ajusta el código TypeScript para el componente Angular.

        Si el código generado no tiene la estructura correcta del componente,
        intenta ajustarlo o devolverlo tal cual.
        """
        import re

        # Si el código ya tiene @Component decorator, asumimos que está bien formado
        if "@Component" in ts_content:
            # Verificar que tenga las rutas correctas de template y styles
            ts_content = re.sub(r"templateUrl:\s*['\"].*?['\"]", f"templateUrl: './{component_name}.html'", ts_content, flags=re.IGNORECASE)
            ts_content = re.sub(r"styleUrl:\s*['\"].*?['\"]", f"styleUrl: './{component_name}.scss'", ts_content, flags=re.IGNORECASE)
            # También soportar styleUrls (plural)
            ts_content = re.sub(r"styleUrls:\s*\[[^\]]*\]", f"styleUrl: './{component_name}.scss'", ts_content, flags=re.IGNORECASE)

            return ts_content

        # Si no tiene @Component, podría ser solo la clase
        # En ese caso, construir el componente completo
        if "export class" in ts_content and "@Component" not in ts_content:
            # Extraer el nombre de la clase
            class_match = re.search(r"export class (\w+)", ts_content)
            class_name = class_match.group(1) if class_match else "App"

            # Construir el componente completo
            full_component = f"""import {{ Component }} from '@angular/core';

@Component({{
  selector: 'app-root',
  standalone: true,
  imports: [],
  templateUrl: './{component_name}.html',
  styleUrl: './{component_name}.scss',
}})
{ts_content}
"""
            return full_component

        # Si no tiene estructura reconocible, devolver tal cual con advertencia
        print(f"⚠️  Warning: TypeScript code structure not recognized. Writing as-is.")
        return ts_content

    def create_backup(self, component_name: str = "app") -> Dict[str, Path]:
        """
        Crea un backup de los archivos existentes antes de sobrescribirlos.

        Returns:
            Diccionario con las rutas de los archivos de backup
        """
        backup_dir = Path("output/backups")
        backup_dir.mkdir(parents=True, exist_ok=True)

        backups = {}
        timestamp = __import__("datetime").datetime.now().strftime("%Y%m%d_%H%M%S")

        for ext in ["html", "ts", "scss"]:
            source_file = self.app_path / f"{component_name}.{ext}"
            if source_file.exists():
                backup_file = backup_dir / f"{component_name}_{timestamp}.{ext}"
                import shutil

                shutil.copy2(source_file, backup_file)
                backups[ext] = backup_file
                print(f"📦 Backup created: {backup_file}")

        return backups


def main():
    """
    Función de prueba del integrador.
    """
    # Mock code para testing
    mock_code = {
        "html": """
<div class="container">
  <h1>VetCare Landing Page</h1>
  <p>Generated by Gemini</p>
</div>
""",
        "typescript": """
export class App {
  title = 'vetcare-landing-page';
  
  ngOnInit() {
    console.log('VetCare component initialized');
  }
}
""",
        "scss": """
.container {
  max-width: 1200px;
  margin: 0 auto;
  padding: 20px;
}

h1 {
  color: #FF6B35;
  font-size: 2.5rem;
}
""",
    }

    try:
        integrator = AngularIntegrator()

        print("\n=== Creating Backup ===")
        backups = integrator.create_backup()

        print("\n=== Integrating Code ===")
        written_files = integrator.integrate_code(mock_code)

        print("\n=== Integration Complete ===")
        print(f"Files written: {list(written_files.keys())}")
        print(f"Backups created: {list(backups.keys())}")

    except Exception as e:
        print(f"❌ Integration failed: {e}")
        import traceback

        traceback.print_exc()


if __name__ == "__main__":
    main()
