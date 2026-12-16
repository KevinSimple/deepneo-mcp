# Demo script

Two ways to show the DeepNeo-CL MCP server working. Both use only **public
textbook epitopes** (influenza M1 `GILGFVFTL`, CMV pp65 `NLVPMVATV`) and public
HLA alleles — **no proprietary sequences, model weights, or training details are
involved**; prediction runs on the public live service.

## A. In Claude (for a GIF)

After registering the server (see [README](README.md)), ask Claude these in
order. This is the recording that best shows the "Applied AI" story — natural
language in, tool calls out.

1. **Which model am I talking to?**
   > *Use the deepneo tools to tell me which model is live and what it predicts.*

2. **Predict known epitopes (with a sanity check):**
   > *Predict binding and presentation for GILGFVFTL, NLVPMVATV and SIINFEKL on
   > HLA-A\*02:01. Which are presented?*

   (GILGFVFTL and NLVPMVATV are classic A\*02:01 binders; SIINFEKL is a mouse
   epitope and should come back a non-binder — a nice live sanity check.)

3. **The flagship — design candidates from a protein:**
   > *Scan the protein fragment ILSPLTKGILGFVFTLTV for the best MHC-I candidate
   > peptides on HLA-A\*02:01, ranked by presentation.*

   Claude tiles the fragment and surfaces the immunodominant epitope
   **GILGFVFTL** as the #1 candidate.

4. **Quote the benchmark:**
   > *How does DeepNeo-CL compare to NetMHCpan-4.2c and BigMHC on the fair
   > benchmark?*

## B. In a terminal (deterministic, no client needed)

```bash
pip install -e .
python scripts/demo.py
```

This prints the exact tool outputs (model info → predictions → candidate design
→ benchmark table) in one pass — easy to screen-record or paste into a writeup.
