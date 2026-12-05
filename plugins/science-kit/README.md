# Science Kit — 科研插件（Claude Code + Codex 通用）

把 **Claude Science 的全部技能**打包成一个在 **Claude Code** 和 **OpenAI Codex** 上都能安装的开源插件：29 个技能 + 一个零依赖的 Python 命令行工具（覆盖 45+ 个公共科学数据库）。

核心原则：**每条引用都要在数据库里核实过，每个数字都要来自真正跑过的代码。**

A portable, open-source port of Claude Science's skill set that installs in both Claude Code and Codex.

> 非 Anthropic 官方产品，也不是 Claude Science 的源码。这是按它公开的技能清单重新实现的可移植版本。差异见文末。

## 安装 Install

### Codex (CLI / App)
```bash
codex plugin marketplace add TUANZIDING/science-kit
codex plugin add science-kit@science-kit
```
或在 Codex 里 `/plugins`，在 "Science Kit" 市场标签下安装。更新：`codex plugin marketplace upgrade science-kit`。

### Claude Code
```bash
claude plugin marketplace add TUANZIDING/science-kit
claude plugin install science-kit@science-kit
```
或 `/plugin marketplace add TUANZIDING/science-kit` 然后 `/plugin install science-kit@science-kit`。

### 其他 agent / 手动
```bash
git clone https://github.com/TUANZIDING/science-kit && cd science-kit && ./install.sh
```
复制到 `~/.science-kit`，并把技能链接到 `~/.claude/skills`、`~/.codex/skills`、`~/.agents/skills`。

**装完先跑一次自检：**
```bash
python3 ~/.science-kit/scripts/scitools.py doctor     # 或插件目录下的 scripts/scitools.py
```
它会逐个实测 45+ 个数据库，告诉你哪些在你的网络下能用。

依赖：Python ≥ 3.8 + 网络。`scitools.py` 只用标准库。分析类技能会用到 numpy/pandas/scipy/matplotlib；PDF 工具可选 `pypdfium2` 或 poppler。

## 29 个技能

### 核心（对应 Claude Science 的 14 个）
| 技能 | 用途 |
|---|---|
| `sci-core-lit-review` | 文献综述：多轮检索 → 读原文 → 证据分级 → 逐条核实引用 |
| `sci-core-citation-check` | 参考文献真实性、标题/年份匹配、撤稿与勘误 |
| `sci-core-pdf-explore` | 长 PDF 解析一次、按页查询、裁图读数、提取所有编号 |
| `sci-core-read-many` | 40+ 篇批量筛选/编码/提取，PRISMA 计数（可分片给子代理） |
| `sci-core-analysis` | 可重复分析：脚本化、效应量+CI、多重比较、拒绝伪重复 |
| `sci-core-figure-style` | 作图正确性与可读性规范（+ `assets/sci.mplstyle`） |
| `sci-core-figure-composer` | 多面板主图：claim → 分镜 → 构建 → 对抗式审阅循环 |
| `sci-core-figure-review` | 以责任编辑视角审阅全文图表、重排故事线 |
| `sci-core-report` | 每个数字脚注到产生它的脚本与输出文件 |
| `sci-core-final` | 定稿检查（自动校验 + 人工判断清单） |
| `sci-core-export` | 打包给合作者：README + notebook + 锁定依赖 + 哈希 |
| `sci-core-doctor` | 环境与数据库连通性自检 |
| `sci-core-examples` | 三个带标准答案的演示（RNA-seq / 量效 / 序列比对） |
| `sci-core-grants-gov` | Grants.gov 美国联邦基金机会与截止日期 |

### 领域（对应 Claude Science 的 12 个领域插件）
| 技能 | 数据源 |
|---|---|
| `sci-bio-literature` | PubMed、PMC、Europe PMC、bioRxiv/medRxiv、arXiv、OpenAlex |
| `sci-bio-gene-protein-lookup` | MyGene、Ensembl、VEP、UniProt、InterPro、QuickGO、HPA、OLS、Antibody Registry |
| `sci-bio-pathways` | Reactome、STRING、IntAct、Complex Portal |
| `sci-bio-omics-datasets` | GEO、ArrayExpress、PRIDE、MetaboLights、MGnify |
| `sci-bio-single-cell` | scvi-tools/scanpy 流程、CZ CELLxGENE、GTEx（含 eQTL） |
| `sci-bio-human-genetics` | gnomAD、GWAS Catalog、FinnGen、ClinGen |
| `sci-bio-cancer-genomics` | cBioPortal（TCGA/MSK-IMPACT/GENIE）、CIViC |
| `sci-bio-gene-regulation` | JASPAR、UniBind、UCSC、Rfam |
| `sci-biochem-protein-structure` | RCSB PDB、EMDB、AlphaFold DB |
| `sci-biochem-protein-design` | ProteinMPNN/RFdiffusion 类请求的诚实应对与替代方案 |
| `sci-chem-small-molecules` | PubChem、ChEBI、BindingDB、Rhea、ChEMBL |
| `sci-chem-drug-research` | Open Targets、Drugs@FDA、openFDA 说明书 |

### 额外（Claude Science 没有的）
| 技能 | 用途 |
|---|---|
| `sci-clinical-trials` | ClinicalTrials.gov 检索、终点对标、在研管线表 |
| `sci-paper-reader` | 单篇论文精读：设计、逐图解读、方法学批评 |
| `sci-topic-selection` | 3–5 个候选选题 + 创新性/意义/可行性评分 + 实验设计大纲 |

斜杠命令：`/sci-review`、`/sci-check`、`/sci-doctor`、`/sci-topic`。子代理：`reader`（供 `sci-core-read-many` 分片使用）。

## 命令行工具

```bash
S="python3 plugins/science-kit/scripts/scitools.py"   # 62 个子命令，全部输出 JSON
$S doctor                                   # 先跑这个
$S search "TGFBR2 fibro-adipogenic progenitors" --since 2018 --abstracts
$S paper 10.1038/nature12373                # DOI/PMID/PMCID/标题 → 元数据 + 撤稿标记
$S citecheck refs.txt                       # 批量核实参考文献
$S fulltext PMC3814315 --out paper.txt
$S gene TGFBR2 ; $S protein P37173 ; $S vep --rsid rs699 ; $S go P37173
$S pathways "TGFBR2,SMAD2,SMAD3" ; $S string "TGFBR2,SMAD2" ; $S intact TGFBR2
$S gnomad --gene TGFBR2 ; $S gwas --rsid rs699 ; $S cbioportal --gene TP53
$S gtex TGFBR2 ; $S geo "muscle fibrosis" ; $S pride "fibrosis"
$S pdb "TGF-beta receptor" ; $S alphafold P37173 ; $S jaspar SMAD3
$S pubchem aspirin ; $S chembl pirfenidone ; $S drug pirfenidone
$S trials --condition "pulmonary fibrosis" --status RECRUITING
$S grants "muscle fibrosis" ; $S reporter "radiation fibrosis"
```

```bash
python3 scripts/pdfx.py index paper.pdf          # 长 PDF：解析一次
python3 scripts/pdfx.py scan paper_pdfx --pattern accession
python3 scripts/report_check.py reports/x.md --citations   # 定稿前自动校验
python3 scripts/export.py analysis/demo          # 打包给合作者
python3 scripts/examples.py make all --out examples/
```

可选环境变量：`SCITOOLS_EMAIL`（Crossref/OpenAlex 礼貌池，提高限额）、`SCITOOLS_TIMEOUT`。

## 与 Claude Science 的差异

- **没有**云端计算内核、notebook 托管执行、Claude Science 的 MCP 服务器。这里用 skills + 本地脚本实现同样的工作流。
- 不运行任何 GPU 模型（AlphaFold、ProteinMPNN、RFdiffusion、ESM、scGPT 等）。相关技能会**明说做不到**并给出替代路径，而不是编造结果。
- 数据库通过公开 REST/GraphQL 接口直连，没有 Arca 这类聚合层。
- 技能名基本与 Claude Science 对齐，便于对照。

## 仓库结构

```
.claude-plugin/marketplace.json      # Claude Code 市场
.agents/plugins/marketplace.json     # Codex 市场
plugins/science-kit/
  .claude-plugin/plugin.json         # Claude Code 清单
  .codex-plugin/plugin.json          # Codex 清单
  skills/<29>/SKILL.md
  commands/  agents/
  scripts/   scitools.py pdfx.py report_check.py export.py examples.py
  assets/    sci.mplstyle  icon.png
install.sh
```

## License

MIT
