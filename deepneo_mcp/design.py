"""Peptide tiling for MHC-I candidate design — pure, no network.

Given a protein sequence, slide windows of the canonical MHC-I lengths (8–11mers
by default) to enumerate every candidate peptide, remembering where each one
starts. Scoring and ranking are done elsewhere (via the live model); this module
only produces the candidate set so it can be unit-tested deterministically.
"""
from __future__ import annotations

DEFAULT_LENGTHS = (8, 9, 10, 11)
_STANDARD_AA = set("ACDEFGHIKLMNPQRSTVWY")


def clean_sequence(sequence: str) -> str:
    """Upper-case and strip whitespace/newlines (e.g. pasted FASTA bodies)."""
    return "".join(str(sequence).split()).upper()


def validate_sequence(sequence: str, lengths: tuple[int, ...]) -> str | None:
    """Return an error string if the sequence can't be tiled, else None."""
    seq = clean_sequence(sequence)
    if not seq:
        return "empty protein sequence"
    bad = sorted(set(seq) - _STANDARD_AA)
    if bad:
        return f"sequence has non-standard residues: {', '.join(bad)}"
    if len(seq) < min(lengths):
        return f"sequence length {len(seq)} is shorter than the smallest k-mer ({min(lengths)})"
    return None


def normalise_lengths(lengths) -> tuple[int, ...]:
    """Keep only sane MHC-I k-mer lengths (8–14), de-duplicated and sorted."""
    if not lengths:
        return DEFAULT_LENGTHS
    out = sorted({int(x) for x in lengths if 8 <= int(x) <= 14})
    return tuple(out) or DEFAULT_LENGTHS


def tile_peptides(sequence: str, lengths=DEFAULT_LENGTHS) -> dict[str, list[int]]:
    """Return ``{peptide: [1-based start positions]}`` for all k-mer windows.

    A peptide that recurs at multiple positions is listed once with every start.
    """
    seq = clean_sequence(sequence)
    out: dict[str, list[int]] = {}
    for k in normalise_lengths(lengths):
        for i in range(0, len(seq) - k + 1):
            out.setdefault(seq[i : i + k], []).append(i + 1)
    return out
