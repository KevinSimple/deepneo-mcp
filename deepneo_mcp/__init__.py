"""DeepNeo-CL MCP server.

A Model Context Protocol server that lets any MCP client (Claude Desktop,
Claude Code, etc.) query the DeepNeo-CL peptide–MHC class I predictor and its
published benchmark record in plain language.

Prediction tools call the live DeepNeo-CL service at
https://deepneo.kevinwanglab.org (no model weights required). Benchmark tools
read the published, peer-review-grade result ledgers bundled under ``data/``.
"""

__version__ = "0.1.0"
