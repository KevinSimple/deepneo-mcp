"""DeepNeo-CL MCP server (FastMCP).

Exposes the DeepNeo-CL peptide–MHC class I predictor and its published
benchmark record as Model Context Protocol tools, so an MCP client such as
Claude can predict binding, explore allele coverage, and quote benchmark
numbers in plain language.

Prediction tools call the live service (default
https://deepneo.kevinwanglab.org, model v4.2); benchmark tools read bundled,
CC-BY result ledgers. Run with:  ``python -m deepneo_mcp``
"""
from __future__ import annotations

import re

from mcp.server.fastmcp import FastMCP

from . import benchmarks, config, design
from .live import DeepNeoError, LiveClient, normalise_allele, validate_peptide

mcp = FastMCP("deepneo")

_SPLIT = re.compile(r"[,\t ]+")


def _client() -> LiveClient:
    return LiveClient()


# ---------------------------------------------------------------------------
# Prediction (live model)
# ---------------------------------------------------------------------------
@mcp.tool()
def predict_peptide_mhc(entries: list[str], allele: str | None = None) -> str:
    """Predict MHC-I binding affinity and presentation for peptide–HLA pairs.

    Uses the live DeepNeo-CL model (no weights needed locally). Each item in
    ``entries`` is either ``"PEPTIDE HLA-A*02:01"`` (peptide and allele,
    separated by a space, comma or tab) or a bare ``"PEPTIDE"`` — in which case
    the ``allele`` argument is applied to it. Peptides must be 8–14 standard
    amino acids; alleles are normalised to ``HLA-A*02:01`` form.

    Returns, per pair: BA score (0–1, higher = tighter), derived IC50 (nM) and
    affinity class, EL/presentation probability, and binder/presented calls.
    """
    pairs: list[tuple[str, str]] = []
    errors: list[str] = []
    for raw in entries:
        toks = [t for t in _SPLIT.split(str(raw).strip()) if t]
        if not toks:
            continue
        if len(toks) == 1:
            if not allele:
                errors.append(f"'{raw}' has no allele and no default `allele` given")
                continue
            pep, al = toks[0], allele
        else:
            pep, al = toks[0], toks[1]
        err = validate_peptide(pep)
        if err:
            errors.append(err)
            continue
        pairs.append((pep.upper(), normalise_allele(al)))

    if not pairs:
        msg = "No valid (peptide, allele) pairs to score."
        return msg + ("\n\nIssues:\n- " + "\n- ".join(errors) if errors else "")
    if len(pairs) > config.MAX_PAIRS:
        return f"Too many pairs ({len(pairs)} > {config.MAX_PAIRS}). Split into smaller batches."

    try:
        client = _client()
        health = client.health()
        results = client.predict_many(pairs)
    except DeepNeoError as e:
        return f"Could not reach the live DeepNeo-CL service: {e}"

    model = health.get("model", config.MODEL_VERSION)
    lines = [
        f"DeepNeo-CL predictions ({model}, {len(results)} pair(s)):",
        "",
        "| Peptide | HLA | BA score | IC50 (nM) | Affinity | EL prob | Binder? | Presented? |",
        "|---|---|---:|---:|---|---:|:--:|:--:|",
    ]
    for r in results:
        binder = "✅" if r.get("ba_binder") else "—"
        pres = "✅" if r.get("el_presented") else "—"
        el = r.get("el_score")
        el_s = f"{el:.4f}" if isinstance(el, (int, float)) else "—"
        flags = []
        if not r.get("valid_peptide", True):
            flags.append("invalid peptide")
        if not r.get("supported_allele", True):
            flags.append("allele not supported")
        note = f" ⚠️ {'; '.join(flags)}" if flags else ""
        lines.append(
            f"| {r.get('peptide')} | {r.get('hla_allele')} | "
            f"{r.get('ba_score')} | {r.get('ic50_nm')} | {r.get('affinity')} | "
            f"{el_s} | {binder} | {pres} |{note}"
        )
    if errors:
        lines += ["", "Skipped inputs:", *[f"- {e}" for e in errors]]
    lines += [
        "",
        "_BA = binding affinity (IC50 ≤ 500 nM ⇒ binder); EL = eluted-ligand / "
        "presentation probability. Research use only — not a clinical tool._",
    ]
    return "\n".join(lines)


@mcp.tool()
def design_candidate_peptides(
    protein_sequence: str,
    hla_alleles: list[str],
    lengths: list[int] | None = None,
    top_n: int = 20,
    rank_by: str = "el",
) -> str:
    """Scan a protein for the most likely-presented MHC-I peptides (neoantigen
    candidate design).

    Tiles ``protein_sequence`` into every 8–11mer (override with ``lengths``),
    scores each k-mer against each allele in ``hla_alleles`` with the live
    DeepNeo-CL model, and returns the top ``top_n`` (peptide, allele) candidates
    ranked by ``rank_by`` — ``"el"`` (presentation probability, default) or
    ``"ba"`` (binding affinity). Use this to answer "which peptides from this
    protein are worth pursuing on these HLA types?".
    """
    lens = design.normalise_lengths(lengths)
    err = design.validate_sequence(protein_sequence, lens)
    if err:
        return f"Cannot design candidates: {err}."

    alleles = [normalise_allele(a) for a in hla_alleles if str(a).strip()]
    if not alleles:
        return "Provide at least one HLA allele, e.g. HLA-A*02:01."
    rank_by = rank_by.lower().strip()
    if rank_by not in ("el", "ba"):
        return "rank_by must be 'el' (presentation) or 'ba' (affinity)."

    tiled = design.tile_peptides(protein_sequence, lens)
    pairs = [(pep, al) for al in alleles for pep in tiled]
    if len(pairs) > config.DESIGN_MAX_PAIRS:
        return (
            f"This scan needs {len(pairs):,} predictions "
            f"({len(tiled):,} peptides × {len(alleles)} alleles), over the "
            f"{config.DESIGN_MAX_PAIRS:,} cap. Use a shorter sequence/region, "
            f"fewer lengths, or fewer alleles (or raise DEEPNEO_DESIGN_MAX_PAIRS)."
        )

    try:
        results = _client().predict_many(pairs)
    except DeepNeoError as e:
        return f"Could not reach the live DeepNeo-CL service: {e}"

    for r, (pep, _al) in zip(results, pairs):
        pos = tiled.get(pep, [])
        r["start_pos"] = pos[0] if pos else None
        r["length"] = len(pep)

    def _key(r: dict):
        if rank_by == "el" and isinstance(r.get("el_score"), (int, float)):
            return r["el_score"]
        return r.get("ba_score") or 0.0

    ranked = sorted(results, key=_key, reverse=True)
    n_presented = sum(1 for r in results if r.get("el_presented"))
    n_binders = sum(1 for r in results if r.get("ba_binder"))
    metric = "presentation (EL)" if rank_by == "el" else "binding affinity (BA)"

    lines = [
        f"## Candidate MHC-I peptides — ranked by {metric}",
        "",
        f"Scanned {len(tiled):,} unique {'/'.join(map(str, lens))}-mers × "
        f"{len(alleles)} allele(s) = {len(pairs):,} predictions. "
        f"{n_presented} predicted presented (EL ≥ 0.5); {n_binders} predicted "
        f"binders (IC50 ≤ 500 nM). Top {min(top_n, len(ranked))}:",
        "",
        "| Rank | Peptide | Pos | HLA | EL prob | BA score | IC50 (nM) | Affinity | Presented? |",
        "|---:|---|---:|---|---:|---:|---:|---|:--:|",
    ]
    for i, r in enumerate(ranked[:top_n], 1):
        el = r.get("el_score")
        el_s = f"{el:.4f}" if isinstance(el, (int, float)) else "—"
        pres = "✅" if r.get("el_presented") else "—"
        lines.append(
            f"| {i} | {r.get('peptide')} | {r.get('start_pos')} | "
            f"{r.get('hla_allele')} | {el_s} | {r.get('ba_score')} | "
            f"{r.get('ic50_nm')} | {r.get('affinity')} | {pres} |"
        )
    lines += [
        "",
        "_Pos = 1-based start in the input protein. Candidates are predictions to "
        "prioritise experimental validation — research use only, not a clinical tool._",
    ]
    return "\n".join(lines)


@mcp.tool()
def list_supported_alleles(contains: str | None = None, limit: int = 60) -> str:
    """List HLA alleles the live DeepNeo-CL model supports.

    The catalog is large (hundreds of alleles), so pass ``contains`` to filter
    by substring (case-insensitive), e.g. ``"A*02"`` or ``"B*57"``. ``limit``
    caps how many matches are shown.
    """
    try:
        alleles = _client().alleles()
    except DeepNeoError as e:
        return f"Could not reach the live DeepNeo-CL service: {e}"

    total = len(alleles)
    if contains:
        # The catalog lists alleles as 'HLA-A02:01' while predictions use the
        # 'HLA-A*02:01' form, so match with the '*' stripped from both sides.
        q = contains.strip().upper().replace("*", "")
        matches = [a for a in alleles if q in a.upper().replace("*", "")]
    else:
        matches = alleles
    shown = matches[:limit]
    head = (
        f"{total} alleles supported"
        + (f"; {len(matches)} match '{contains}'" if contains else "")
        + f" (showing {len(shown)}):"
    )
    return head + "\n\n" + ", ".join(shown) + (
        f"\n\n… and {len(matches) - len(shown)} more." if len(matches) > len(shown) else ""
    )


@mcp.tool()
def check_allele_supported(allele: str) -> str:
    """Check whether a given HLA allele is supported by the live DeepNeo-CL model."""
    al = normalise_allele(allele)
    try:
        probe = _client().predict_one("SIINFEKL", al)
    except DeepNeoError as e:
        return f"Could not reach the live DeepNeo-CL service: {e}"
    ok = probe.get("supported_allele")
    return (
        f"{al}: {'supported ✅' if ok else 'NOT supported ❌'} by the live model "
        f"({probe.get('model')}). Use `list_supported_alleles` to browse the catalog."
    )


@mcp.tool()
def model_info() -> str:
    """Report the live DeepNeo-CL service status, model version, and output legend."""
    try:
        h = _client().health()
    except DeepNeoError as e:
        return f"Could not reach the live DeepNeo-CL service: {e}"
    return (
        f"DeepNeo-CL live service\n"
        f"- Endpoint: {config.api_base()}\n"
        f"- Status: {h.get('status')}\n"
        f"- Model: {h.get('model')}\n"
        f"- Task: MHC-I peptide binding affinity (BA) + eluted-ligand / "
        f"presentation (EL)\n"
        f"- Outputs: ba_score (0–1), ic50_nm, affinity class, el_score (0–1), "
        f"binder (IC50 ≤ 500 nM), presented (EL ≥ 0.5)\n"
        f"- Base encoder: ESM2-35M + LoRA, 5-fold ensemble (see `model_card`).\n"
        f"- Research use only; not a clinical tool."
    )


# ---------------------------------------------------------------------------
# Benchmark record (bundled, offline)
# ---------------------------------------------------------------------------
@mcp.tool()
def benchmark_summary(benchmark: str = "mono_el_v2") -> str:
    """Headline benchmark table: every model ranked by AUROC, plus DeepNeo's
    paired (same-rows) comparisons with DeLong p-values and per-allele Wilcoxon.

    ``benchmark`` is ``"mono_el_v2"`` (fair primary) or ``"transphla"``
    (secondary). Numbers from the two benchmarks are not comparable.
    """
    try:
        return benchmarks.format_summary(benchmark)
    except KeyError as e:
        return str(e)


@mcp.tool()
def per_allele_performance(benchmark: str = "mono_el_v2", allele: str | None = None) -> str:
    """Per-HLA-allele AUROC: DeepNeo-CL vs NetMHCpan-4.2c on identical rows.

    ``benchmark`` is ``"mono_el_v2"`` or ``"transphla"``. Pass ``allele`` (e.g.
    ``"B*07:02"``) to show just matching alleles.
    """
    try:
        return benchmarks.format_per_allele(benchmark, allele)
    except KeyError as e:
        return str(e)


@mcp.tool()
def model_card() -> str:
    """Return the DeepNeo-CL v4.2 model card: identity, base encoder, training-
    data provenance, trained-checkpoint hashes, intended use and limitations."""
    return benchmarks.model_card_text()


def main() -> None:
    """Entry point: run the MCP server over stdio."""
    mcp.run()


if __name__ == "__main__":
    main()
