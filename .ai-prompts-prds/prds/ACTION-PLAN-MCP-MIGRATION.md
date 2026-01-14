# Action Plan: MCP SDK Upgrade and Streamable HTTP Migration

**Version**: 1.0  
**Date**: December 17, 2025  
**Project**: MCP Server Template (Python)

---

## Executive Summary

This action plan outlines the steps to upgrade the MCP Python SDK from version 1.14.0 to 1.24.0 and migrate from deprecated SSE transport to the recommended Streamable HTTP transport.

**Objectives**:
- Update to latest MCP SDK for security and feature improvements
- Migrate to Streamable HTTP for better scalability and maintainability
- Maintain zero downtime during migration
- Improve code clarity and reduce maintenance burden

**Timeline**: 1-2 days  
**Effort**: ~4-6 hours total

---

## Phase 1: Preparation (30 minutes)

### 1.1 Environment Setup
- [ ] Create feature branch: `feature/mcp-streamable-http-migration`
- [ ] Backup current working configuration
- [ ] Document current MCP Inspector connection process
- [ ] Review MCP SDK 1.24.0 release notes

### 1.2 Dependency Analysis
- [ ] Review current `pyproject.toml` dependencies
- [ ] Check compatibility of all dependencies with MCP 1.24.0
- [ ] Identify any breaking changes in release notes

---

## Phase 2: SDK Update (30 minutes)

### 2.1 Update Dependencies
```bash
# Update pyproject.toml
dependencies = [
    "mcp>=1.24.0",
    "httpx>=0.27.0",
    "starlette>=0.45.3",
    "uvicorn>=0.34.0",
    "python-dotenv>=1.0.1",
]
```

### 2.2 Install and Test
- [ ] Run: `uv pip install --upgrade mcp`
- [ ] Verify installation: `pip show mcp`
- [ ] Test current SSE implementation still works
- [ ] Connect MCP Inspector to verify no regressions

**Success Criteria**: Server runs with SSE transport on MCP SDK 1.24.0

---

## Phase 3: Streamable HTTP Implementation (2-3 hours)

### 3.1 Create New Server Module
- [ ] Create `mcp_server/server_streamable.py`
- [ ] Implement using FastMCP
- [ ] Copy tool registration from existing `server.py`
- [ ] Configure stateless mode and JSON responses

### 3.2 Configuration
```python
# Recommended configuration
mcp = FastMCP(
    "mcp-weather-service",
    stateless_http=True,    # Enable horizontal scaling
    json_response=True      # Simpler responses (no SSE)
)
```

### 3.3 Update CORS Settings
- [ ] Add `Mcp-Session-Id` to `expose_headers`
- [ ] Add `DELETE` method to `allow_methods`
- [ ] Test preflight requests

### 3.4 Parallel Deployment
- [ ] Mount both endpoints (`/sse` and `/mcp`)
- [ ] Update routing to support both transports
- [ ] Add endpoint version logging

---

## Phase 4: Testing (1-2 hours)

### 4.1 Functional Testing
- [ ] Test SSE endpoint: `http://localhost:8000/sse`
- [ ] Test Streamable HTTP endpoint: `http://localhost:8000/mcp`
- [ ] Verify both tool functions (`get_alerts`, `get_forecast`)
- [ ] Test error handling for both transports

### 4.2 MCP Inspector Testing
```bash
# Test SSE (existing)
npx @modelcontextprotocol/inspector http://localhost:8000/sse

# Test Streamable HTTP (new)
npx @modelcontextprotocol/inspector http://localhost:8000/mcp
```

### 4.3 Load Testing
- [ ] Concurrent connection test (10 simultaneous requests)
- [ ] Verify stateless behavior (no session persistence issues)
- [ ] Monitor memory usage during testing

**Success Criteria**: Both endpoints functional with identical tool behavior

---

## Phase 5: Documentation Updates (30 minutes)

### 5.1 Update Project Documentation
- [ ] **README.md**: Add Streamable HTTP connection instructions
- [ ] **ANALYSIS.md**: Document new architecture
- [ ] **Docker**: Update CMD if needed
- [ ] Add migration notes to existing docs

### 5.2 Create Migration Guide
- [ ] Document breaking changes
- [ ] Provide connection URL changes
- [ ] Update any client integration examples

---

## Phase 6: Deployment (30 minutes)

### 6.1 Staged Rollout
- [ ] Deploy with both endpoints enabled
- [ ] Monitor logs for connection patterns
- [ ] Gradually migrate clients to `/mcp` endpoint
- [ ] Set deprecation timeline for `/sse`

### 6.2 Docker Deployment
```bash
# Build with updated dependencies
docker build -t mcp-server-python:streamable .
docker run -p 8000:8000 mcp-server-python:streamable
```

### 6.3 Monitor
- [ ] Track endpoint usage (SSE vs Streamable)
- [ ] Monitor for any errors or anomalies
- [ ] Collect performance metrics

---

## Phase 7: Deprecation (Future)

### 7.1 SSE Sunset Plan (After 2-4 weeks)
- [ ] Announce SSE deprecation timeline
- [ ] Add deprecation warnings to SSE endpoint logs
- [ ] Set firm sunset date
- [ ] Monitor for remaining SSE traffic

### 7.2 Cleanup
- [ ] Remove SSE endpoint code
- [ ] Remove `SseServerTransport` imports
- [ ] Update all documentation to remove SSE references
- [ ] Final testing with Streamable HTTP only

---

## Rollback Plan

If migration encounters critical issues:

1. **Immediate**: Disable `/mcp` endpoint, keep `/sse` active
2. **Investigation**: Review logs and identify root cause
3. **Fix**: Apply hotfix to Streamable HTTP implementation
4. **Retry**: Re-enable after validation

**Rollback Command**:
```bash
git checkout main
docker build -t mcp-server-python:stable .
docker run -p 8000:8000 mcp-server-python:stable
```

---

## Risk Assessment

| Risk | Impact | Likelihood | Mitigation |
|------|--------|------------|------------|
| SDK breaking changes | High | Low | Review release notes, test thoroughly |
| Client compatibility | Medium | Low | Parallel endpoints during transition |
| Performance regression | Medium | Low | Load testing before full rollout |
| Session management issues | Low | Low | Use stateless mode recommended by MCP |

---

## Success Metrics

- [ ] MCP SDK updated to 1.24.0
- [ ] Streamable HTTP endpoint functional
- [ ] Both endpoints pass all tests
- [ ] Documentation updated
- [ ] Zero downtime during migration
- [ ] Client migration path documented

---

## Resources Required

- **Personnel**: 1 developer
- **Time**: 4-6 hours
- **Environment**: Development + staging for testing
- **Tools**: MCP Inspector, curl, docker

---

## Communication Plan

### Stakeholders to Notify
- Development team
- API consumers (if any)
- Documentation maintainers

### Key Messages
1. SDK update for security and features
2. New endpoint available: `/mcp` (recommended)
3. Old endpoint `/sse` deprecated but functional
4. Migration deadline: [TBD]

---

## Next Steps

1. ✅ Review and approve this action plan
2. Create feature branch
3. Begin Phase 1: Preparation
4. Schedule testing window
5. Execute migration phases sequentially
