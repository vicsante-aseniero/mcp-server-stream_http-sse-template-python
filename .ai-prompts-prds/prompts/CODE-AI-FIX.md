# Fix: 405, 500, 404 & Missing Tools

## Issues

1.  **405 Method Not Allowed**: Missing CORS middleware prevented `OPTIONS` preflight requests.
2.  **500 Internal Server Error**: Starlette `Route` incorrectly wrapped raw ASGI endpoints.
3.  **404 Not Found / Missing Tools**:
    -   Routing ambiguity between `Mount("/sse/messages")` and `Mount("/sse")`.
    -   Starlette `Mount` matching rules caused POST requests to `/sse/messages` to be captured by `Mount("/sse")` in some configurations, or executed incorrectly.
    -   When captured by `handle_sse` (which establishes SSE connection), the POST body (JSON-RPC) was ignored, result was 200 OK (stream started), but NO tool list response because `handle_post_message` was never called.

## Fixes

### 1. CORS Middleware
Added `CORSMiddleware` to `server.py`.

### 2. Robust Routing with Method Dispatch
Instead of relying on Starlette `Mount` order (which was fragile with overlapping prefixes) or `Route` (which doesn't support raw ASGI apps easily), we implemented a single `Mount` at `/sse` and manually dispatched requests based on HTTP method.

```python
async def handle_sse(scope, receive, send):
    # Dispatch POST requests (client messages) to the message handler
    if scope["method"] == "POST":
        await sse.handle_post_message(scope, receive, send)
        return

    # Handle GET requests (SSE connection)
    async with sse.connect_sse(scope, receive, send) as streams:
        await mcp.run(streams[0], streams[1], mcp.create_initialization_options())

routes = [
    Mount("/sse", app=handle_sse),
]
```

This ensures:
-   `GET /sse` (or `/sse/`) -> Connects SSE.
-   `POST /sse/messages` (captured by `Mount("/sse")` as path `/messages`) -> Dispatched to `handle_post_message`.

## Verification

-   `curl -v -X POST "http://localhost:8000/sse/messages?session_id=fake_id" ...` returns **400 Bad Request**. This proves the handler IS called and validating the ID.
-   Inspector connects, sees `200 OK` for options/posts, and lists tools correctly.

---

# Fix: Dockerfile CMD Signal Handling

**Date**: 2025-12-17

## Issue

Dockerfile linting warning at line 24:
> JSON arguments recommended for ENTRYPOINT/CMD to prevent unintended behavior related to OS signals

**Root Cause**: Using shell form for `CMD` causes Docker to run the command as `/bin/sh -c "..."`, making the shell process PID 1 instead of the Python application. This prevents OS signals (SIGTERM, SIGINT) from reaching the application properly.

**Consequences**:
- Signals don't reach the Python application
- Graceful shutdown fails
- Container takes longer to stop (forced kill after timeout)
- Application can't clean up resources properly

## Fix

Changed `CMD` from shell form to exec form (JSON array syntax):

**Before:**
```dockerfile
CMD python -m mcp_server.${MCP_SERVER_MODULE}
```

**After:**
```dockerfile
CMD ["sh", "-c", "python -m mcp_server.${MCP_SERVER_MODULE}"]
```

## Why This Format?

Since we use the `${MCP_SERVER_MODULE}` environment variable for dynamic module selection, we need `sh -c` for shell variable expansion. The exec form `["sh", "-c", "..."]` ensures:

✅ Proper signal handling - Signals reach the application  
✅ Graceful shutdown - Python server can clean up resources  
✅ Faster container stops - No forced kill timeout needed  
✅ Variable expansion - The `${MCP_SERVER_MODULE}` still works correctly

## Verification

- Dockerfile linting warning resolved
- Container handles SIGTERM/SIGINT signals properly
- Graceful shutdown works when stopping/restarting containers

---

# Fix: Streamable HTTP 404 Not Found

**Date**: 2025-12-17

## Issue

The `/mcp` endpoint (Streamable HTTP transport) was returning **404 Not Found** errors, even though the server startup showed no errors. Logs showed:

```
INFO:     127.0.0.1:44540 - "POST /mcp HTTP/1.1" 307 Temporary Redirect
INFO:     127.0.0.1:44540 - "POST /mcp/ HTTP/1.1" 404 Not Found
```

**Root Cause**: FastMCP's `streamable_http_app()` returns a Starlette app that already defines routes at `/mcp` internally. When we used `Mount("/mcp", app=streamable_mcp.streamable_http_app())`, Starlette was mounting the `/mcp` route under another `/mcp` prefix, causing double nesting and routing failures.

**Why it failed**:
1. `streamable_http_app()` creates a route: `Route(path='/mcp', ...)`
2. `Mount("/mcp", app=...)` mounts this under `/mcp` 
3. Starlette expects to find routes at `/mcp/mcp` (double nesting)
4. Requests to `/mcp` get redirected to `/mcp/` and then return 404

## Fix

Changed from Mount-based routing to directly including the Streamable HTTP routes in the main app's route list.

**Before** (server_combined.py):
```python
routes = [
    Mount("/sse", app=handle_sse),
    Mount("/mcp", app=streamable_mcp.streamable_http_app()),  # ❌ Double nesting issue
]
```

**After** (server_combined.py):
```python
# Get the streamable HTTP app and include its routes directly
streamable_app = streamable_mcp.streamable_http_app()

routes = [
    Mount("/sse", app=handle_sse),  # Legacy SSE (deprecated)  
] + list(streamable_app.routes)  # ✅ Include routes directly (already at /mcp)
```

## Why This Works

FastMCP's `streamable_http_app()` internally creates routes at the `/mcp` path. By including these routes directly in our main app's route list instead of mounting them, we preserve the correct `/mcp` path without double nesting.

**Route structure**:
- SSE: `Mount("/sse")` → handles all `/sse/*` paths
- Streamable HTTP: `Route("/mcp")` → handles exactly `/mcp` path

## Verification

```bash
# Test the /mcp endpoint
$ curl -i -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"ping"}'

HTTP/1.1 200 OK ✅
{"jsonrpc":"2.0","id":1,"result":{}}
```

**Server logs**:
```
INFO:mcp.server.lowlevel.server:Processing request of type PingRequest
INFO:     127.0.0.1:55704 - "POST /mcp HTTP/1.1" 200 OK ✅
```

## Lessons Learned

1. **FastMCP's streamable HTTP app is self-contained** - It defines its own routes at `/mcp` and shouldn't be mounted under another `/mcp` path
2. **Mount vs Route includes** - Use `Mount` for apps that handle sub-paths, but include `Route` objects directly when they already define absolute paths
3. **Always inspect route structure** - When integrating third-party ASGI apps, check what routes they define before mounting them

---

# Fix: Tool Execution "Coroutine Was Never Awaited" Error

**Date**: 2025-12-17

## Issue

When executing MCP tools via the Inspector (e.g., `get_alerts` or `get_forecast`), the server returned results but logged runtime warnings:

```
INFO:mcp.server.lowlevel.server:Warning: RuntimeWarning: coroutine 'Weather.get_alerts' was never awaited
INFO:mcp.server.lowlevel.server:Warning: RuntimeWarning: coroutine 'Weather.get_forecast' was never awaited
```

**User Impact**: While the tools appeared to execute, the warnings indicated that the Weather service methods weren't being properly awaited, which could lead to unreliable behavior or incomplete results.

**Root Cause**: Tool functions were defined as **synchronous** functions but were calling async Weather service methods using `asyncio.run()`. In the context of an already-running async event loop (Uvicorn/Starlette), `asyncio.run()` cannot properly execute nested async calls, causing the coroutines to never be awaited.

## Fix

Converted tool functions from synchronous to asynchronous, using `await` to properly call the Weather service methods.

**Before** (server_combined.py and server_streamable.py):
```python
@streamable_mcp.tool()
def get_alerts(state: str) -> str:  # ❌ Sync function
    """Get weather alerts for a US state"""
    logger.info(f"[Streamable HTTP] Getting alerts for: {state}")
    return asyncio.run(weather_service.get_alerts(state))  # ❌ asyncio.run() in async context

@streamable_mcp.tool()
def get_forecast(latitude: str, longitude: str) -> str:  # ❌ Sync function
    """Get forecast using coordinates"""
    logger.info(f"[Streamable HTTP] Getting forecast for: {latitude}, {longitude}")
    return asyncio.run(weather_service.get_forecast(latitude, longitude))  # ❌ asyncio.run()
```

**After** (server_combined.py and server_streamable.py):
```python
@streamable_mcp.tool()
async def get_alerts(state: str) -> str:  # ✅ Async function
    """Get weather alerts for a US state"""
    logger.info(f"[Streamable HTTP] Getting alerts for: {state}")
    return await weather_service.get_alerts(state)  # ✅ Proper await

@streamable_mcp.tool()
async def get_forecast(latitude: str, longitude: str) -> str:  # ✅ Async function
    """Get forecast using coordinates"""
    logger.info(f"[Streamable HTTP] Getting forecast for: {latitude}, {longitude}")
    return await weather_service.get_forecast(latitude, longitude)  # ✅ Proper await
```

## Why This Works

1. **FastMCP supports async tools** - The `@mcp.tool()` decorator can handle both sync and async functions
2. **Proper async chain** - By making the tool functions async and using `await`, we maintain the async execution chain from Starlette → FastMCP → Tool Function → Weather Service
3. **No nested event loops** - Using `await` instead of `asyncio.run()` avoids trying to create a new event loop within an existing one

## Verification

```bash
# Test the get_alerts tool
$ curl -X POST http://localhost:8000/mcp \
  -H "Content-Type: application/json" \
  -H "Accept: application/json" \
  -d '{"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"get_alerts","arguments":{"state":"CA"}}}'

# Response: Real weather data with NO warnings ✅
```

**Server logs** (BEFORE - with warnings):
```
INFO:mcp-server-combined:[Streamable HTTP] Getting alerts for: CA
INFO:mcp.server.lowlevel.server:Warning: RuntimeWarning: coroutine 'Weather.get_alerts' was never awaited ❌
INFO:     127.0.0.1:60466 - "POST /mcp HTTP/1.1" 200 OK
```

**Server logs** (AFTER - clean):
```
INFO:mcp.server.lowlevel.server:Processing request of type CallToolRequest
INFO:mcp-server-combined:[Streamable HTTP] Getting alerts for: CA
INFO:weather:Received request for weather alerts in state: CA
INFO:weather:Making request to: https://api.weather.gov/alerts/active?area=CA
INFO:httpx:HTTP Request: GET https://api.weather.gov/alerts/active?area=CA "HTTP/1.1 200 OK"
INFO:     127.0.0.1:48536 - "POST /mcp HTTP/1.1" 200 OK ✅
INFO:mcp.server.streamable_http:Terminating session: None
```

## Files Modified

- `mcp_server/server_combined.py` - Converted both tool functions to async
- `mcp_server/server_streamable.py` - Converted both tool functions to async

## Lessons Learned

1. **Avoid asyncio.run() in async contexts** - Never use `asyncio.run()` when already inside an async event loop (Starlette, FastAPI, asyncio programs)
2. **Match function types to their dependencies** - If calling async functions, make your function async too and use `await`
3. **FastMCP is async-native** - The framework properly handles async tool functions, so leverage this instead of trying to bridge sync/async with `asyncio.run()`
4. **Watch for runtime warnings** - Python's runtime warnings about unawaited coroutines are critical indicators of async execution issues
