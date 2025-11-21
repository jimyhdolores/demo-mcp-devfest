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
                "metadata": self.session.call_tool("get_metadata", {"nodeId": node_id}),
                "variables": self.session.call_tool("get_variable_defs", {"nodeId": node_id}),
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

    async def get_design_context(self, node_id: str):
        """
        Obtiene el contexto de diseño completo de un nodo de Figma.
        Esta información se usará posteriormente con Gemini para generar código.

        Args:
            node_id: The ID of the Figma node.

        Returns:
            El contexto de diseño del MCP server, o None si hay un error.
        """
        if not self.session:
            raise ConnectionError("MCP session is not initialized.")

        print(f"Fetching design context for node {node_id}...")
        try:
            tool_params = {"nodeId": node_id}
            design_context = await self.session.call_tool("get_design_context", tool_params)

            print("Successfully fetched design context.")
            return design_context

        except Exception as e:
            print(f"An error occurred while fetching design context: {e}")
            return None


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
