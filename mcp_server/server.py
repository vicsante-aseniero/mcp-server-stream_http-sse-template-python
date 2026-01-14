import asyncio
import logging
from contextlib import asynccontextmanager

from mcp.server import Server
from mcp.server.sse import SseServerTransport
from mcp.types import Tool, TextContent
from starlette.applications import Starlette
from starlette.requests import Request
from starlette.routing import Route, Mount
import uvicorn

from .weather import Weather

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-server")

# Create weather service
weather_service = Weather()

# Create MCP Server
mcp = Server("mcp-weather-service")

@mcp.list_tools()
async def list_tools() -> list[Tool]:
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
                    "latitude": {
                        "type": "string",
                        "description": "latitude of the location in decimal format"
                    },
                    "longitude": {
                        "type": "string",
                        "description": "longitude of the location in decimal format"
                    }
                },
                "required": ["latitude", "longitude"]
            }
        )
    ]

@mcp.call_tool()
async def call_tool(name: str, arguments: dict) -> list[TextContent]:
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

# Starlette App for SSE
sse = SseServerTransport("/messages")

async def handle_sse(scope, receive, send):
    logger.debug(f"handle_sse called with path: {scope['path']}, method: {scope['method']}")
    
    if scope["method"] == "POST":
        logger.debug("Dispatching to handle_post_message")
        await sse.handle_post_message(scope, receive, send)
        return

    async with sse.connect_sse(
        scope, receive, send
    ) as streams:
        await mcp.run(
            streams[0], streams[1], mcp.create_initialization_options()
        )

from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware

routes = [
    Mount("/sse", app=handle_sse),
]

middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["*"],
    )
]

app = Starlette(debug=True, routes=routes, middleware=middleware)

def run():
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    run()
