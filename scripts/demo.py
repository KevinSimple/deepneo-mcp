"""Deterministic terminal demo of the DeepNeo-CL MCP server.

Reproduces the outputs a Claude client sees when it calls the tools, so you can
screen-record a GIF or paste the results into a writeup. Prediction happens on
the public live service; this script uses only well-known public epitopes and
public HLA alleles — no proprietary sequences, weights, or training details.

Usage:
    pip install -e .      # installs the `mcp` + `httpx` deps the package needs
    python scripts/demo.py
"""
from deepneo_mcp import server


def show(title: str, text: str) -> None:
    print("\n" + "=" * 78)
    print(f"# {title}")
    print("=" * 78)
    print(text)


def main() -> None:
    # 1) Which model is live right now?
    show("model_info()", server.model_info())

    # 2) Score three textbook public epitopes on HLA-A*02:01.
    #    GILGFVFTL (influenza M1) and NLVPMVATV (CMV pp65) are classic A*02:01
    #    binders; SIINFEKL is a mouse epitope and should score as a non-binder.
    show(
        'predict_peptide_mhc(["GILGFVFTL","NLVPMVATV","SIINFEKL"], allele="HLA-A*02:01")',
        server.predict_peptide_mhc(
            ["GILGFVFTL", "NLVPMVATV", "SIINFEKL"], allele="HLA-A*02:01"
        ),
    )

    # 3) Flagship: scan a public influenza M1 fragment for candidate epitopes.
    #    The fragment contains the immunodominant epitope GILGFVFTL — the design
    #    tool should surface it as the top-ranked candidate.
    fragment = "ILSPLTKGILGFVFTLTV"
    show(
        f'design_candidate_peptides("{fragment}", ["HLA-A*02:01"], lengths=[9])',
        server.design_candidate_peptides(
            fragment, ["HLA-A*02:01"], lengths=[9], top_n=6, rank_by="el"
        ),
    )

    # 4) Quote the published benchmark record.
    show('benchmark_summary("mono_el_v2")', server.benchmark_summary("mono_el_v2"))


if __name__ == "__main__":
    main()
