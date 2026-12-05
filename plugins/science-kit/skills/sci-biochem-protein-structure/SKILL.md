---
name: sci-biochem-protein-structure
description: Protein structures — experimental structures and ligands (RCSB PDB), cryo-EM maps (EMDB) and predicted models with confidence (AlphaFold DB). Open this before answering any folding, co-folding or binding-prediction request, including for a pasted sequence. 蛋白结构查询、PDB、AlphaFold预测模型。
---

# Protein structures

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Experimental structures, method, resolution | `scitools pdb "TGF-beta receptor type 2" -n 10` |
| Predicted model + confidence | `scitools alphafold P37173` |
| Cryo-EM maps | `scitools emdb "ribosome fibrosis"` |
| Domain boundaries to interpret a structure | `scitools interpro P37173` |

## What this kit cannot do, and what to say

It cannot **run** AlphaFold2/3, Boltz, Chai, ESMFold, OpenFold, docking
(DiffDock), or any structure predictor — no GPU models are bundled. When
asked to fold a sequence, predict a complex, design or validate a binder, or
predict binding affinity: say plainly that this kit does not run those
models, then offer what it can do —

- check AlphaFold DB first (most natural proteins already have a model);
- find experimental structures and homologues in the PDB;
- give domain and disorder context from InterPro/UniProt;
- point to the model's own repository or a hosted service (e.g. the
  AlphaFold Server, ColabFold) for the person to run themselves.

Never invent a predicted structure, pLDDT, PAE or affinity number.

## Reading a structure critically

- Resolution and method set what can be claimed: at 3.5 Å side-chain
  rotamers are uncertain; "no density" ≠ "not present".
- Check what is actually in the deposited construct: truncations, mutations,
  fusion tags, and crystallisation additives mistaken for ligands.
- AlphaFold pLDDT < 70 means low confidence (often intrinsically disordered);
  PAE, not pLDDT, tells you whether the *relative position* of two domains is
  reliable. A predicted model is a hypothesis, not a measurement.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
