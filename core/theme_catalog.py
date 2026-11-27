"""Trusted built-in palettes and compatibility colors for previously saved agents."""

from core.contracts import WorkspaceConfig

# These are Engine palettes. The website has its own color tokens.
BUILTIN_THEMES = (
    ("realm", "REALM", "#4BB8E8", "#6366F1"),
    ("warrior", "Warrior", "#EF4444", "#BE123C"),
    ("bard", "Bard", "#D946EF", "#F43F5E"),
    ("hunter", "Hunter", "#10B981", "#06B6D4"),
    ("cleric", "Cleric", "#F59E0B", "#FACC15"),
    ("mage", "Mage", "#A855F7", "#22D3EE"),
    ("millennium", "Millennium", "#9CB8CB", "#A2384A"),
)
BUILTIN_THEME_MAP = {key: (accent, glow) for key, _, accent, glow in BUILTIN_THEMES}

LEGACY_THEMES = (
    ("lisbeth", "Lisbeth", "#A855F7", "#22D3EE"),
    ("salander", "Salander", "#F43F5E", "#9333EA"),
    ("wasp", "Wasp", "#F59E0B", "#FACC15"),
    ("plague", "Plague", "#10B981", "#06B6D4"),
    ("blomkvist", "Blomkvist", "#3B82F6", "#2DD4BF"),
    ("erika", "Erika", "#EC4899", "#818CF8"),
    ("harriet", "Harriet", "#38BDF8", "#34D399"),
    ("milton", "Milton", "#60A5FA", "#0EA5E9"),
    ("dragon", "Dragon", "#EF4444", "#F97316"),
    ("hacker", "Hacker", "#84CC16", "#10B981"),
    ("stieg", "Stieg", "#818CF8", "#4F46E5"),
    ("annika", "Annika", "#D946EF", "#F43F5E"),
    ("palmgren", "Palmgren", "#14B8A6", "#EAB308"),
)


def theme_colors(config: WorkspaceConfig, theme_id: str) -> tuple[str, str] | None:
    if theme_id in BUILTIN_THEME_MAP:
        return BUILTIN_THEME_MAP[theme_id]
    for theme in config.custom_themes:
        if theme.id == theme_id:
            return theme.accent, theme.glow
    return None
