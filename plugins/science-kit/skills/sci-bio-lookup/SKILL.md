---
name: sci-bio-lookup
description: Look up genes, proteins, pathways, interaction networks, structures and public omics datasets — MyGene.info, UniProt, Reactome, STRING, RCSB PDB, GEO. Use for gene IDs/aliases/function, protein domains and localisation, pathway enrichment of a gene list, PPI networks, available structures, or finding datasets to reanalyse. 基因/蛋白查询、通路富集、互作网络、GEO数据集。
---

# Biology database lookups

`scitools` = `python3 <plugin-root>/scripts/scitools.py` (plugin root = two
directories above this SKILL.md). Each command prints JSON.

| Question | Command |
|---|---|
| Gene symbol/alias → Entrez, Ensembl, UniProt, location, summary, GO BP | `scitools gene TGFBR2 [--species mouse]` |
| Protein function, domains, subcellular location | `scitools protein P37173` or `scitools protein "TGFBR2" --taxon 10090` |
| Reactome over-representation for a gene list | `scitools pathways "TGFBR2,SMAD2,SMAD3,PDGFRA"` (`--species "Mus musculus"`) |
| STRING network edges | `scitools string "TGFBR2,SMAD2,SMAD3" --score 700 [--taxon 10090]` |
| Experimental structures | `scitools pdb "TGF-beta receptor type 2" -n 5` |
| GEO datasets to reanalyse | `scitools geo "fibro-adipogenic progenitor irradiation" -n 10` |

## Rules

- Resolve aliases first (`gene`) — many genes have outdated symbols, and
  mouse/human symbols differ in case (Tgfbr2 vs TGFBR2).
- Enrichment needs a background: Reactome's default is the whole genome; say
  so, and prefer a proper background (all expressed genes) when you compute
  enrichment yourself.
- Report database name + date accessed for every fact you pass on.
- A STRING edge is a functional association (text mining, co-expression,
  experiments…), not proof of physical binding; say which.
- For bulk data downloads (FASTQ, count matrices) give the user the
  accession and link; download only what the analysis needs.

## Paths

`<plugin-root>` is two directories above this SKILL.md (plugin install). If the skills were installed with `install.sh` instead, it is `~/.science-kit`.
