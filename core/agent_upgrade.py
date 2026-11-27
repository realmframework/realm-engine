"""Identify untouched personas written by the pre-release starter roster."""

from hashlib import sha256

_FACTORY_DIGESTS = {
    "saga": "bc0050d5b9392981f3f6b5ef80811af56b50ac018d1724a5cc9e751c7bab2b94",
    "lisbeth": "49493e99d56032b66923471f1fa90597d7f8c34d5560747b89f3338f268fe268",
    "blomkvist": "f9ff680862e024776e5cdfa5f1b2ea3db4bd3241cb97560105e645bbe59f4562",
    "plague": "9a47bd7443edd61ce248bdeb33f615669ed25ab3bc116cd7e02a4bd086951942",
    "milton": "e2aa23f3b57680d03d26d1ce42e2634707e67f6ace5e0015924db0aff648bc0c",
    "erika": "793de0fd24724f29756e62f8c18d6e9aa66879d7c827e164b98f6b1ea5542012",
    "annika": "49a15250b3a3a15d6d93d268832698b711adba14292ec9a4c5c29dfcf31a74dc",
    "palmgren": "3f72bbeeea0a00ace313cb2209f9ac347418e05420ba2fe5cd55f491508cda05",
}


def is_old_factory_persona(agent_id: str, raw: str) -> bool:
    return agent_id in _FACTORY_DIGESTS and sha256(raw.encode()).hexdigest() == _FACTORY_DIGESTS[agent_id]
