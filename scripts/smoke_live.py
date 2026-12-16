"""Manual smoke test against the live DeepNeo-CL service (needs network + httpx).

    python scripts/smoke_live.py

Prints health, a couple of predictions, and an allele-catalog count so you can
confirm the live endpoint and the client wiring before registering the MCP
server with a client.
"""
from deepneo_mcp import config
from deepneo_mcp.live import LiveClient


def main() -> None:
    c = LiveClient()
    print("api_base:", config.api_base())
    print("health:", c.health())
    alleles = c.alleles()
    print("alleles:", len(alleles), "e.g.", alleles[:5])
    for pep, al in [("SIINFEKL", "HLA-A*02:01"), ("GILGFVFTL", "HLA-A*02:01")]:
        print(pep, al, "->", c.predict_one(pep, al))


if __name__ == "__main__":
    main()
