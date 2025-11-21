"""
Script para inspeccionar todas las respuestas del Figma MCP Server.
Guarda los resultados en archivos JSON para análisis.
"""

import asyncio
import json
from pathlib import Path

from src.figma_client import FigmaClient


async def inspect_all_mcp_tools(node_id: str = "6080:2907"):
    """
    Llama a todas las tools del MCP Server de Figma y guarda las respuestas.

    Args:
        node_id: ID del nodo de Figma a inspeccionar
    """
    output_dir = Path("output/mcp_inspection")
    output_dir.mkdir(parents=True, exist_ok=True)

    print("\n" + "=" * 80)
    print("INSPECCIÓN COMPLETA DEL FIGMA MCP SERVER")
    print("=" * 80)
    print(f"Node ID: {node_id}")
    print(f"Output Directory: {output_dir}")
    print("=" * 80 + "\n")

    async with FigmaClient() as client:
        results = {}

        # 1. get_metadata - XML con estructura básica
        print("📋 [1/5] Fetching get_metadata...")
        try:
            metadata = await client.session.call_tool("get_metadata", {"nodeId": node_id})
            results["get_metadata"] = {
                "success": True,
                "data": metadata,
                "type": str(type(metadata)),
                "description": "XML con IDs, nombres, tipos, posiciones y tamaños",
            }

            # Guardar en archivo separado
            with open(output_dir / "1_get_metadata.json", "w", encoding="utf-8") as f:
                json.dump(results["get_metadata"], f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ get_metadata: {len(str(metadata))} caracteres")

        except Exception as e:
            results["get_metadata"] = {"success": False, "error": str(e)}
            print(f"❌ get_metadata failed: {e}")

        # 2. get_variable_defs - Variables de diseño
        print("\n🎨 [2/5] Fetching get_variable_defs...")
        try:
            variables = await client.session.call_tool("get_variable_defs", {"nodeId": node_id})
            results["get_variable_defs"] = {
                "success": True,
                "data": variables,
                "type": str(type(variables)),
                "description": "Variables y estilos (colores, tipografía, espaciado)",
            }

            with open(output_dir / "2_get_variable_defs.json", "w", encoding="utf-8") as f:
                json.dump(results["get_variable_defs"], f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ get_variable_defs: {len(str(variables))} caracteres")

        except Exception as e:
            results["get_variable_defs"] = {"success": False, "error": str(e)}
            print(f"❌ get_variable_defs failed: {e}")

        # 3. get_screenshot - Screenshot del nodo
        print("\n📸 [3/5] Fetching get_screenshot...")
        try:
            screenshot = await client.session.call_tool("get_screenshot", {"nodeId": node_id})
            results["get_screenshot"] = {
                "success": True,
                "data_type": str(type(screenshot)),
                "data_length": len(str(screenshot)) if screenshot else 0,
                "description": "Screenshot del nodo (puede ser base64 o URL)",
            }

            # No guardar data completa si es muy grande (screenshot)
            with open(output_dir / "3_get_screenshot.json", "w", encoding="utf-8") as f:
                json.dump(results["get_screenshot"], f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ get_screenshot: {results['get_screenshot']['data_length']} caracteres")

        except Exception as e:
            results["get_screenshot"] = {"success": False, "error": str(e)}
            print(f"❌ get_screenshot failed: {e}")

        # 4. get_design_context - Contexto completo de diseño (con parámetros Angular)
        print("\n🎯 [4/5] Fetching get_design_context...")
        try:
            design_context = await client.session.call_tool(
                "get_design_context",
                {
                    "nodeId": node_id,
                    "clientFrameworks": "angular",
                    "clientLanguages": "typescript,html,scss",
                    "forceCode": False,
                },
            )
            results["get_design_context"] = {
                "success": True,
                "data": design_context,
                "type": str(type(design_context)),
                "description": "Contexto de diseño completo con parámetros Angular (puede incluir código generado)",
            }

            with open(output_dir / "4_get_design_context.json", "w", encoding="utf-8") as f:
                json.dump(results["get_design_context"], f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ get_design_context: {len(str(design_context))} caracteres")

        except Exception as e:
            results["get_design_context"] = {"success": False, "error": str(e)}
            print(f"❌ get_design_context failed: {e}")

        # 5. get_code_connect_map - Mapeo de componentes
        print("\n🔗 [5/5] Fetching get_code_connect_map...")
        try:
            code_connect = await client.session.call_tool("get_code_connect_map", {"nodeId": node_id})
            results["get_code_connect_map"] = {
                "success": True,
                "data": code_connect,
                "type": str(type(code_connect)),
                "description": "Mapeo entre nodos de Figma y componentes de código",
            }

            with open(output_dir / "5_get_code_connect_map.json", "w", encoding="utf-8") as f:
                json.dump(results["get_code_connect_map"], f, indent=2, ensure_ascii=False, default=str)

            print(f"✅ get_code_connect_map: {len(str(code_connect))} caracteres")

        except Exception as e:
            results["get_code_connect_map"] = {"success": False, "error": str(e)}
            print(f"❌ get_code_connect_map failed: {e}")

        # Analizar assets disponibles y crear guía de mapeo
        print("\n" + "=" * 80)
        print("📦 ANALYZING AVAILABLE ASSETS & CREATING MAPPING GUIDE")
        print("=" * 80)

        available_assets = FigmaClient.get_available_assets()
        figma_images = FigmaClient.extract_image_names_from_metadata(results.get("metadata", {}).get("data"))
        mapping_guide = FigmaClient.create_asset_mapping_guide(results.get("metadata", {}).get("data"), available_assets)

        # Guardar análisis de assets
        print("\n💾 Saving asset analysis...")
        assets_file = output_dir / "6_asset_analysis.json"
        assets_data = {
            "figma_image_references": figma_images,
            "available_images": available_assets.get("images", []),
            "available_svg": available_assets.get("svg", []),
            "images_metadata": available_assets.get("images_metadata", {}),
            "svg_metadata": available_assets.get("svg_metadata", {}),
        }

        with open(assets_file, "w", encoding="utf-8") as f:
            json.dump(assets_data, f, indent=2, ensure_ascii=False)
        print(f"✅ Asset analysis saved: {len(figma_images)} Figma refs, {len(available_assets.get('images', []))} available images")

        # Guardar guía de mapeo en texto
        mapping_guide_file = output_dir / "7_asset_mapping_guide.txt"
        with open(mapping_guide_file, "w", encoding="utf-8") as f:
            f.write(mapping_guide)
        print(f"✅ Asset mapping guide saved")

        # Guardar resumen completo
        print("\n💾 Saving complete summary...")
        summary_file = output_dir / "COMPLETE_SUMMARY.json"
        summary_data = {
            **results,
            "asset_analysis": {
                "figma_image_references_count": len(figma_images),
                "available_images_count": len(available_assets.get("images", [])),
                "available_svg_count": len(available_assets.get("svg", [])),
            },
        }
        with open(summary_file, "w", encoding="utf-8") as f:
            json.dump(summary_data, f, indent=2, ensure_ascii=False, default=str)

        print("\n" + "=" * 80)
        print("✅ INSPECCIÓN COMPLETADA")
        print("=" * 80)
        print(f"\nArchivos generados en: {output_dir}/")
        print("- 1_get_metadata.json")
        print("- 2_get_variable_defs.json")
        print("- 3_get_screenshot.json")
        print("- 4_get_design_context.json")
        print("- 5_get_code_connect_map.json")
        print("- 6_asset_analysis.json")
        print("- 7_asset_mapping_guide.txt")
        print("- COMPLETE_SUMMARY.json")
        print("\n" + "=" * 80)

        return results


async def analyze_asset_references(node_id: str = "6080:2907"):
    """
    Analiza si alguna tool del MCP Server menciona assets (imágenes/SVG).
    """
    print("\n🔍 ANÁLISIS DE REFERENCIAS A ASSETS\n")

    async with FigmaClient() as client:
        # Obtener metadata (estructura XML)
        print("Analizando get_metadata...")
        metadata = await client.session.call_tool("get_metadata", {"nodeId": node_id})
        metadata_str = str(metadata)

        # Buscar referencias a imágenes
        image_keywords = ["image", "img", "svg", "png", "jpg", "jpeg", "asset", "fill"]
        found_references = {}

        for keyword in image_keywords:
            if keyword.lower() in metadata_str.lower():
                found_references[keyword] = metadata_str.lower().count(keyword.lower())

        print(f"\n📊 Keywords encontrados en metadata:")
        for keyword, count in found_references.items():
            print(f"   - '{keyword}': {count} ocurrencias")

        # Analizar design_context
        print("\nAnalizando get_design_context...")
        design_context = await client.session.call_tool("get_design_context", {"nodeId": node_id})
        context_str = str(design_context)

        found_in_context = {}
        for keyword in image_keywords:
            if keyword.lower() in context_str.lower():
                found_in_context[keyword] = context_str.lower().count(keyword.lower())

        print(f"\n📊 Keywords encontrados en design_context:")
        for keyword, count in found_in_context.items():
            print(f"   - '{keyword}': {count} ocurrencias")

        return {"metadata_references": found_references, "design_context_references": found_in_context}


if __name__ == "__main__":
    print("\n🚀 Starting Figma MCP Server Inspection\n")

    # Ejecutar inspección completa
    results = asyncio.run(inspect_all_mcp_tools())

    # Analizar referencias a assets
    asset_analysis = asyncio.run(analyze_asset_references())

    print("\n" + "=" * 80)
    print("CONCLUSIÓN SOBRE ASSETS")
    print("=" * 80)
    print("\nEl Figma MCP Server NO proporciona una lista de assets usados.")
    print("Los archivos de imágenes/SVG deben ser:")
    print("1. Exportados manualmente desde Figma")
    print("2. Colocados en public/images/ y public/svg/")
    print("3. Referenciados en el prompt.md para que el LLM los use")
    print("\n" + "=" * 80)
