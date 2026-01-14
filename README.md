# MCP Server Template (Python)

A Model Context Protocol (MCP) server implementation in Python that provides weather forecast and alerts using the National Weather Service (NWS) API. **Version 2.0** supports both **Streamable HTTP** (recommended) and **SSE** (deprecated) transports.

## Overview

This project is a Python port of the [Rust MCP Server Template](https://github.com/jairosoft-com/mcp-server-template-rust).

## Features

- **Weather Alerts**: Get active weather alerts for any US state
- **Weather Forecasts**: Get detailed forecasts using latitude/longitude coordinates
- **Streamable HTTP Transport** (Recommended): Modern, scalable transport with stateless support
- **SSE Transport** (Deprecated): Legacy transport, will be removed in version 3.0
- **MCP SDK 1.24.0**: Latest Model Context Protocol specification
- **Developer Ready**: CORS enabled for easy connection with inspector tools
- **Docker Support**: Fully containerized
- **Async**: Built with `httpx` and `starlette` for high performance

## Prerequisites

- Python 3.10+
- `uv` (recommended) or `pip`
- Docker (optional)

## Installation

### Local Development

1. Install dependencies:
   ```bash
   uv venv
   source .venv/bin/activate
   uv pip install -e .
   ```

2. Run the server:
   ```bash
   python -m mcp_server.server
   # OR with uvicorn directly
   uvicorn mcp_server.server_combined:app --port 8000
   ```

### Docker

1. Build:
   ```bash
   docker build -t mcp-server-python .
   ```

2. Run:
   ```bash
   docker run -p 8000:8000 mcp-server-python
   ```

## Usage

### Streamable HTTP (Recommended)

Connect via MCP Inspector:
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

### SSE Transport (Deprecated)

Legacy connection method (will be removed in v3.0):
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

### Server Variants

**Combined Server** (both transports):
```bash
python -m mcp_server.server_combined
```

**Streamable HTTP Only**:
```bash
python -m mcp_server.server_streamable
```

**SSE Only** (legacy):
```bash
python -m mcp_server.server
```

### Migration

See [MIGRATION-GUIDE.md](MIGRATION-GUIDE.md) for details on migrating from SSE to Streamable HTTP.
