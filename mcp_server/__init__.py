"""MCP Server Template Package"""

__version__ = "2.0.0"

# Export server modules
from . import server           # Original SSE server
from . import server_streamable  # New Streamable HTTP server
from . import server_combined    # Combined (both transports)
from . import weather

__all__ = ["server", "server_streamable", "server_combined", "weather"]
