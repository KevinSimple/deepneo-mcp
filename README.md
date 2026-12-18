# DeepNeo-CL MCP Server

Talk to a real protein language model from inside Claude.

![DeepNeo-CL MCP server demo — scan a protein and rank neoantigen candidates; the known influenza epitope GILGFVFTL surfaces as the #1 hit](docs/demo.gif)

This is a [Model Context Protocol](https://modelcontextprotocol.io) server that
wraps **[DeepNeo-CL](https://deepneo.kevinwanglab.org/v42/)** — a LoRA-adapted
ESM2 protein language model for **MHC-I peptide binding & presentation
prediction** — and its published, peer-review-grade benchmark record. Once
registered, an MCP client such as Claude Desktop or Claude Code can predict
peptide–HLA binding, browse allele coverage, and quote benchmark numbers in
plain language:

> *"Is the influenza peptide GILGFVFTL predicted to be presented on HLA-A\*02:01?
> How does DeepNeo compare to NetMHCpan on that allele?"*
>
> *"Scan this tumour protein for the best neoantigen candidates on HLA-A\*02:01
> and HLA-B\*07:02."* → the model tiles the protein and ranks every k-mer; for a
> flu M1 fragment it surfaces the known epitope **GILGFVFTL** as the top hit.

Prediction tools call the **live DeepNeo-CL service** — so **no model weights,
GPU, or local setup are required**; inference happens server-side. Benchmark
tools read the bundled CC-BY result ledgers and work fully offline.

## Why this exists

DeepNeo-CL is a research model with a live API and a public benchmark record
([Zenodo DOI](https://doi.org/10.5281/zenodo.23073342)). This server turns that
into a conversational tool: instead of crafting HTTP calls or reading JSON, a
scientist (or an agent) asks questions and gets structured answers, with the
binder thresholds, IC50 conversion, and honest benchmark framing built in.

## Tools

| Tool | What it does |
|---|---|
| `design_candidate_peptides` | **Neoantigen candidate design.** Scan a whole protein: tile it into 8–11mers, score every k-mer against each HLA allele, and return a ranked shortlist of the most likely-presented peptides. |
| `predict_peptide_mhc` | Predict BA score, IC50 (nM), affinity class, EL/presentation probability and binder/presented calls for one or many peptide–HLA pairs (live model). |
| `list_supported_alleles` | Browse/filter the supported HLA allele catalog. |
| `check_allele_supported` | Check whether a specific allele is supported. |
| `model_info` | Live service status, model version, and output legend. |
| `benchmark_summary` | All models ranked by AUROC with 95% CIs, plus DeepNeo's paired DeLong / per-allele Wilcoxon comparisons. |
| `per_allele_performance` | Per-HLA-allele AUROC, DeepNeo vs NetMHCpan-4.2c, on identical rows. |
| `model_card` | Identity, base encoder, training-data provenance, checkpoint hashes, intended use and limitations. |

## Install

```bash
git clone <this-repo> deepneo-mcp && cd deepneo-mcp
python -m venv .venv && . .venv/Scripts/activate   # or `source .venv/bin/activate`
pip install -e .
```

Verify the live wiring (needs network):

```bash
python scripts/smoke_live.py
```

Run the test suite (no network):

```bash
pip install pytest && pytest -q
```

## Register with a client

**Claude Desktop** — Settings → Developer → Edit Config, then add (see
[`examples/claude_desktop_config.json`](examples/claude_desktop_config.json)):

```json
{
  "mcpServers": {
    "deepneo": { "command": "deepneo-mcp", "env": { "DEEPNEO_MODEL_VERSION": "v42" } }
  }
}
```

**Claude Code** — `claude mcp add deepneo -- deepneo-mcp`, or drop the same
block into a project `.mcp.json`.

Restart the client; ask it to *"use the deepneo tools to predict SIINFEKL on
HLA-A\*02:01."*

## Configuration

All optional, via environment variables:

| Variable | Default | Meaning |
|---|---|---|
| `DEEPNEO_MODEL_VERSION` | `v42` | `v42` (model of record) or `v41` |
| `DEEPNEO_BASE_URL` | `https://deepneo.kevinwanglab.org` | Service origin (point at a local deploy if you run one) |
| `DEEPNEO_TIMEOUT` | `30` | Per-request HTTP timeout (seconds) |
| `DEEPNEO_MAX_PAIRS` | `100` | Max pairs per `predict_peptide_mhc` call |
| `DEEPNEO_CONCURRENCY` | `8` | Parallel in-flight prediction requests (batch scoring) |
| `DEEPNEO_DESIGN_MAX_PAIRS` | `500` | Max tiled pairs for `design_candidate_peptides` |

## Output legend

- **BA score** — binding-affinity head output in [0, 1]; higher = tighter. IC50
  (nM) is derived as `10 ** ((1 - ba) * log10(50000))`; **binder** = IC50 ≤ 500 nM.
- **EL prob** — eluted-ligand / presentation probability in [0, 1]; **presented**
  at ≥ 0.5.
- Predictions are a 5-fold ensemble mean.

## Honest scope

DeepNeo-CL is for **research use — ranking candidate MHC-I peptides. It is not a
clinical tool.** On the *fair primary* benchmark it beats NetMHCpan-4.2c and
MixMHCpred, is on par with MHCflurry-2.0, and trails BigMHC — no single model
wins everywhere. The two bundled benchmarks (`mono_el_v2`, `transphla`) use
different corpora and their numbers are not comparable.

## Credits

- Model & benchmark record: **DeepNeo-CL v4.2**, Kevin Wang, 2026 —
  https://deepneo.kevinwanglab.org/v42/ · [Zenodo](https://doi.org/10.5281/zenodo.23073342)
- Bundled `data/` files are redistributed under **CC BY 4.0** (see
  [`data/README.md`](data/README.md)). Server code is MIT (see `LICENSE`).
