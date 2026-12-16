"""Thin HTTP client for the live DeepNeo-CL prediction service.

The live service exposes a small JSON contract (identical for v4.1 and v4.2):

    GET  {api}/health   -> {"status": "ok", "model": "deepneo_v42"}
    GET  {api}/alleles  -> {"count": 484, "alleles": [...]}
    POST {api}/predict  {"peptide": "SIINFEKL", "hla_allele": "HLA-A*02:01"}
                        -> {"peptide","hla_allele","ba_score","el_score",
                            "ba_binder","el_presented","valid_peptide",
                            "supported_allele","model"}

No model weights are needed on the client side; prediction happens server-side.
"""
from __future__ import annotations

import re
from typing import Any

from . import config
from .affinity import affinity_class, ba_to_ic50_nm

_ALLELE_RE = re.compile(r"([A-C])\*?(\d{2}):?(\d{2})")
_STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")


class DeepNeoError(RuntimeError):
    """Raised when the live service cannot be reached or returns an error."""


def normalise_allele(allele: str) -> str:
    """Coerce loose allele text (``a0201``, ``A*02:01``) to ``HLA-A*02:01``.

    Non-human/odd forms are returned stripped+upper so the server can judge them.
    """
    a = str(allele).strip().upper().replace(" ", "")
    m = _ALLELE_RE.search(a)
    if m:
        return f"HLA-{m.group(1)}*{m.group(2)}:{m.group(3)}"
    return a


def validate_peptide(peptide: str) -> str | None:
    """Return an error string if the peptide is not an 8-14mer of standard AAs."""
    p = str(peptide).strip().upper()
    if not (8 <= len(p) <= 14):
        return f"peptide '{p}' must be 8-14 residues (got {len(p)})"
    bad = sorted(set(p) - _STANDARD_AA)
    if bad:
        return f"peptide '{p}' has non-standard residues: {', '.join(bad)}"
    return None


class LiveClient:
    """Synchronous client against the live DeepNeo-CL service."""

    def __init__(self, api_base: str | None = None, timeout: float | None = None):
        self.api_base = (api_base or config.api_base()).rstrip("/")
        self.timeout = timeout if timeout is not None else config.TIMEOUT

    # -- low-level ---------------------------------------------------------
    def _get(self, path: str) -> Any:
        import httpx

        url = f"{self.api_base}/{path.lstrip('/')}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                r = client.get(url)
                r.raise_for_status()
                return r.json()
        except httpx.HTTPError as e:  # pragma: no cover - network dependent
            raise DeepNeoError(f"GET {url} failed: {e}") from e

    def _post(self, path: str, payload: dict) -> Any:
        import httpx

        url = f"{self.api_base}/{path.lstrip('/')}"
        try:
            with httpx.Client(timeout=self.timeout) as client:
                r = client.post(url, json=payload)
                r.raise_for_status()
                return r.json()
        except httpx.HTTPError as e:  # pragma: no cover - network dependent
            raise DeepNeoError(f"POST {url} failed: {e}") from e

    # -- endpoints ---------------------------------------------------------
    def health(self) -> dict:
        return self._get("health")

    def alleles(self) -> list[str]:
        data = self._get("alleles")
        return list(data.get("alleles", []))

    def predict_one(self, peptide: str, allele: str) -> dict:
        """Predict one (peptide, allele) pair and enrich with IC50 + class."""
        pep = str(peptide).strip().upper()
        al = normalise_allele(allele)
        raw = self._post("predict", {"peptide": pep, "hla_allele": al})
        return self._enrich(raw)

    def predict_many(
        self, pairs: list[tuple[str, str]], concurrency: int | None = None
    ) -> list[dict]:
        """Predict a list of pairs, preserving input order.

        The live API scores one pair per request, so for batches we fan out over
        a small thread pool (``concurrency``, default ``config.CONCURRENCY``) to
        keep latency reasonable without hammering the service.
        """
        if not pairs:
            return []
        n = concurrency if concurrency is not None else config.CONCURRENCY
        if n <= 1 or len(pairs) == 1:
            return [self.predict_one(p, a) for p, a in pairs]

        from concurrent.futures import ThreadPoolExecutor

        with ThreadPoolExecutor(max_workers=min(n, len(pairs))) as pool:
            return list(pool.map(lambda pa: self.predict_one(pa[0], pa[1]), pairs))

    # -- helpers -----------------------------------------------------------
    @staticmethod
    def _enrich(raw: dict) -> dict:
        """Add IC50 (nM) + affinity class derived from the BA score."""
        out = dict(raw)
        ba = raw.get("ba_score")
        if isinstance(ba, (int, float)):
            ic50 = ba_to_ic50_nm(ba)
            out["ic50_nm"] = round(ic50, 1)
            out["affinity"] = affinity_class(ic50)
            out["ba_score"] = round(float(ba), 4)
        if isinstance(raw.get("el_score"), (int, float)):
            out["el_score"] = round(float(raw["el_score"]), 4)
        return out
