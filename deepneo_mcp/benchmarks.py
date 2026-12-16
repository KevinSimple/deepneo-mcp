"""Read and format the bundled DeepNeo-CL v4.2 benchmark ledgers.

Two canonical benchmarks are bundled (see ``data/README.md``). Their numbers
are **not comparable** and are never mixed:

* ``mono_el_v2`` — strict 8-mer-disjoint mono-allelic eluted-ligand set, all
  source studies post-date every compared model (the *fair primary* benchmark).
* ``transphla`` — the classic TransPHLA set, exact-pair-decontaminated
  (*secondary* corroboration only; temporally confounded for 2023+ models).

All formatting is deterministic and reads only the local JSON/CSV — no network.
"""
from __future__ import annotations

import csv
import json
from pathlib import Path

_DATA = Path(__file__).resolve().parent.parent / "data"

# friendly name -> (multiway json, per-allele csv, one-line description)
BENCHMARKS: dict[str, tuple[str, str, str]] = {
    "mono_el_v2": (
        "multiway_mono_el_v2_strictdisjoint.json",
        "mono_el_v2_strictdisjoint_report_10kboot_per_allele.csv",
        "fair primary — strict 8-mer-disjoint, post-cutoff mono-allelic eluted ligands",
    ),
    "transphla": (
        "multiway_transphla_exactdisjoint.json",
        "transphla_exactdisjoint_report_10kboot_per_allele.csv",
        "secondary — classic TransPHLA set, exact-pair-decontaminated",
    ),
}

# Pretty labels for the model keys used in the result JSON.
_MODEL_LABELS = {
    "deepneo_v42_EL": "DeepNeo-CL v4.2 (EL / presentation)",
    "deepneo_v42_BA": "DeepNeo-CL v4.2 (BA / affinity)",
    "netmhcpan_v42": "NetMHCpan-4.2c",
    "mhcflurry_presentation": "MHCflurry-2.0 (presentation)",
    "mhcflurry_affinity": "MHCflurry-2.0 (affinity)",
    "bigmhc_el": "BigMHC (EL)",
    "mixmhcpred": "MixMHCpred v3",
}


def _resolve(benchmark: str) -> tuple[str, str, str]:
    key = (benchmark or "mono_el_v2").lower().strip()
    if key not in BENCHMARKS:
        raise KeyError(
            f"unknown benchmark '{benchmark}'. Choose one of: {', '.join(BENCHMARKS)}"
        )
    return BENCHMARKS[key]


def load_multiway(benchmark: str = "mono_el_v2") -> dict:
    json_name, _, _ = _resolve(benchmark)
    return json.loads((_DATA / json_name).read_text(encoding="utf-8"))


def format_summary(benchmark: str = "mono_el_v2") -> str:
    """Markdown: all models ranked by AUROC, plus DeepNeo's paired comparisons."""
    json_name, _, desc = _resolve(benchmark)
    d = load_multiway(benchmark)
    models = d.get("models", {})

    rows = sorted(
        models.items(),
        key=lambda kv: kv[1].get("auroc", 0.0),
        reverse=True,
    )
    lines = [
        f"## DeepNeo-CL v4.2 benchmark — `{d.get('benchmark', benchmark)}`",
        f"*{desc}*",
        "",
        f"n = {d.get('n_rows'):,} rows · {d.get('n_pos'):,} positives · "
        f"{d.get('n_alleles')} alleles. AUROC with 95% bootstrap CI (10k).",
        "",
        "| Rank | Model | AUROC | 95% CI | AUPR | Coverage |",
        "|---:|---|---:|---|---:|---:|",
    ]
    for i, (key, m) in enumerate(rows, 1):
        label = _MODEL_LABELS.get(key, key)
        auroc = m.get("auroc")
        ci = m.get("auroc_ci95") or [None, None]
        aupr = m.get("aupr")
        cov = m.get("coverage_pct")
        ci_s = f"{ci[0]:.3f}–{ci[1]:.3f}" if ci[0] is not None else "—"
        star = " ⭐" if key.startswith("deepneo") else ""
        lines.append(
            f"| {i} | {label}{star} | {auroc:.4f} | {ci_s} | "
            f"{aupr:.4f} | {cov * 100:.1f}% |"
        )

    # Paired comparisons for the headline DeepNeo EL model.
    paired = d.get("paired", {})
    head = [k for k in paired if k.startswith("deepneo_v42_EL__vs__")]
    if head:
        lines += ["", "### DeepNeo-CL EL vs. each reference (paired, same rows)", ""]
        lines += ["| Comparison | ΔAUROC | DeLong p | Per-allele Wilcoxon |", "|---|---:|---:|---|"]
        for k in head:
            other = k.split("__vs__")[1]
            dl = paired[k].get("delong", {})
            wx = paired[k].get("wilcoxon_per_allele", {})
            delta = dl.get("delta")
            p = dl.get("p")
            wins = wx.get("n_wins_a")
            nall = wx.get("n_alleles")
            wp = wx.get("p")
            delta_s = f"{delta:+.4f}" if delta is not None else "—"
            p_s = f"{p:.2e}" if isinstance(p, (int, float)) else "—"
            wx_s = (
                f"wins {wins}/{nall}, p={wp:.3g}"
                if wins is not None and wp is not None
                else "—"
            )
            lines.append(f"| vs {_MODEL_LABELS.get(other, other)} | {delta_s} | {p_s} | {wx_s} |")

    lines += [
        "",
        "> Positive ΔAUROC / low DeLong p = DeepNeo ahead on identical rows. "
        "On the fair primary benchmark DeepNeo beats NetMHCpan-4.2c and MixMHCpred, "
        "is on par with MHCflurry-2.0, and trails BigMHC — no single model wins "
        "everywhere. Research use only; not a clinical tool.",
    ]
    return "\n".join(lines)


def format_per_allele(benchmark: str = "mono_el_v2", allele: str | None = None) -> str:
    """Markdown: DeepNeo vs NetMHCpan-4.2c AUROC per HLA allele."""
    _, csv_name, desc = _resolve(benchmark)
    path = _DATA / csv_name
    reader = csv.DictReader(path.read_text(encoding="utf-8").splitlines())
    rows = list(reader)
    if allele:
        want = allele.strip().upper()
        rows = [r for r in rows if want in r.get("hla_allele", "").upper()]
        if not rows:
            return f"No allele matching '{allele}' in benchmark `{benchmark}`."

    lines = [
        f"## Per-allele AUROC — `{benchmark}`",
        f"*{desc}*",
        "",
        "| HLA allele | n | pos | DeepNeo AUROC | NetMHCpan-4.2c AUROC | Δ |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    def _f(v):
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    for r in rows:
        dn = _f(r.get("deepneo_auroc"))
        net = _f(r.get("netmhcpan_auroc"))
        dn_s = f"{dn:.4f}" if dn is not None else "—"
        net_s = f"{net:.4f}" if net is not None else "n/a"
        delta_s = f"{dn - net:+.4f}" if (dn is not None and net is not None) else "—"
        lines.append(
            f"| {r.get('hla_allele')} | {r.get('deepneo_n')} | "
            f"{r.get('deepneo_n_pos')} | {dn_s} | {net_s} | {delta_s} |"
        )
    lines.append("")
    lines.append("> NetMHCpan 'n/a' = allele unsupported by NetMHCpan-4.2 (excluded from paired tests).")
    return "\n".join(lines)


def model_card_text() -> str:
    return (_DATA / "model_card.md").read_text(encoding="utf-8")
