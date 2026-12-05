---
name: sci-chem-small-molecules
description: Small molecules — resolve a name/CAS/SMILES/InChIKey and get properties and hazards (PubChem), ontology roles (ChEBI), measured binding affinities (BindingDB, ChEMBL) and enzymatic reactions (Rhea); similarity search for analogues. 小分子查询、理化性质、结合亲和力、类似物。
---

# Small molecules

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Resolve a compound, properties | `scitools pubchem aspirin [--synonyms]` · `--namespace smiles "CC(=O)Oc1ccccc1C(=O)O"` |
| Analogues by 2-D similarity | `scitools pubchem-similar "CC(=O)Oc1ccccc1C(=O)O" --threshold 90` |
| Ontology roles and classes | `scitools chebi aspirin` |
| Measured Ki/Kd/IC50 for a target | `scitools bindingdb P37173` · `scitools bioactivity --target CHEMBL1800 --type IC50` |
| Compound with mechanism and phase | `scitools chembl pirfenidone` |
| Reactions of a compound or enzyme | `scitools rhea "CHEBI:15377"` |

## Rules

- **An InChIKey or SMILES identifies a compound; a name does not.** Salts,
  stereoisomers and hydrates share names and behave differently — resolve to
  a structure and say which form you mean.
- Affinities are assay-dependent. Report the value *with* its type (Ki vs
  IC50), assay, target construct and the source paper; IC50 depends on
  substrate concentration and is not comparable across assays.
- Computed properties (XLogP, TPSA) are predictions. Lipinski-style rules are
  heuristics, not filters for real projects.
- For in-cell work, solubility, stability and off-targets matter more than
  potency; selectivity needs a counter-screen, and a "selective" inhibitor is
  only selective at a stated concentration.
- Hazard and handling information must come from the supplier's SDS, not from
  a database summary.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
