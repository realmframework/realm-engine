"""Recognize retired starter IDs and untouched presets from the former roster."""

from hashlib import sha256

RETIRED_AGENT_IDS = frozenset({"blomkvist", "plague", "milton", "annika", "palmgren"})

_FACTORY_DIGESTS = {
    "saga": "bc0050d5b9392981f3f6b5ef80811af56b50ac018d1724a5cc9e751c7bab2b94",
    "lisbeth": "49493e99d56032b66923471f1fa90597d7f8c34d5560747b89f3338f268fe268",
    "erika": "793de0fd24724f29756e62f8c18d6e9aa66879d7c827e164b98f6b1ea5542012",
}


_RECENT_FACTORY_DIGESTS = {
    "saga": "f35f763ca159adfbf3bd7a228bc1492b9f757779faaac81a786da227cec79146",
    "lisbeth": "c7f9f82b3209c6073b95c536871a7ad2ef1c19c67e042b4ab517d016b97843d1",
    "salander": "04352deff1caaf6fae7c20a6074ebddb81b0b6ca0ad98360d1eb7752d7caa074",
    "wasp": "d7ae633b37eb66d5c50e0790f91c111e5ed25d1157a5e7cbdab35788cb12f39c",
    "mikael": "87c7047b92a0a52e309e82d9f3d97ae3a51a5c5df1a3fab5954fdf1c7d4c12bf",
    "erika": "34af9c6e97e87aced19301cecb42eae2c44f745c08d04541761a263d758c8379",
}


def is_old_factory_persona(agent_id: str, raw: str) -> bool:
    digests = (_FACTORY_DIGESTS.get(agent_id), _RECENT_FACTORY_DIGESTS.get(agent_id))
    return bool(any(digests) and sha256(raw.encode()).hexdigest() in digests)
