"""Trusted built-in palettes and paired ambient effects."""

from core.contracts import WorkspaceConfig
from core.visual_identity import canonical_theme_id

# These are Engine palettes. The website has its own color tokens.
BUILTIN_THEMES = (
    ("realm", "REALM", "#4BB8E8", "#6366F1"),
    ("warrior", "Warrior", "#EF4444", "#BE123C"),
    ("bard", "Bard", "#D946EF", "#F43F5E"),
    ("hunter", "Hunter", "#10B981", "#06B6D4"),
    ("cleric", "Cleric", "#F59E0B", "#FACC15"),
    ("mage", "Mage", "#A855F7", "#22D3EE"),
    ("millennium", "Millennium", "#CBD5E1", "#E11D48"),
)
BUILTIN_THEME_MAP = {key: (accent, glow) for key, _, accent, glow in BUILTIN_THEMES}

BUILTIN_EFFECTS = {
    "realm": ("supernova", "stitch_dots"),
    "warrior": ("lava", "embers"),
    "mage": ("nebula", "starfield"),
    "hunter": ("radar", "crosshairs"),
    "cleric": ("halo", "ripples"),
    "bard": ("waves", "equalizer"),
    "millennium": ("eclipse", "scanlines"),
}

AURA_EFFECTS = (
    ("none", "Off", "Pure calm background with no ambient aura."),
    ("supernova", "Supernova", "Intersecting Northern Lights silk curtains across the Codex."),
    ("lava", "Crimson Forge", "Molten channels part around your pointer while embers rise from the forge."),
    ("nebula", "Astral Vortex", "A full-sky galaxy whose nearest arm drifts as your pointer passes."),
    ("radar", "Shadow Hunt", "Two anchored searchlights that gently turn as you move and spread on a tap."),
    ("halo", "Solar Aegis", "Soft golden light spreads over the workspace, and its folds part around your pointer."),
    ("waves", "Resonant Tide", "Rolling liquid-silk musical swells strummed directly by your finger."),
    ("eclipse", "Stockholm Eclipse", "Glacial silver lunar eclipse slicing crimson Nordic storm velvet."),
)

TOUCH_EFFECTS = (
    ("none", "Off", "Pure velvet light with no micro-particles."),
    ("stitch_dots", "Codex Matrix", "A dot grid that gently parts and recedes around your touch."),
    ("embers", "Forge Cinders", "Rising volcanic sparks whipped upward into a hot vortex under drag."),
    ("starfield", "Runic Orbit", "Deep starlight pulled inward into a swirling arcane orbit around touch."),
    ("crosshairs", "Living Trail", "Diamond pinpoints that part as you pass and ripple outward from a tap."),
    ("ripples", "Aegis Ripples", "Drifting golden motes that part around your pointer and ripple on a tap."),
    ("equalizer", "Lyre Strings", "Flowing stardust ribbons that bow, vibrate, and shimmer when plucked."),
    ("scanlines", "Nordic Snow", "Diagonal Stockholm night-snow carved into an icy wake by your swipe."),
)


def theme_colors(config: WorkspaceConfig, theme_id: str) -> tuple[str, str] | None:
    theme_id = canonical_theme_id(theme_id)
    if theme_id in BUILTIN_THEME_MAP:
        return BUILTIN_THEME_MAP[theme_id]
    for theme in config.custom_themes:
        if theme.id == theme_id:
            return theme.accent, theme.glow
    return None
