# PRD: MCP Server Template (Python)

## 1. Overview
This project provides a comprehensive template for building **Model Context Protocol (MCP)** servers in Python. It mirrors the functionality of a reference Rust implementation but adopts Python-native standards (SSE transport, asyncio) to serve as a robust starting point for Python developers.

## 2. Objectives
-   **Functionality**: Replicate "Weather Service" capabilities (Alerts, Forecasts) using NWS API.
-   **Transport**: Implement standard MCP HTTP Transport (SSE) using `starlette`.
-   **Deployment**: Provide production-ready Docker and Docker Compose configurations.
-   **Developer Experience**: Ensure compatibility with MCP Inspector and standard tooling.

## 3. Product Architecture

### 3.1 Technology Stack
-   **Language**: Python 3.13+
-   **Framework**: `starlette` (ASGI) + `uvicorn`
-   **Network**: `httpx` (Async HTTP client)
-   **MCP SDK**: `mcp` (Official Python SDK)
-   **Package Standard**: `pyproject.toml` (Standard flat layout)

### 3.2 Transport Decision: SSE
**Architecture**: Server-Sent Events (SSE)
-   **Rationale**: The official MCP Python SDK prioritizes SSE for HTTP transport over simple JSON-RPC POST (used in the Rust reference). This ensures broader compatibility with MCP clients.
-   **Endpoints**:
    -   `GET /sse`: Establishes the event stream.
    -   `POST /sse`: Accepts JSON-RPC messages (client requests).
    -   *Note*: The application uses a unified `/sse` mount point where `POST` requests are internally dispatched to the message handler.

## 4. Feature Requirements

### 4.1 Weather Tools
| Tool Name | Arguments | Description |
| :--- | :--- | :--- |
| `get_alerts` | `state` (Two-letter code e.g., "TX") | Fetches active weather alerts for the US state using NWS API. |
| `get_forecast` | `latitude`, `longitude` | Fetches 7-day forecast for the given coordinates. |

### 4.2 Non-Functional Requirements
-   **Dockerization**: Multi-stage build (slim image) for minimal footprint.
-   **CORS**: Enabled (`*`) to facilitate local debugging with the MCP Inspector web tool.
-   **Async I/O**: All network calls (NWS API, client handling) must be non-blocking.

## 5. Development History & AI Coding Log

### 5.1 Initialization (Phase 1)
-   Created project structure using `uv`.
-   Mirrored Rust logic in `weather.py`.
-   Implemented initial server in `server.py` using `mcp.server.sse.SseServerTransport`.

### 5.2 Debugging & Refactoring (Phase 2)
**Issue 1: 405 Method Not Allowed**
-   **Problem**: MCP Inspector failed to connect.
-   **Fix**: Added `CORSMiddleware` to allow preflight `OPTIONS` requests.

**Issue 2: 500 Internal Server Error & Routing Ambiguity**
-   **Problem**: Starlette `Route` wrappers failed with raw ASGI endpoints, and split generic routing caused `POST` requests to be "swallowed" by the SSE handler without processing.
-   **Fix**:
    1.  Converted to raw ASGI handlers using `Mount`.
    2.  Consolidated routing to a single `Mount("/sse")`.
    3.  Implemented manual method dispatch inside `handle_sse`:
        -   `POST` -> `handle_post_message`
        -   `GET` -> `connect_sse`

### 5.3 Restructuring (Phase 3)
**Folder Layout Refactor**
-   **Initial**: `src/mcp_server_template`
-   **Change**: Moved to flat layout `mcp_server` in root to simplify imports and docker config.
-   **Final**: Moved back to flat root layout (packages directly in root) for simplicity.
-   Updated `pyproject.toml` and `Dockerfile` to reflect the package name `mcp_server`.

## 6. Future Improvements
-   **Caching**: Implement in-memory or Redis caching for NWS API responses.
-   **Testing**: Add `pytest` suite for tools and integration tests.
-   **Logging**: Enhance structured logging for production observation.
