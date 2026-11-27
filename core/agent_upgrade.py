"""Recognize retired starter IDs and untouched presets from the former roster."""

from hashlib import sha256

RETIRED_AGENT_IDS = frozenset({"blomkvist", "plague", "milton", "annika", "palmgren"})

_FACTORY_DIGESTS = {
    "saga": "bc0050d5b9392981f3f6b5ef80811af56b50ac018d1724a5cc9e751c7bab2b94",
    "lisbeth": "49493e99d56032b66923471f1fa90597d7f8c34d5560747b89f3338f268fe268",
    "erika": "793de0fd24724f29756e62f8c18d6e9aa66879d7c827e164b98f6b1ea5542012",
}


def is_old_factory_persona(agent_id: str, raw: str) -> bool:
    return agent_id in _FACTORY_DIGESTS and sha256(raw.encode()).hexdigest() == _FACTORY_DIGESTS[agent_id]
