# Task Checklist: MCP SDK Upgrade and Streamable HTTP Migration

## Phase 1: Preparation
- [ ] Review PRD and Action Plan
- [ ] Create feature branch: `feature/mcp-streamable-http-migration`
- [ ] Backup current configuration
- [ ] Review MCP SDK 1.24.0 release notes
- [ ] Document current MCP Inspector connection

## Phase 2: MCP SDK Update
- [ ] Update `pyproject.toml` with `mcp>=1.24.0`
- [ ] Run `uv pip install --upgrade mcp`
- [ ] Verify installed version with `pip show mcp`
- [ ] Test SSE transport still works with new SDK
- [ ] Connect MCP Inspector to verify functionality

## Phase 3: Streamable HTTP Implementation
- [ ] Create `mcp_server/server_streamable.py`
- [ ] Implement FastMCP server initialization
  - [ ] Configure `stateless_http=True`
  - [ ] Configure `json_response=True`
- [ ] Port tool registration to FastMCP
  - [ ] Migrate `get_alerts` tool
  - [ ] Migrate `get_forecast` tool
- [ ] Update CORS configuration
  - [ ] Add `Mcp-Session-Id` to `expose_headers`
  - [ ] Add `DELETE` to `allow_methods`
- [ ] Create combined server with both endpoints
  - [ ] Mount SSE at `/sse`
  - [ ] Mount Streamable HTTP at `/mcp`

## Phase 4: Testing
### Functional Testing
- [ ] Start server with both transports
- [ ] Test SSE endpoint: `curl -i http://localhost:8000/sse`
- [ ] Test Streamable endpoint: `curl -i http://localhost:8000/mcp`

### MCP Inspector Testing
- [ ] Test SSE connection: `npx @modelcontextprotocol/inspector http://localhost:8000/sse`
  - [ ] Verify tools list appears
  - [ ] Test `get_alerts` with CA
  - [ ] Test `get_forecast` with coordinates
- [ ] Test Streamable HTTP: `npx @modelcontextprotocol/inspector http://localhost:8000/mcp`
  - [ ] Verify tools list appears
  - [ ] Test `get_alerts` with CA
  - [ ] Test `get_forecast` with coordinates

### Load Testing
- [ ] Test 10 concurrent requests
- [ ] Verify stateless behavior
- [ ] Monitor memory usage
- [ ] Check for any errors in logs

## Phase 5: Docker Testing
- [ ] Update Dockerfile if needed
- [ ] Build Docker image: `docker build -t mcp-server-python:streamable .`
- [ ] Run container: `docker run -p 8000:8000 mcp-server-python:streamable`
- [ ] Test both endpoints in containerized environment
- [ ] Test with MCP Inspector against containerized server

## Phase 6: Documentation
- [ ] Update `README.md`
  - [ ] Add Streamable HTTP connection instructions
  - [ ] Update installation section if needed
  - [ ] Add migration notes
- [ ] Update `ANALYSIS.md`
  - [ ] Document new architecture
  - [ ] Update transport section
  - [ ] Add Streamable HTTP benefits
- [ ] Create `MIGRATION-GUIDE.md`
  - [ ] Document breaking changes
  - [ ] Provide connection URL changes
  - [ ] Include code examples
- [ ] Update `.ai-prompts-prds` documentation
  - [ ] Save completed implementation details
  - [ ] Document lessons learned

## Phase 7: Code Review and Quality
- [ ] Review code for PEP 8 compliance
- [ ] Add comprehensive code comments
- [ ] Verify error handling
- [ ] Check logging statements
- [ ] Review CORS security settings

## Phase 8: Deployment Preparation
- [ ] Create deployment checklist
- [ ] Test rollback procedure
- [ ] Prepare monitoring queries/dashboards
- [ ] Document known issues (if any)

## Phase 9: Deployment
- [ ] Deploy to staging/test environment
- [ ] Run full test suite
- [ ] Monitor for 24 hours
- [ ] Deploy to production
- [ ] Announce new endpoint availability

## Phase 10: Post-Deployment
- [ ] Monitor endpoint usage (SSE vs Streamable)
- [ ] Track error rates
- [ ] Collect performance metrics
- [ ] Gather user feedback

## Future: SSE Deprecation (2-4 weeks after deployment)
- [ ] Announce SSE deprecation timeline
- [ ] Add deprecation warnings to SSE logs
- [ ] Set firm sunset date
- [ ] Monitor for remaining SSE usage
- [ ] Remove SSE endpoint code
- [ ] Final cleanup and testing

---

## Progress Tracking
- **Total Tasks**: ~60
- **Estimated Effort**: 4-6 hours
- **Timeline**: 1-2 days
