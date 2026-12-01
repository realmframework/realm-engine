## Summary

<!-- Briefly describe what changed and why. -->

## Type of Change

- [ ] Bug fix
- [ ] Security / hardening
- [ ] Feature / enhancement
- [ ] Packaging / cross-platform
- [ ] Documentation / tests

## Verification Checklist

- [ ] `uv run ruff check .` passes with 0 issues
- [ ] `uv run pyright` passes with 0 errors
- [ ] `uv run pyright --pythonplatform Windows` passes with 0 errors
- [ ] `uv run pytest` passes with 0 failures
- [ ] If UI JS changed: `node --check` passed on assembled `CLIENT_SCRIPT`
- [ ] If UI copy changed: EN / DE / ES translations updated with full parity
- [ ] No files exceed architecture line ceilings (`core/test_architecture.py`)

## Security and device impact

<!-- For a change covered by SECURITY.md, record the affected boundary, denied and allowed test results, and unresolved exposure. Keep vulnerability details in the private report. -->
<!-- For a resource-sensitive change, give the workload and before/after measurements, including cancellation or cleanup. For packaging changes, cite the tested platform, revision, and artifact evidence. -->
