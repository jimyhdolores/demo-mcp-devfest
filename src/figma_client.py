import asyncio
import os

from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

# El servidor MCP de Figma Desktop corre en HTTP en este puerto por defecto
MCP_SERVER_URL = os.getenv("MCP_SERVER_URL", "http://127.0.0.1:3845/mcp")


class FigmaClient:
    def __init__(self, server_url=MCP_SERVER_URL):
        self.server_url = server_url
        self.session = None
        self._client_context = None

    async def __aenter__(self):
        print(f"Connecting to Figma MCP server at {self.server_url}...")

        try:
            # streamablehttp_client devuelve (read, write, cleanup_context)
            self._client_context = streamablehttp_client(self.server_url)
            self.read, self.write, self._cleanup = await self._client_context.__aenter__()

            self.session = ClientSession(self.read, self.write)
            await self.session.__aenter__()
            await self.session.initialize()
            print("MCP session initialized successfully via HTTP.")
            return self
        except ConnectionError as e:
            print(f"Error: Connection to '{self.server_url}' failed.")
            print("Please ensure the Figma desktop app is running and the MCP server is enabled.")
            print(f"Details: {e}")
            raise
        except Exception as e:
            print(f"An unexpected error occurred during client startup: {e}")
            raise

    async def __aexit__(self, exc_type, exc_val, exc_tb):
        print("Closing MCP session...")
        if self.session:
            await self.session.__aexit__(exc_type, exc_val, exc_tb)
        if self._client_context:
            await self._client_context.__aexit__(exc_type, exc_val, exc_tb)
        print("Figma MCP client closed.")

    async def get_ground_truth(self, node_id: str):
        """
        Fetches the ground truth data from Figma for a given node.

        This includes:
        1. Metadata (structure, position, size)
        2. Design variables (colors, fonts)
        3. A screenshot for visual comparison.

        Args:
            node_id: The ID of the Figma node to inspect.

        Returns:
            A dictionary containing the ground truth data.
        """
        if not self.session:
            raise ConnectionError("MCP session is not initialized. Call 'async with FigmaClient() ...'")

        print(f"Fetching ground truth for node: {node_id}")

        try:
            # Concurrently fetch all ground truth data
            tasks = {
                "metadata": self.session.call_tool(
                    "get_metadata", {"nodeId": node_id, "clientLanguages": "typescript,html,scss", "clientFrameworks": "angular"}
                ),
                "variables": self.session.call_tool(
                    "get_variable_defs", {"nodeId": node_id, "clientLanguages": "typescript,html,scss", "clientFrameworks": "angular"}
                ),
                "screenshot": self.session.call_tool("get_screenshot", {"nodeId": node_id}),
            }

            results = await asyncio.gather(*tasks.values(), return_exceptions=True)

            # Process results
            ground_truth = {}
            for i, key in enumerate(tasks.keys()):
                result = results[i]
                if isinstance(result, Exception):
                    print(f"Warning: Tool call '{key}' failed: {result}")
                    ground_truth[key] = None
                else:
                    ground_truth[key] = result

            print("Successfully fetched ground truth data from Figma.")
            return ground_truth

        except Exception as e:
            print(f"An error occurred while fetching ground truth data: {e}")
            # Return a partial or empty dictionary to indicate failure
            return {"metadata": None, "variables": None, "screenshot": None, "error": str(e)}

    async def get_design_context(
        self,
        node_id: str,
        client_frameworks: str = "angular",
        client_languages: str = "typescript,html,scss",
        force_code: bool = False,
    ):
        """
        Obtiene el contexto de diseño completo de un nodo de Figma.
        Esta información se usará posteriormente con Gemini para generar código.

        Args:
            node_id: The ID of the Figma node.
            client_frameworks: Framework(s) being used (e.g., "angular", "react", "vue")
            client_languages: Languages being used (e.g., "typescript,html,scss")
            force_code: Force code generation even if output is large

        Returns:
            El contexto de diseño del MCP server, o None si hay un error.
        """
        if not self.session:
            raise ConnectionError("MCP session is not initialized.")

        print(f"Fetching design context for node {node_id}...")
        print(f"   Framework: {client_frameworks}")
        print(f"   Languages: {client_languages}")

        try:
            tool_params = {
                "nodeId": node_id,
                "clientFrameworks": client_frameworks,
                "clientLanguages": client_languages,
                "forceCode": force_code,
            }
            design_context = await self.session.call_tool("get_design_context", tool_params)

            print("Successfully fetched design context.")
            return design_context

        except Exception as e:
            print(f"An error occurred while fetching design context: {e}")
            return None

    @staticmethod
    def extract_image_names_from_metadata(metadata) -> list:
        """
        Extrae nombres de imágenes del metadata XML de Figma.

        NOTA: Figma proporciona nombres descriptivos SIN extensión de archivo.
        Ejemplo: "funny-jack-russell-dog-running-at-sunset-in-nature-2024-11-02-23-48-09-utc 2"

        Args:
            metadata: Resultado del get_metadata tool

        Returns:
            Lista de nombres de imágenes encontrados (sin extensión)
        """
        import re

        if not metadata:
            return []

        # Convertir metadata a string
        metadata_str = str(metadata)

        # Buscar nombres que parezcan imágenes (contienen palabras descriptivas y fechas UTC)
        # Patrón: name="algo-con-palabras-y-utc [número]"
        pattern = r'name="([^"]*(?:utc|photo|image)[^"]*)"'
        matches = re.findall(pattern, metadata_str, re.IGNORECASE)

        # Filtrar nombres que parecen ser imágenes (contienen guiones y fechas)
        image_names = []
        for name in matches:
            # Excluir nombres que son claramente frames o componentes
            if any(exclude in name.lower() for exclude in ["frame", "group", "vector", "rectangle"]):
                continue
            # Si tiene formato de fecha o "utc" es probablemente una imagen
            if "utc" in name.lower() or re.search(r"\d{4}-\d{2}-\d{2}", name):
                image_names.append(name)

        return sorted(set(image_names))

    @staticmethod
    def get_available_assets(project_path: str = "demo-mcp-figma-angular") -> dict:
        """
        Escanea las carpetas public/images/ y public/svg/ del proyecto Angular
        y extrae información sobre los assets disponibles.

        Args:
            project_path: Ruta al proyecto Angular

        Returns:
            Diccionario con listas de imágenes y SVG disponibles, incluyendo metadatos
        """
        from pathlib import Path

        project_root = Path(project_path)
        images_dir = project_root / "public" / "images"
        svg_dir = project_root / "public" / "svg"

        available_assets = {
            "images": [],
            "svg": [],
            "images_metadata": {},  # Diccionario con info adicional de cada imagen
            "svg_metadata": {},  # Diccionario con info adicional de cada SVG
            "images_path": "images/",
            "svg_path": "svg/",
        }

        # Escanear imágenes
        if images_dir.exists():
            for img_file in images_dir.iterdir():
                if img_file.is_file() and img_file.suffix.lower() in [".jpg", ".jpeg", ".png", ".gif", ".webp"]:
                    filename = img_file.name
                    available_assets["images"].append(filename)

                    # Extraer palabras clave del nombre para ayudar al LLM a mapear
                    name_without_ext = img_file.stem.lower()
                    keywords = [
                        w for w in name_without_ext.replace("-", " ").replace("_", " ").split() if len(w) > 2
                    ]  # Palabras de más de 2 caracteres

                    available_assets["images_metadata"][filename] = {
                        "keywords": keywords,
                        "name_without_ext": name_without_ext,
                        "extension": img_file.suffix,
                    }

        # Escanear SVGs
        if svg_dir.exists():
            for svg_file in svg_dir.iterdir():
                if svg_file.is_file() and svg_file.suffix.lower() == ".svg":
                    filename = svg_file.name
                    available_assets["svg"].append(filename)

                    name_without_ext = svg_file.stem.lower()
                    keywords = [w for w in name_without_ext.replace("-", " ").replace("_", " ").split() if len(w) > 2]

                    available_assets["svg_metadata"][filename] = {"keywords": keywords, "name_without_ext": name_without_ext}

        print(f"\n📦 Available Assets Scanned:")
        print(f"   - Images: {len(available_assets['images'])} files")
        print(f"   - SVG: {len(available_assets['svg'])} files")

        return available_assets

    @staticmethod
    def create_asset_mapping_guide(metadata, available_assets: dict) -> str:
        """
        Crea una guía de mapeo entre las imágenes mencionadas en Figma y los archivos disponibles.

        Args:
            metadata: Metadata de Figma
            available_assets: Diccionario de assets disponibles

        Returns:
            String formateado con instrucciones para el LLM
        """
        figma_images = FigmaClient.extract_image_names_from_metadata(metadata)

        guide = []
        guide.append("# ASSET MAPPING GUIDE")
        guide.append("\n⚠️ IMPORTANT: Figma image names DO NOT match available files exactly.")
        guide.append("Use semantic matching to map Figma image names to available files.\n")

        if figma_images:
            guide.append(f"\n## Images Referenced in Figma Design ({len(figma_images)}):")
            guide.append("(These are descriptive names WITHOUT file extensions)")
            for img_name in figma_images[:10]:  # Limitar a 10 para no exceder tokens
                guide.append(f"  - {img_name}")
            if len(figma_images) > 10:
                guide.append(f"  ... and {len(figma_images) - 10} more")

        if available_assets.get("images"):
            guide.append(f"\n## Available Image Files in public/images/ ({len(available_assets['images'])}):")
            for img_file in sorted(available_assets["images"]):
                metadata_info = available_assets["images_metadata"].get(img_file, {})
                keywords = metadata_info.get("keywords", [])
                keyword_str = ", ".join(keywords[:5]) if keywords else "no keywords"
                guide.append(f"  - {img_file} (keywords: {keyword_str})")

        if available_assets.get("svg"):
            guide.append(f"\n## Available SVG Icons in public/svg/ ({len(available_assets['svg'])}):")
            for svg_file in sorted(available_assets["svg"]):
                guide.append(f"  - {svg_file}")

        guide.append("\n## MAPPING STRATEGY:")
        guide.append("1. Match images by SEMANTIC MEANING (dog → dog/puppy files, cat → cat files, etc.)")
        guide.append("2. Use keywords to find the best match")
        guide.append("3. For people photos, use available portrait images")
        guide.append("4. For SVG icons, match by purpose (animal-print, dog-house, cat, etc.)")
        guide.append('5. Reference files as: src="images/exact-filename.jpg" or src="svg/icon-name.svg"')
        guide.append("\n⚠️ DO NOT invent filenames. Use ONLY files from the lists above.")

        return "\n".join(guide)


async def main():
    """
    Test function to demonstrate the FigmaClient usage.
    """
    try:
        async with FigmaClient() as client:
            print("FigmaClient is active.")
            # Example node ID. Replace with a real one from your Figma file.
            test_node_id = "1:2"
            truth = await client.get_ground_truth(test_node_id)
            print("\nGround Truth Data:")
            print(truth)

    except FileNotFoundError:
        print("\nCould not run test because the MCP server command was not found.")
    except Exception as e:
        print(f"\nAn error occurred during the test run: {e}")


if __name__ == "__main__":
    asyncio.run(main())
