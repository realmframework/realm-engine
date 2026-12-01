"""Same-slice re-exports for features/ui/app.py to keep the composition root concise."""

from features.ui import (
    cloud_access,
    model_catalog_routes,
    public_config,
    public_rate_limit,
    route_helpers,
    selection,
    slides_source,
    startup,
    ui_routers,
    upload_guard,
    work_bridge,
    workflow_bridge,
    workspace,
)

__all__ = [
    "cloud_access", "model_catalog_routes", "public_config", "public_rate_limit", "route_helpers",
    "selection", "slides_source", "startup", "ui_routers",
    "upload_guard", "work_bridge", "workflow_bridge", "workspace",
]
