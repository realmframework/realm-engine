"""Save named workspace palettes through the guarded local appearance API."""

from collections.abc import Callable
from uuid import uuid4

from fastapi import APIRouter, HTTPException

from core import agent_personas, persona_codec
from core.contracts import SavedTheme, ThemeColors, WorkspaceConfig
from core.theme_catalog import BUILTIN_THEME_MAP, BUILTIN_THEMES
from core.visual_identity import THEME_ALIASES
from features.ui import workspace


def build_router(get_config: Callable[[], WorkspaceConfig], set_config: Callable[[WorkspaceConfig], None]) -> APIRouter:
    router = APIRouter(prefix="/api/workspace/themes")

    def write(config: WorkspaceConfig) -> dict[str, object]:
        workspace.save_workspace_config(config)
        set_config(config)
        return {"config": config.model_dump()}

    def save(colors: ThemeColors, theme_id: str | None = None) -> dict[str, object]:
        with workspace.STATE_LOCK:
            config = get_config()
            themes = config.custom_themes
            existing = next((theme for theme in themes if theme.id == theme_id), None)
            if theme_id and (theme_id in BUILTIN_THEME_MAP or existing is None):
                raise HTTPException(status_code=404, detail="Custom theme not found.")
            name = colors.name.strip()
            if not name:
                raise HTTPException(status_code=422, detail="Give the theme a name.")
            reserved = {item[1].casefold() for item in BUILTIN_THEMES} | {"custom"}
            used = {theme.name.casefold() for theme in themes if theme.id != theme_id}
            if name.casefold() in reserved | used:
                raise HTTPException(status_code=409, detail="Choose a different theme name.")
            slug = persona_codec.slugify_agent(name)[:32].rstrip("_")
            used_ids = {theme.id for theme in themes} | set(THEME_ALIASES) | {item[0] for item in BUILTIN_THEMES}
            generated_id = slug if slug and slug not in used_ids else f"theme_{uuid4().hex[:20]}"
            effects = colors.model_dump(include={"atmosphere_effect", "surface_effect"}, exclude_unset=existing is not None)
            record = existing.model_dump() if existing else {}
            record.update(effects, id=theme_id or generated_id, name=name, accent=colors.accent.upper(), glow=colors.glow.upper())
            new_theme = SavedTheme.model_validate(record)
            updated = [new_theme if theme.id == theme_id else theme for theme in themes] if existing else [*themes, new_theme]
            patch: dict[str, object] = {"custom_themes": updated}
            if config.theme_selection == new_theme.id:
                patch.update(theme_accent=new_theme.accent, theme_glow=new_theme.glow)
            return {**write(config.model_copy(update=patch)), "theme": new_theme.model_dump()}

    @router.post("")
    def create_theme(colors: ThemeColors) -> dict[str, object]:
        return save(colors)

    @router.patch("/{theme_id}")
    def edit_theme(theme_id: str, colors: ThemeColors) -> dict[str, object]:
        return save(colors, theme_id)

    @router.delete("/{theme_id}")
    def delete_theme(theme_id: str) -> dict[str, object]:
        with workspace.STATE_LOCK:
            config = get_config()
            remaining = [theme for theme in config.custom_themes if theme.id != theme_id]
            if theme_id in BUILTIN_THEME_MAP or len(remaining) == len(config.custom_themes):
                raise HTTPException(status_code=404, detail="Custom theme not found.")
            if config.theme_selection == theme_id or any(
                agent.palette == theme_id for agent in agent_personas.list_agents(workspace.REPO_ROOT)
            ):
                raise HTTPException(status_code=409, detail="Choose another theme in Appearance or for the agents using it, then delete it.")
            return write(config.model_copy(update={"custom_themes": remaining}))

    return router
