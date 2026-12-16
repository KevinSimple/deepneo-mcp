# Bundled benchmark data

These files are copied verbatim from the public DeepNeo-CL v4.2 research record
and are served read-only by this MCP server's benchmark tools.

| File | Source |
|---|---|
| `multiway_mono_el_v2_strictdisjoint.json` | `deepneo-pub/v42_paper2/results/` |
| `multiway_transphla_exactdisjoint.json` | `deepneo-pub/v42_paper2/results/` |
| `mono_el_v2_strictdisjoint_report_10kboot_per_allele.csv` | `deepneo-pub/v42_paper2/results/` |
| `transphla_exactdisjoint_report_10kboot_per_allele.csv` | `deepneo-pub/v42_paper2/results/` |
| `model_card.md` | `deepneo-pub/v42_paper2/MODEL_CARD.md` |

**Provenance / citation.** Wang, K. *DeepNeo-CL v4.2: a LoRA-adapted protein
language model for MHC-I peptide binding and presentation — benchmark & model
card.* 2026. Zenodo. https://doi.org/10.5281/zenodo.23073342

Licensed **CC BY 4.0** (same as the source record). The two canonical
benchmarks are `mono_el_v2` (strict 8-mer-disjoint, the *fair primary*) and
`TransPHLA` (exact-pair-disjoint, *secondary*); their numbers are not
comparable and must not be quoted together.
