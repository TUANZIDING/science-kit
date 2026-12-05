---
name: sci-biochem-protein-design
description: Protein and binder design requests — inverse folding (ProteinMPNN, SolubleMPNN, LigandMPNN), backbone generation (RFdiffusion) and sequence models (ESM). This kit does not run these models; it says so and gives the practical alternatives. 蛋白设计、反向折叠、binder设计。
---

# Protein design

**This kit runs no design models.** ProteinMPNN, SolubleMPNN, LigandMPNN,
RFdiffusion, ESM-2/ESM-C and similar need GPU weights that are not bundled.
When asked to design sequences for a backbone, generate a binder, redesign a
pocket, or score mutations, say that plainly in one sentence — do not
produce invented sequences, scores or pLDDT values, and do not present a
hand-written "plausible" sequence as a design.

## What to offer instead

1. **Context from databases** (`sci-biochem-protein-structure`,
   `sci-bio-gene-protein-lookup`): existing structures of the target, the
   AlphaFold model and its confidence, domain and interface residues, known
   binders and their affinities (`scitools bindingdb`).
2. **A concrete plan the person can run themselves**, named honestly as a
   plan: which tool, what inputs it needs, what to fix and what to design,
   how many designs, and how they will be filtered and tested.
3. **Help with everything around the model** — writing the input files,
   parsing and ranking outputs, plotting the screen, choosing controls.

## Design-campaign notes worth saying

- Inverse folding keeps the backbone and redesigns the sequence; it cannot
  fix a bad backbone.
- Fix catalytic/interface residues explicitly, or the model designs them away.
- SolubleMPNN when expression/aggregation is the bottleneck; LigandMPNN when
  a cofactor, metal or small molecule sits in the pocket.
- Generate many designs and filter: self-consistency (refold the designed
  sequence and compare to the target backbone, RMSD and pLDDT), then
  diversity, then expression. In-silico success is not binding.
- The experiment decides. Plan the binding assay (SPR/BLI/ITC) and the
  negative controls before ordering genes.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
