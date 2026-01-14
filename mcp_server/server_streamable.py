"""
MCP Server with Streamable HTTP Transport
Uses FastMCP for simplified server implementation
"""
import asyncio
import logging
from mcp.server.fastmcp import FastMCP
from .weather import Weather

# Initialize logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp-server-streamable")

# Create weather service
weather_service = Weather()

# Create FastMCP server with recommended configuration
mcp = FastMCP(
    "mcp-weather-service",
    stateless_http=True,    # Enable stateless mode for scalability
    json_response=True      # Use JSON responses (no SSE streaming)
)

@mcp.tool()
async def get_alerts(state: str) -> str:
    """
    Get weather alerts for a US state
    
    Args:
        state: Two-letter US state code (e.g. "CA", "NY")
        
    Returns:
        Formatted weather alerts text
    """
    logger.info(f"Getting weather alerts for state: {state}")
    return await weather_service.get_alerts(state)

@mcp.tool()
async def get_forecast(latitude: str, longitude: str) -> str:
    """
    Get weather forecast for coordinates
    
    Args:
        latitude: Latitude in decimal format
        longitude: Longitude in decimal format
        
    Returns:
        Formatted 7-day forecast text
    """
    logger.info(f"Getting forecast for: {latitude}, {longitude}")
    return await weather_service.get_forecast(latitude, longitude)

def run():
    """Run the server with Streamable HTTP transport"""
    logger.info("Starting MCP server with Streamable HTTP transport on port 8000")
    logger.info("Connect via: npx @modelcontextprotocol/inspector http://localhost:8000/mcp")
    mcp.run(transport="streamable-http")

if __name__ == "__main__":
    run()
