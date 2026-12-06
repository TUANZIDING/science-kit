# Data sources, terms and attribution

science-kit queries public databases directly over their documented HTTP
interfaces. It stores no data of its own and redistributes none. **You are
the API client**: when you use this kit, the terms below bind you, not the
authors of this repository. Check the terms of any source whose data ends up
in something you publish.

Run `scitools.py doctor` to see which of these your machine can reach.

## Required attribution and conduct

| Source | Host | Terms / licence |
|---|---|---|
| Europe PMC | `www.ebi.ac.uk/europepmc` | [Terms](https://europepmc.org/About) — per-article licences; abstracts and OA full text only |
| NCBI (PubMed, PMC, GEO, PubChem) | `eutils.ncbi.nlm.nih.gov`, `pubchem.ncbi.nlm.nih.gov`, `www.ncbi.nlm.nih.gov` | [NCBI policies](https://www.ncbi.nlm.nih.gov/home/about/policies/) |
| Crossref | `api.crossref.org` | [Metadata terms](https://www.crossref.org/documentation/retrieve-metadata/rest-api/) |
| OpenAlex | `api.openalex.org` | CC0 — [terms](https://docs.openalex.org/) |
| arXiv | `export.arxiv.org` | [API terms](https://info.arxiv.org/help/api/tou.html); per-article licences |
| bioRxiv / medRxiv | `api.biorxiv.org` | [Info](https://www.biorxiv.org/tdm); per-article licences; **not peer reviewed** |
| Ensembl | `rest.ensembl.org` | [EMBL-EBI terms](https://www.ebi.ac.uk/about/terms-of-use) |
| UniProt | `rest.uniprot.org` | CC BY 4.0 — [terms](https://www.uniprot.org/help/license) |
| InterPro, QuickGO, IntAct, Complex Portal, PRIDE, MetaboLights, MGnify, BioStudies/ArrayExpress, EMDB, AlphaFold DB, Rhea, ChEBI, ChEMBL | `www.ebi.ac.uk`, `alphafold.ebi.ac.uk` | [EMBL-EBI terms](https://www.ebi.ac.uk/about/terms-of-use); ChEMBL is CC BY-SA 3.0; AlphaFold DB is CC BY 4.0 |
| MyGene.info | `mygene.info` | [BioThings terms](https://biothings.io/) |
| Reactome | `reactome.org` | CC0 — [licence](https://reactome.org/license) |
| STRING | `string-db.org` | CC BY 4.0 — [terms](https://string-db.org/cgi/access) ; academic use, see site for commercial |
| Human Protein Atlas | `www.proteinatlas.org` | CC BY-SA 3.0 — [licence](https://www.proteinatlas.org/about/licence) |
| OLS4 | `www.ebi.ac.uk/ols4` | Per-ontology licences |
| Antibody Registry | `www.antibodyregistry.org` | [Terms](https://www.antibodyregistry.org/) |
| GTEx Portal | `gtexportal.org` | [Terms](https://gtexportal.org/home/license) — open-access tier only |
| CZ CELLxGENE | `api.cellxgene.cziscience.com` | [Terms](https://cellxgene.cziscience.com/) |
| gnomAD | `gnomad.broadinstitute.org` | [Terms](https://gnomad.broadinstitute.org/policies) |
| GWAS Catalog | `www.ebi.ac.uk/gwas` | [Terms](https://www.ebi.ac.uk/gwas/docs/about) |
| FinnGen | `r*.finngen.fi` | [Terms](https://www.finngen.fi/en/access_results) |
| ClinGen | `search.clinicalgenome.org` | [Terms](https://clinicalgenome.org/terms/) |
| cBioPortal | `www.cbioportal.org` | [Terms](https://www.cbioportal.org/) — cite the originating study, not only the portal |
| CIViC | `civicdb.org` | CC0 — [about](https://civicdb.org/welcome) |
| JASPAR | `jaspar.elixir.no` | [Licence](https://jaspar.elixir.no/faq/) |
| UniBind | `unibind.uio.no` | [Terms](https://unibind.uio.no/) |
| UCSC Genome Browser | `api.genome.ucsc.edu` | [Licence](https://genome.ucsc.edu/license/) — some tracks restrict commercial use |
| Rfam | `rfam.org` | CC0 — [about](https://rfam.org/about) |
| RCSB PDB | `data.rcsb.org`, `search.rcsb.org` | CC0 — [policies](https://www.rcsb.org/pages/policies) |
| BindingDB | `bindingdb.org` | CC BY 3.0 — [terms](https://www.bindingdb.org/) |
| Open Targets | `api.platform.opentargets.org` | CC0 — [licence](https://platform-docs.opentargets.org/licence) |
| openFDA | `api.fda.gov` | US public domain — [terms](https://open.fda.gov/terms/); **not for clinical decisions** |
| ClinicalTrials.gov | `clinicaltrials.gov` | US public domain — [terms](https://clinicaltrials.gov/about-site/terms-conditions) |
| Grants.gov | `api.grants.gov` | US public domain — [terms](https://www.grants.gov/) |
| NIH RePORTER | `api.reporter.nih.gov` | US public domain — [terms](https://api.reporter.nih.gov/) |

## NCBI usage policy (enforced in code)

NCBI asks every program to send `tool` and `email` on each request and to
stay under 3 requests per second (10 with an API key). `scitools` sends
`tool=science-kit`, rate-limits itself, and sends your address and key when
you set them:

```bash
export SCITOOLS_EMAIL=you@university.edu      # also Crossref/OpenAlex polite pool
export SCITOOLS_NCBI_API_KEY=...              # optional, raises the limit to 10/s
```

Set `SCITOOLS_EMAIL` before any large job. For runs of more than ~100
requests NCBI asks that you work at weekends or between 21:00 and 05:00 US
Eastern.

## NSFC (国家自然科学基金)

`scitools nsfc` does **not** query the NSFC portal. It reads funding
acknowledgements indexed by Europe PMC, so it only sees NSFC grants that a
publisher deposited with a paper. The official record lives at
<https://kd.nsfc.cn/> and should be searched by hand for anything
authoritative.

This kit deliberately does not automate the NSFC portal: its search endpoint
returns an encrypted payload and some of its systems sit behind a captcha and
a login. Decrypting that payload or solving that captcha would be
circumventing access controls the site chose to put in place, so science-kit
does neither, and will not grow a module that does.

## What this kit never does

- No captcha solving, no login automation, no scraping around a paywall or
  an access control.
- No bulk mirroring. Commands fetch the records a question needs.
- No redistribution of source data; nothing is cached in this repository.
- No credentials are read, stored or transmitted. The only environment
  variables used are the two above.

## Reporting checklists

The reporting-guideline item text in `plugins/science-kit/assets/guidelines/` keeps its authors' licenses (CONSORT 2025, STROBE, TRIPOD+AI and PRISMA 2020 are CC BY; READUS-PV is CC BY-NC 4.0, non-commercial use only). See that folder's README.
