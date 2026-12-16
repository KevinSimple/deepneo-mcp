"""Runtime configuration, all overridable by environment variables.

| Env var                  | Default                             | Meaning                               |
|--------------------------|-------------------------------------|---------------------------------------|
| ``DEEPNEO_BASE_URL``     | ``https://deepneo.kevinwanglab.org``| Origin of the live DeepNeo-CL service |
| ``DEEPNEO_MODEL_VERSION``| ``v42``                             | ``v42`` (model of record) or ``v41``  |
| ``DEEPNEO_TIMEOUT``      | ``30``                              | Per-request HTTP timeout, seconds     |
| ``DEEPNEO_MAX_PAIRS``    | ``100``                             | Max (peptide, allele) pairs / predict |
| ``DEEPNEO_CONCURRENCY``  | ``8``                               | Parallel in-flight prediction requests|
| ``DEEPNEO_DESIGN_MAX_PAIRS`` | ``500``                         | Max tiled pairs for the design tool   |
"""
from __future__ import annotations

import os

BASE_URL = os.environ.get("DEEPNEO_BASE_URL", "https://deepneo.kevinwanglab.org").rstrip("/")
MODEL_VERSION = os.environ.get("DEEPNEO_MODEL_VERSION", "v42").lower().strip()
TIMEOUT = float(os.environ.get("DEEPNEO_TIMEOUT", "30"))
MAX_PAIRS = int(os.environ.get("DEEPNEO_MAX_PAIRS", "100"))
CONCURRENCY = max(1, int(os.environ.get("DEEPNEO_CONCURRENCY", "8")))
DESIGN_MAX_PAIRS = int(os.environ.get("DEEPNEO_DESIGN_MAX_PAIRS", "500"))


def api_base() -> str:
    """The ``/api`` root for the selected model version.

    v4.2 (the current model of record) is served under ``/v42``; v4.1 under the
    domain root. Both expose the same ``/api/health``, ``/api/predict`` and
    ``/api/alleles`` JSON contract.
    """
    if MODEL_VERSION == "v41":
        return f"{BASE_URL}/api"
    return f"{BASE_URL}/v42/api"
