"""Shared wire IDs for the REALM Studio visual identity."""

from typing import Literal

AuraEffect = Literal["none", "supernova", "lava", "nebula", "radar", "halo", "waves", "eclipse"]
TouchEffect = Literal["none", "stitch_dots", "embers", "starfield", "crosshairs", "ripples", "equalizer", "scanlines"]
AuraOverride = AuraEffect | Literal[""]
TouchOverride = TouchEffect | Literal[""]

THEME_ALIASES = {
    "lisbeth": "mage", "dragon": "warrior", "salander": "warrior",
    "plague": "hunter", "annika": "bard", "blomkvist": "bard", "mikael": "bard",
    "wasp": "cleric", "erika": "cleric", "palmgren": "cleric",
    "milton": "realm", "harriet": "realm", "hacker": "hunter", "stieg": "mage",
    "custom": "millennium",
}
AGENT_ID_ALIASES = {"blomkvist": "mikael"}


def canonical_theme_id(theme_id: str) -> str:
    return THEME_ALIASES.get(theme_id, theme_id)


def canonical_agent_id(agent_id: str) -> str:
    return AGENT_ID_ALIASES.get(agent_id, agent_id)
