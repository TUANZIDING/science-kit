<p align="center"><img src="../docs/images/科研证据工作台v1.0.jpg" width="100%" alt="Journal pages, a magnifying lens and a research notebook with a plotted result"></p>

<h1 align="center">Science Kit · 科研工具箱</h1>
<p align="center">Search the literature, check citations, and trace reported numbers back to analysis scripts in Codex or Claude Code.</p>
<p align="center"><a href="../README.md">简体中文</a> · <a href="../docs/English-v1.0.md">English</a></p>
<p align="center"><a href="https://github.com/TUANZIDING/science-kit/releases/latest"><img src="https://img.shields.io/github/v/release/TUANZIDING/science-kit" alt="GitHub Release"></a> <a href="../LICENSE"><img src="https://img.shields.io/badge/license-MIT-19766d" alt="MIT"></a></p>
<p align="center"><a href="#use-cases">Use cases</a> · <a href="#examples">Examples</a> · <a href="#quick-start">Quick start</a> · <a href="#workflow">Workflow</a> · <a href="#coverage">Coverage</a> · <a href="#contribute">Contribute</a></p>

<a id="use-cases"></a>

## Use cases

| Research question | Where to start |
|---|---|
| Does a citation support the sentence in my review? | Use [citation-check](../plugins/science-kit/skills/sci-core-citation-check/SKILL.md) to match a DOI, PMID or the whole citation, compare first author and year automatically, and flag retractions, expressions of concern and corrections. Read the source to assess the claim. |
| Need the CONSORT / STROBE / TRIPOD+AI / PRISMA / READUS-PV checklist before submission? | Use [reporting-check](../plugins/science-kit/skills/sci-clinical-reporting-check/SKILL.md) to go item by item. Every "reported" item must quote the manuscript; gaps come with where to add them. |
| Which public datasets cover TGFBR2 and muscle fibrosis? | Resolve the gene with [gene-protein-lookup](../plugins/science-kit/skills/sci-bio-gene-protein-lookup/SKILL.md), then use [omics-datasets](../plugins/science-kit/skills/sci-bio-omics-datasets/SKILL.md) to find records in GEO, PRIDE and related archives. |
| Can a collaborator reproduce a figure? | Trace its numbers with [report](../plugins/science-kit/skills/sci-core-report/SKILL.md) and bundle the scripts, dependencies and hashes with [export](../plugins/science-kit/skills/sci-core-export/SKILL.md). |

<a id="examples"></a>

## Examples

Three synthetic exercises include reference answers. Analyse the generated data first, then score your result with [`examples.py check`](../plugins/science-kit/scripts/examples.py).

| RNA-seq | Dose–response | Sequence alignment |
|---|---|---|
| Find differentially expressed genes among 2,000 genes, with four replicates per group. | Fit a curve to ten concentrations with three replicates each and estimate the IC50. | Align two sequences containing substitutions and a deletion and calculate percent identity. |

<a id="quick-start"></a>

## Quick start

**Codex**
```sh
codex plugin marketplace add TUANZIDING/science-kit
codex plugin add science-kit@science-kit
```

**Claude Code**
```sh
claude plugin marketplace add TUANZIDING/science-kit
claude plugin install science-kit@science-kit
```
After installation, start a new session and ask “Use sci-core-doctor to check which data sources I can reach.” To use the CLI directly, run it from a checkout:
```sh
git clone https://github.com/TUANZIDING/science-kit.git
cd science-kit
python3 plugins/science-kit/scripts/scitools.py doctor --only europepmc
python3 plugins/science-kit/scripts/scitools.py search "skeletal muscle fibrosis" --abstracts
```

<a id="workflow"></a>

## Workflow

For a review, literature records and analysis outputs feed into report checks. Follow the branch that fits the question.

```mermaid
flowchart TD
    A["Research question"]
    B["Search literature"]
    C["Verify citations and read sources"]
    D["Select a public dataset"]
    E["Run local analysis scripts"]
    F["Check references and reported values"]
    G["Export reproducibility bundle"]
    A --> B --> C --> F
    A --> D --> E --> F
    F --> G
```

<a id="coverage"></a>

## Coverage

[Browse all 31 skills](../plugins/science-kit/skills) for literature, public data, analysis, figures and reporting. The [CLI](../plugins/science-kit/scripts/scitools.py) uses the Python standard library. Its `doctor` command probes 45 data sources on your network; availability can vary by service and time.

| Task | Commands |
|---|---|
| Literature and citations | `search`, `paper`, `citecheck`, `fulltext` |
| Genes, single cells, genetics and structures | `gene`, `cellguide`, `gwas`, `clingen`, `pdb` |
| Biochemistry and drugs | `bindingdb`, `rhea`, `chembl`, `drug` |
| Clinical trials and funding | `trials`, `endpoints`, `grants`, `reporter`, `nsfc` |

NSFC searches retrieve funding acknowledgements indexed by Europe PMC. Coverage depends on funding metadata supplied for publications. Verify award details in the [official NSFC portal](https://kd.nsfc.cn/).

<details><summary>Manual installation, environment and configuration</summary>

From the repository root, `./install.sh` copies the plugin to `~/.science-kit` and links skills into three agent skill directories. It replaces the destination installation directory. The analysis examples require NumPy; individual skills describe additional analysis and PDF dependencies. Set a contact email before batch queries.

```sh
export SCITOOLS_EMAIL="you@university.edu"
export SCITOOLS_TIMEOUT=60
```

Optionally set your NCBI key with `SCITOOLS_NCBI_API_KEY`. With `SCITOOLS_LOG=runs.jsonl`, every query appends a provenance record (time, version, command, output hash). To refresh the Codex marketplace and install its latest version:
```sh
codex plugin marketplace upgrade science-kit
codex plugin add science-kit@science-kit
```
</details>

<a id="contribute"></a>

## Contribute

When reporting a data-source issue, include the subcommand, public query and error message. [Issues](https://github.com/TUANZIDING/science-kit/issues)

[Contributing](../CONTRIBUTING.md) · [Data sources and terms](../DATA_SOURCES.md) · [Security](../SECURITY.md) · [Changelog](../CHANGELOG.md) · [Citation](../CITATION.cff) · [Disclaimer](../DISCLAIMER.md)

Science Kit's skill scope was informed by the public Claude Science skill list. It is an independent implementation of a subset, accesses public databases through local scripts, and is not affiliated with Anthropic. Medical outputs are for research use.

<p align="center"><a href="https://github.com/TUANZIDING">TUANZIDING</a> · <a href="../LICENSE">MIT</a> · Concept illustration generated with ImageGen</p>
