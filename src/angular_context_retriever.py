"""
Retriever para obtener contexto del proyecto Angular existente.
Similar a AngularLibraryRetriever pero adaptado para este proyecto.
"""

import logging
import os
from pathlib import Path
from typing import Optional

from langchain_community.document_loaders import DirectoryLoader, TextLoader
from langchain_community.vectorstores import FAISS
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_text_splitters import RecursiveCharacterTextSplitter

logger = logging.getLogger(__name__)


class AngularProjectRetriever:
    """
    Retriever para buscar semánticamente en el proyecto Angular existente.
    Permite al LLM entender la estructura, componentes y estilos actuales.
    """

    _retriever_cache = {}

    def __init__(self, project_path: str = "demo-mcp-figma-angular"):
        """
        Inicializa el retriever para el proyecto Angular.

        Args:
            project_path: Ruta al proyecto Angular
        """
        self.project_path = Path(project_path)
        self.source_path = self.project_path / "src"
        self.retriever = self._get_or_create_retriever()

    def _get_or_create_retriever(self) -> Optional[any]:
        """
        Crea o recupera desde caché un retriever vectorial para el proyecto Angular.

        Returns:
            Retriever o None si hay error
        """
        cache_key = str(self.source_path)

        if cache_key in self._retriever_cache:
            logger.info(f"✅ Retriever found in cache for: {self.source_path}")
            return self._retriever_cache[cache_key]

        logger.info(f"🔍 Creating new retriever for: {self.source_path}")

        if not self.source_path.exists():
            logger.warning(f"⚠️  Source path not found: {self.source_path}. Context will be empty.")
            return None

        try:
            # Cargar documentos desde el proyecto Angular
            loader = DirectoryLoader(
                str(self.source_path),
                glob="**/*",
                loader_cls=lambda p: TextLoader(p, encoding="utf-8"),
                show_progress=False,
                use_multithreading=True,
                recursive=True,
                silent_errors=True,
                exclude=[
                    "**/node_modules/**",
                    "**/dist/**",
                    "**/.angular/**",
                    "**/assets/**",
                    "**/*.spec.ts",
                    "**/*.map",
                ],
            )

            docs = loader.load()

            if not docs:
                logger.warning("⚠️  No documents found in source path. Context will be empty.")
                return None

            logger.info(f"📄 Loaded {len(docs)} documents from Angular project")

            # Dividir documentos en chunks
            text_splitter = RecursiveCharacterTextSplitter(chunk_size=1000, chunk_overlap=200)
            splits = text_splitter.split_documents(docs)

            logger.info(f"✂️  Split into {len(splits)} chunks")

            # Crear embeddings y almacenar en FAISS
            embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001")
            vectorstore = FAISS.from_documents(splits, embeddings)

            # Crear retriever
            retriever = vectorstore.as_retriever(search_kwargs={"k": 5})  # Top 5 resultados
            self._retriever_cache[cache_key] = retriever

            logger.info(f"✅ Retriever created and cached for: {self.source_path}")

            return retriever

        except Exception as e:
            logger.error(f"❌ Error creating retriever for Angular project: {e}")
            return None

    async def search_async(self, query: str) -> str:
        """
        Realiza una búsqueda semántica asíncrona en el proyecto Angular.

        Args:
            query: Query de búsqueda

        Returns:
            Contexto relevante formateado
        """
        if not self.retriever:
            return "⚠️  Angular project retriever not available."

        try:
            # Usar ainvoke para operación asíncrona
            docs = await self.retriever.ainvoke(query)

            if not docs:
                return "No relevant context found in the Angular project."

            # Formatear resultados
            context_parts = []
            for doc in docs:
                source = doc.metadata.get("source", "Unknown")
                content = doc.page_content.strip()
                context_parts.append(f"### Source: {source}\n\n```\n{content}\n```")

            return "\n\n---\n\n".join(context_parts)

        except Exception as e:
            logger.error(f"❌ Error during search in retriever: {e}")
            return f"Error searching Angular project: {e}"

    def search(self, query: str) -> str:
        """
        Versión síncrona de búsqueda semántica (para compatibilidad legacy).
        NOTA: Preferir search_async() en contextos asíncronos.

        Args:
            query: Query de búsqueda

        Returns:
            Contexto relevante formateado
        """
        if not self.retriever:
            return "⚠️  Angular project retriever not available."

        try:
            docs = self.retriever.invoke(query)

            if not docs:
                return "No relevant context found in the Angular project."

            # Formatear resultados
            context_parts = []
            for doc in docs:
                source = doc.metadata.get("source", "Unknown")
                content = doc.page_content.strip()
                context_parts.append(f"### Source: {source}\n\n```\n{content}\n```")

            return "\n\n---\n\n".join(context_parts)

        except Exception as e:
            logger.error(f"❌ Error during search in retriever: {e}")
            return f"Error searching Angular project: {e}"

    def get_existing_components_summary(self) -> str:
        """
        Obtiene un resumen de los componentes existentes en el proyecto.

        Returns:
            Resumen de componentes
        """
        components_dir = self.project_path / "src" / "app" / "components"

        if not components_dir.exists():
            return "No components directory found."

        try:
            components = [d.name for d in components_dir.iterdir() if d.is_dir()]

            if not components:
                return "Components directory is empty."

            summary = f"**Existing Components** ({len(components)} total):\n"
            for comp in components:
                comp_files = list((components_dir / comp).glob("*"))
                file_types = [f.suffix for f in comp_files]
                summary += f"- {comp}: {', '.join(file_types)}\n"

            return summary

        except Exception as e:
            logger.error(f"❌ Error reading components directory: {e}")
            return f"Error reading components: {e}"

    def get_project_structure_summary(self) -> str:
        """
        Obtiene un resumen de la estructura del proyecto Angular.

        Returns:
            Resumen de estructura
        """
        try:
            structure = ["**Angular Project Structure:**\n"]

            # App structure
            app_dir = self.project_path / "src" / "app"
            if app_dir.exists():
                structure.append("- `src/app/`")
                for item in app_dir.iterdir():
                    if item.is_dir():
                        structure.append(f"  - `{item.name}/` (directory)")
                    else:
                        structure.append(f"  - `{item.name}`")

            # Public assets
            public_dir = self.project_path / "public"
            if public_dir.exists():
                structure.append("\n- `public/`")
                for item in public_dir.iterdir():
                    if item.is_dir():
                        count = len(list(item.glob("*")))
                        structure.append(f"  - `{item.name}/` ({count} files)")

            return "\n".join(structure)

        except Exception as e:
            logger.error(f"❌ Error reading project structure: {e}")
            return f"Error reading project structure: {e}"
