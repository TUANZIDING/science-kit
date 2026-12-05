---
name: sci-bio-gene-protein-lookup
description: Look up genes and proteins — symbol/alias/ID conversion, coordinates, transcripts, orthologues, variant consequences (VEP), protein function, domains, GO terms, tissue expression and antibodies. Sources MyGene.info, Ensembl, UniProt, InterPro, QuickGO, Human Protein Atlas, OLS, Antibody Registry. 基因/蛋白查询、ID转换、结构域、本体术语。
---

# Gene and protein lookups

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Symbol/alias → Entrez, Ensembl, UniProt, summary, GO | `scitools gene TGFBR2 [--species mouse]` |
| Coordinates, biotype, canonical transcript | `scitools ensembl TGFBR2 [--transcripts]` |
| Genes in a region | `scitools ensembl --region 3:30600000-30700000` |
| Orthologues across species | `scitools ensembl TGFBR2 --orthologues --target mus_musculus` |
| What a variant does | `scitools vep --rsid rs699` · `scitools vep --region "3:30691872-30691872" --allele A` |
| Sequence (genomic/cds/protein) | `scitools seq --id ENSG00000163513 --type protein` |
| Protein function, domains, localisation, disease links | `scitools protein P37173 [--sequence]` |
| InterPro families and domain positions | `scitools interpro P37173` |
| GO annotations with evidence codes | `scitools go P37173 --aspect biological_process` |
| Tissue/subcellular expression | `scitools hpa TGFBR2` |
| Ontology term (EFO/MONDO/GO/UBERON/HP/CL) | `scitools ols "muscle fibrosis"` |
| Antibodies and RRIDs | `scitools antibody TGFBR2` |

## Rules

- Resolve aliases before anything else; symbols are renamed and differ in
  case between human (TGFBR2) and mouse (Tgfbr2).
- Say which genome build coordinates are on (Ensembl REST is GRCh38; older
  papers use GRCh37/hg19 — they are not interchangeable).
- GO evidence codes matter: IEA is computational, IDA/IPI are experimental.
  Report the code with the term.
- An RRID is what makes an antibody citable — give it, not just the catalog
  number.
- Name the database and the date for every fact you pass on.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
