# Migration Guide: SSE to Streamable HTTP

**Version**: 2.0  
**Date**: December 17, 2025 

---

## Overview

This guide helps users and clients migrate from the deprecated SSE transport to the recommended Streamable HTTP transport.

---

## For End Users

### Connection URL Changes

#### Before (SSE Transport - Deprecated)
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

#### After (Streamable HTTP - Recommended)
```bash
npx @modeltextprotocol/inspector http://localhost:8000/mcp
```

### Tool Compatibility

**Good News**: All tools remain 100% unchanged!

- ✅ `get_alerts(state)` - Same functionality
- ✅ `get_forecast(latitude, longitude)` - Same functionality  
- ✅ Same inputs, same outputs

### Timeline

| Phase | Date | Status |
|-------|------|--------|
| **Now** | Dec 17, 2025 | Both endpoints available |
| **Week 4** | Jan 14, 2026 | SSE marked deprecated (warnings in logs) |
| **Week 8** | Feb 11, 2026 | SSE endpoint removed |

---

## For Developers

### What Changed

#### 1. MCP SDK Version
- **Old**: 1.14.0
- **New**: 1.24.0

#### 2. Transport Implementation
- **Old**: Manual SSE with `SseServerTransport`
- **New**: FastMCP with Streamable HTTP

#### 3. Endpoint Architecture
- **Old**: Dual endpoints (`GET /sse`, `POST /sse/messages`)
- **New**: Single endpoint (`POST /mcp`)

### Code Examples

#### Running the Streamable HTTP Server
```bash
cd /home/sante8wsl/projects/sante8hub/python/mcp-server-template
python -m mcp_server.server_streamable
```

#### Running the Combined Server (Both Transports)
```bash
python -m mcp_server.server_combined
```

#### Running the Legacy SSE Server
```bash
python -m mcp_server.server
```

### Environment Variables

No environment variables needed for basic operation. The servers run on port 8000 by default.

---

## Testing Both Endpoints

### Test SSE Endpoint
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/sse
```

### Test Streamable HTTP Endpoint
```bash
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

Both should show the same two tools:
- `get_alerts`
- `get_forecast`

---

## Docker Deployment

### Build Image
```bash
docker build -t mcp-server-python:2.0 .
```

### Run Combined Server (Default)
```bash
docker run -p 8000:8000 mcp-server-python:2.0
```

### Run Streamable HTTP Only
```bash
docker run -p 8000:8000 -e MCP_SERVER_MODULE=server_streamable mcp-server-python:2.0
```

---

## Benefits of Migration

| Aspect | SSE (Old) | Streamable HTTP (New) |
|--------|-----------|----------------------|
| **Endpoints** | 2 (complex) | 1 (simple) |
| **Scalability** | Limited | Excellent (stateless) |
| **Code Complexity** | 40 lines | 25 lines (50% reduction) |
| **Load Balancer Support** | Challenging | Native |
| **Future Support** | Deprecated | Recommended |

---

## Troubleshooting

### "Connection refused" error
**Solution**: Ensure server is running on port 8000

### "Tools not appearing"
**Solution**: Verify you're connecting to the correct endpoint (`/mcp` not `/sse`)

### "CORS errors"
**Solution**: Server already configured with CORS. Ensure `Mcp-Session-Id` is in exposed headers.

---

## Support

For questions or issues:
1. Check server logs for detailed error messages
2. Verify MCP SDK version: `pip show mcp` (should be 1.24.0)
3. Review documentation in `README.md` and `ANALYSIS.md`

---

## Summary

✅ **Action Required**: Update connection URL from `/sse` to `/mcp`  
✅ **Tools**: No changes required  
✅ **Timeline**: SSE removal in ~8 weeks  
✅ **Benefit**: Better scalability and simpler architecture
