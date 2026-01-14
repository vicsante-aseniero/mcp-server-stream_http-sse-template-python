# Implementation Plan: MCP Streamable HTTP Migration

**Project**: MCP Server Template (Python)  
**Version**: 2.0  
**Date**: December 17, 2025

---

## Overview

This implementation plan provides detailed technical guidance for migrating the MCP Server Template from SSE transport to Streamable HTTP transport, including SDK upgrade from 1.14.0 to 1.24.0.

---

## Prerequisites

### System Requirements
- Python 3.13+
- `uv` package manager (or `pip`)
- Docker (optional, for containerized deployment)
- MCP Inspector for testing

### Knowledge Requirements
- Understanding of async Python programming
- Familiarity with Starlette framework
- Basic understanding of MCP protocol
- Git version control

---

## Implementation Phases

## Phase 1: SDK Upgrade

### 1.1 Update Dependencies

**File**: [`pyproject.toml`](file:///home/sante8wsl/projects/sante8hub/python/mcp-server-template/pyproject.toml)

```diff
[project]
name = "mcp-server-template"
version = "0.1.0"
description = "A Python MCP Server Template for Weather"
readme = "README.md"
requires-python = ">=3.13"
dependencies = [
-    "mcp>=1.0.0",
+    "mcp>=1.24.0",
    "httpx>=0.27.0",
    "starlette>=0.45.3",
    "uvicorn>=0.34.0",
    "python-dotenv>=1.0.1",
]
```

**Commands**:
```bash
cd /home/sante8wsl/projects/sante8hub/python/mcp-server-template
source .venv/bin/activate
uv pip install --upgrade mcp
pip show mcp  # Verify version 1.24.0
```

### 1.2 Verify Compatibility

**Test existing SSE implementation**:
```bash
python -m mcp_server.server
```

**Test with MCP Inspector**:
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

**Expected Result**: Server runs without errors, tools are visible in Inspector

---

## Phase 2: Streamable HTTP Implementation

### 2.1 Create New Server Module

**File**: `mcp_server/server_streamable.py` (NEW)

```python
"""
MCP Server with Streamable HTTP Transport
Uses FastMCP for simplified server implementation
"""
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
def get_alerts(state: str) -> str:
    """
    Get weather alerts for a US state
    
    Args:
        state: Two-letter US state code (e.g. "CA", "NY")
        
    Returns:
        Formatted weather alerts text
    """
    logger.info(f"Getting weather alerts for state: {state}")
    import asyncio
    return asyncio.run(weather_service.get_alerts(state))

@mcp.tool()
def get_forecast(latitude: str, longitude: str) -> str:
    """
    Get weather forecast for coordinates
    
    Args:
        latitude: Latitude in decimal format
        longitude: Longitude in decimal format
        
    Returns:
        Formatted 7-day forecast text
    """
    logger.info(f"Getting forecast for: {latitude}, {longitude}")
    import asyncio
    return asyncio.run(weather_service.get_forecast(latitude, longitude))

def run():
    """Run the server with Streamable HTTP transport"""
    logger.info("Starting MCP server with Streamable HTTP transport")
    mcp.run(transport="streamable-http")

if __name__ == "__main__":
    run()
```

### 2.2 Create Dual-Transport Server (Transition Period)

**File**: `mcp_server/server_combined.py` (NEW)

```python
"""
Combined server supporting both SSE and Streamable HTTP transports
Allows gradual migration from SSE to Streamable HTTP
"""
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

# Weather service (shared)
weather_service = Weather()

# ===== SSE Transport (Legacy) =====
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
    logger.debug(f"SSE endpoint: {scope['path']}, method: {scope['method']}")
    
    if scope["method"] == "POST":
        await sse.handle_post_message(scope, receive, send)
        return

    async with sse.connect_sse(scope, receive, send) as streams:
        await sse_mcp.run(streams[0], streams[1], sse_mcp.create_initialization_options())

# ===== Streamable HTTP Transport (Recommended) =====
streamable_mcp = FastMCP(
    "mcp-weather-service-streamable",
    stateless_http=True,
    json_response=True
)

@streamable_mcp.tool()
def get_alerts(state: str) -> str:
    """Get weather alerts for a US state"""
    logger.info(f"[Streamable] Getting alerts for: {state}")
    import asyncio
    return asyncio.run(weather_service.get_alerts(state))

@streamable_mcp.tool()
def get_forecast(latitude: str, longitude: str) -> str:
    """Get forecast using coordinates"""
    logger.info(f"[Streamable] Getting forecast for: {latitude}, {longitude}")
    import asyncio
    return asyncio.run(weather_service.get_forecast(latitude, longitude))

# ===== Combined Starlette App =====

@asynccontextmanager
async def lifespan(app: Starlette):
    """Manage FastMCP session lifecycle"""
    async with streamable_mcp.session_manager.run():
        yield

# CORS middleware configuration
middleware = [
    Middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
        allow_headers=["*"],
        expose_headers=["Mcp-Session-Id"],  # Required for Streamable HTTP
    )
]

# Routes
routes = [
    Mount("/sse", app=handle_sse),                           # Legacy SSE
    Mount("/mcp", app=streamable_mcp.streamable_http_app()), # Recommended
]

app = Starlette(
    debug=True,
    routes=routes,
    middleware=middleware,
    lifespan=lifespan
)

def run():
    """Run combined server"""
    import uvicorn
    logger.info("Starting combined server: SSE at /sse, Streamable HTTP at /mcp")
    uvicorn.run(app, host="0.0.0.0", port=8000)

if __name__ == "__main__":
    run()
```

### 2.3 Update Package Entry Point

**File**: `mcp_server/__init__.py`

```python
"""MCP Server Template Package"""

__version__ = "2.0.0"

# Export server modules
from . import server          # Original SSE server
from . import server_streamable  # New Streamable HTTP server
from . import server_combined    # Combined (transition)
from . import weather

__all__ = ["server", "server_streamable", "server_combined", "weather"]
```

---

## Phase 3: Configuration Updates

### 3.1 Update Dockerfile

**File**: [`Dockerfile`](file:///home/sante8wsl/projects/sante8hub/python/mcp-server-template/Dockerfile)

```diff
# Use an official Python runtime as a parent image
FROM python:3.13-slim

# Set the working directory in the container
WORKDIR /app

# Copy the current directory contents into the container at /app
COPY . /app

# Install any needed packages specified in pyproject.toml
RUN pip install --no-cache-dir -e .

# Make port 8000 available to the world outside this container
EXPOSE 8000

# Run server.py when the container launches
+# Options: server (SSE), server_streamable (Streamable HTTP), server_combined (both)
+ENV MCP_SERVER_MODULE=server_combined
-CMD ["uvicorn", "mcp_server.server:app", "--host", "0.0.0.0", "--port", "8000"]
+CMD python -m mcp_server.${MCP_SERVER_MODULE}
```

### 3.2 Update docker-compose.yml (Optional)

```yaml
version: '3.8'

services:
  mcp-server:
    build: .
    ports:
      - "8000:8000"
    environment:
      - MCP_SERVER_MODULE=server_combined  # Change to server_streamable after migration
    restart: unless-stopped
```

---

## Phase 4: Testing Implementation

### 4.1 Unit Tests (Future Enhancement)

**File**: `tests/test_streamable.py` (NEW)

```python
import pytest
from mcp_server.server_streamable import mcp, get_alerts, get_forecast

def test_get_alerts():
    """Test get_alerts tool"""
    result = get_alerts("CA")
    assert isinstance(result, str)
    assert len(result) > 0

def test_get_forecast():
    """Test get_forecast tool"""
    result = get_forecast("37.7749", "-122.4194")
    assert isinstance(result, str)
    assert len(result) > 0

# Add more tests as needed
```

### 4.2 Integration Testing

**Manual Test Script**: `test_endpoints.sh`

```bash
#!/bin/bash
# Test both SSE and Streamable HTTP endpoints

SERVER_URL="http://localhost:8000"

echo "Testing SSE endpoint..."
curl -i $SERVER_URL/sse
echo ""

echo "Testing Streamable HTTP endpoint..."
curl -i -X POST $SERVER_URL/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/list"}'
echo ""

echo "Testing CORS..."
curl -i -X OPTIONS $SERVER_URL/mcp \
  -H "Origin: http://localhost:3000" \
  -H "Access-Control-Request-Method: POST"
```

---

## Phase 5: Documentation Updates

### 5.1 README.md Updates

**File**: [`README.md`](file:///home/sante8wsl/projects/sante8hub/python/mcp-server-template/README.md)

Add section:

```markdown
## Usage

### Streamable HTTP (Recommended)

Connect via MCP Inspector:
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

### SSE Transport (Deprecated)

Legacy connection method:
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

> **Note**: SSE transport is deprecated and will be removed in version 3.0.
> Please migrate to Streamable HTTP.
```

### 5.2 Create Migration Guide

**File**: `MIGRATION-GUIDE.md` (NEW)

```markdown
# Migration Guide: SSE to Streamable HTTP

## For Users/Clients

### Connection URL Change

**Before** (SSE):
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

**After** (Streamable HTTP):
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

### Tool Compatibility

All tools remain unchanged:
- `get_alerts(state)`
- `get_forecast(latitude, longitude)`

### Timeline

- **Now**: Both endpoints available
- **4 weeks**: SSE marked deprecated
- **8 weeks**: SSE removed

## For Developers

See `server_streamable.py` for implementation details.
```

---

## Verification Checklist

### Pre-Deployment
- [ ] MCP SDK version confirmed: 1.24.0
- [ ] All tests pass
- [ ] Both endpoints functional
- [ ] MCP Inspector connects to both endpoints
- [ ] Docker builds successfully
- [ ] Documentation updated

### Post-Deployment
- [ ] Server starts without errors
- [ ] Tools accessible via both transports
- [ ] No performance regressions
- [ ] Logs show correct endpoint usage
- [ ] Monitoring dashboards updated

---

## Rollback Procedure

If critical issues arise:

```bash
# Revert to previous version
git revert HEAD
docker build -t mcp-server-python:rollback .
docker run -p 8000:8000 mcp-server-python:rollback
```

---

## Support and Troubleshooting

### Common Issues

**Issue**: Tools not appearing in MCP Inspector
- **Solution**: Check CORS headers, verify `Mcp-Session-Id` in `expose_headers`

**Issue**: 404 errors on `/mcp`
- **Solution**: Verify FastMCP `streamable_http_app()` is mounted correctly

**Issue**: Performance degradation
- **Solution**: Enable `stateless_http=True` and `json_response=True`

---

## Next Steps

1. Review and approve this implementation plan
2. Begin Phase 1: SDK Upgrade
3. Complete Phase 2: Streamable HTTP implementation
4. Execute thorough testing
5. Deploy with parallel endpoints
6. Monitor and iterate
