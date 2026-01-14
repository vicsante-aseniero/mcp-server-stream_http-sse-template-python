"""
Combined MCP Server supporting both SSE and Streamable HTTP transports
Allows gradual migration from deprecated SSE to recommended Streamable HTTP
"""
import asyncio
import logging
from contextlib import asynccontextmanager
from starlette.applications import Starlette
from starlette.routing import Mount
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from mcp.server.fastmcp import FastMCP
from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from .weather import Weather

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-server-combined")

# Weather service (shared between both transports)
weather_service = Weather()

# ===== SSE Transport (Legacy - Deprecated) =====
logger.info("Initializing SSE transport (deprecated)")
sse_mcp = Server("mcp-weather-service-sse")

@sse_mcp.list_tools()
async def list_tools_sse() -> list[Tool]:
    return [
        Tool(
            name="get_alerts",
            description="Get weather alerts for a US state",
            inputSchema={
                "type": "object",
                "properties": {
                    "state": {
                        "type": "string",
                        "description": "the US state to get alerts for (e.g. CA, NY)"
                    }
                },
                "required": ["state"]
            }
        ),
        Tool(
            name="get_forecast",
            description="Get forecast using latitude and longitude coordinates",
            inputSchema={
                "type": "object",
                "properties": {
                    "latitude": {"type": "string", "description": "latitude in decimal format"},
                    "longitude": {"type": "string", "description": "longitude in decimal format"}
                },
                "required": ["latitude", "longitude"]
            }
        )
    ]

@sse_mcp.call_tool()
async def call_tool_sse(name: str, arguments: dict) -> list[TextContent]:
    if name == "get_alerts":
        state = arguments.get("state")
        if not state:
            raise ValueError("State is required")
        result = await weather_service.get_alerts(state)
        return [TextContent(type="text", text=result)]
    elif name == "get_forecast":
        latitude = arguments.get("latitude")
        longitude = arguments.get("longitude")
        if not latitude or not longitude:
            raise ValueError("Latitude and Longitude are required")
        result = await weather_service.get_forecast(latitude, longitude)
        return [TextContent(type="text", text=result)]
    raise ValueError(f"Unknown tool: {name}")

# SSE transport handler
sse = SseServerTransport("/messages")

async def handle_sse(scope, receive, send):
    logger.debug(f"[SSE] Endpoint: {scope['path']}, method: {scope['method']}")
    logger.warning("SSE transport is deprecated. Please migrate to Streamable HTTP at /mcp")
    
    if scope["method"] == "POST":
        await sse.handle_post_message(scope, receive, send)
        return

    async with sse.connect_sse(scope, receive, send) as streams:
        await sse_mcp.run(streams[0], streams[1], sse_mcp.create_initialization_options())

# ===== Streamable HTTP Transport (Recommended) =====
logger.info("Initializing Streamable HTTP transport (recommended)")
streamable_mcp = FastMCP(
    "mcp-weather-service-streamable",
    stateless_http=True,
    json_response=True
)

@streamable_mcp.tool()
async def get_alerts(state: str) -> str:
    """Get weather alerts for a US state"""
    logger.info(f"[Streamable HTTP] Getting alerts for: {state}")
    return await weather_service.get_alerts(state)

@streamable_mcp.tool()
async def get_forecast(latitude: str, longitude: str) -> str:
    """Get forecast using coordinates"""
    logger.info(f"[Streamable HTTP] Getting forecast for: {latitude}, {longitude}")
    return await weather_service.get_forecast(latitude, longitude)

# ===== Combined Starlette App =====

@asynccontextmanager
async def lifespan(app: Starlette):
    """Manage FastMCP session lifecycle"""
    logger.info("Starting MCP server lifespan")
    async with streamable_mcp.session_manager.run():
        logger.info("Streamable HTTP session manager started")
        yield
    logger.info("Shutting down MCP server")

# CORS middleware configuration
middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id"],  # Required for Streamable HTTP session management
    )
]

# Routes - both transports available
# Note: The streamable HTTP app already defines routes at /mcp, so we include it directly
streamable_app = streamable_mcp.streamable_http_app()

routes = [
    Mount("/sse", app=handle_sse),  # Legacy SSE (deprecated)
] + list(streamable_app.routes)  # Include Streamable HTTP routes directly

app = Starlette(
    debug=True,
    routes=routes,
    middleware=middleware,
    lifespan=lifespan
)

def run():
    """Run combined server with both transports"""
    import uvicorn
    logger.info("=" * 70)
    logger.info("MCP Server running with both transports:")
    logger.info("  - SSE (deprecated):       http://localhost:8000/sse")
    logger.info("  - Streamable HTTP (recommended): http://localhost:8000/mcp")
    logger.info("=" * 70)
    logger.info("Connect via MCP Inspector:")
    logger.info("  npx @modelcontextprotocol/inspector http://localhost:8000/mcp")
    logger.info("=" * 70)
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    run()
