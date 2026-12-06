# Science Kit — 科研插件（Claude Code + Codex 通用）

一个在 **Claude Code** 和 **OpenAI Codex** 上都能安装的开源科研插件：31 个技能 + 一个零依赖的 Python 命令行工具（74 个子命令，覆盖 45+ 个公共科学数据库）。

核心原则：**每条引用都要在数据库里核实过，每个数字都要来自真正跑过的代码。**

An open-source research plugin for Claude Code and Codex. Its skill scope was informed by Claude Science's public skill list; it implements a subset, independently.

> **独立开源项目，与 Anthropic 无关**，不是 Claude Science 的源码，也未获其背书。技能范围参考了其公开技能清单，独立实现、只覆盖其中一部分，不包含其计算环境、渲染器和 GPU 模型。
> 完整声明见 [DISCLAIMER.md](DISCLAIMER.md)，数据源条款见 [DATA_SOURCES.md](DATA_SOURCES.md)。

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
DATA_SOURCES.md  DISCLAIMER.md  SECURITY.md  CONTRIBUTING.md  CHANGELOG.md  CITATION.cff
```
复制到 `~/.science-kit`，并把技能链接到 `~/.claude/skills`、`~/.codex/skills`、`~/.agents/skills`。

**装完先跑一次自检：**
```bash
python3 ~/.science-kit/scripts/scitools.py doctor     # 或插件目录下的 scripts/scitools.py
```
它会逐个实测 45+ 个数据库，告诉你哪些在你的网络下能用。

依赖：Python ≥ 3.8 + 网络。`scitools.py` 只用标准库。分析类技能会用到 numpy/pandas/scipy/matplotlib；PDF 工具可选 `pypdfium2` 或 poppler。

## 31 个技能

### 核心（参照 Claude Science 的 14 个核心技能）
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
| `sci-cn-nsfc` | 国自然：方向资助格局、基金号产出、学部归属（经文献致谢） |

### 领域（参照 Claude Science 的 12 个领域插件）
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
| `sci-clinical-trials` | ClinicalTrials.gov 检索、终点对标、研究者与中心、入排标准 |
| `sci-paper-reader` | 单篇论文精读：设计、逐图解读、方法学批评 |
| `sci-topic-selection` | 3–5 个候选选题 + 创新性/意义/可行性评分 + 实验设计大纲 |
| `sci-clinical-reporting-check` | 按 CONSORT 2025 / STROBE / TRIPOD+AI / PRISMA 2020 / READUS-PV 逐条自查稿件，每条“已报告”都要引用稿件原句，输出清单和修改清单 |

斜杠命令：`/sci-review`、`/sci-check`、`/sci-doctor`、`/sci-topic`、`/sci-guideline`。子代理：`reader`（供 `sci-core-read-many` 分片使用）。

## 命令行工具

```bash
S="python3 plugins/science-kit/scripts/scitools.py"   # 74 个子命令，全部输出 JSON；--log 记录每次运行
$S doctor                                   # 先跑这个
$S search "TGFBR2 fibro-adipogenic progenitors" --since 2018 --abstracts
$S paper 10.1038/nature12373                # DOI/PMID/PMCID/标题 → 元数据 + 撤稿标记
$S citecheck refs.txt [--strict]            # 批量核实参考文献：撤稿/关注声明/作者年份错配
$S fulltext PMC3814315 --out paper.txt
$S gene TGFBR2 ; $S protein P37173 ; $S vep --rsid rs699 ; $S go P37173
$S pathways "TGFBR2,SMAD2,SMAD3" ; $S string "TGFBR2,SMAD2" ; $S intact TGFBR2
$S gnomad --gene TGFBR2 ; $S gwas --rsid rs699 ; $S cbioportal --gene TP53
$S gtex TGFBR2 ; $S geo "muscle fibrosis" ; $S pride "fibrosis"
$S pdb "TGF-beta receptor" ; $S alphafold P37173 ; $S jaspar SMAD3
$S pubchem aspirin ; $S chembl pirfenidone ; $S drug pirfenidone
$S trials --condition "pulmonary fibrosis" --status RECRUITING
$S grants "muscle fibrosis" ; $S reporter "radiation fibrosis"
$S nsfc --query "muscle fibrosis" --since 2021   # 国自然资助格局（经文献致谢）
$S nsfc --grant 82470499                          # 某基金号的论文产出
$S idconvert "23903748,PMC3814315" ; $S related 23903748 ; $S published 10.1101/2020.01.01.891234
$S endpoints "idiopathic pulmonary fibrosis" ; $S investigators "pulmonary fibrosis"
$S faers nintedanib --count ; $S recalls valsartan ; $S device pacemaker --kind 510k
```

```bash
python3 scripts/pdfx.py index paper.pdf          # 长 PDF：解析一次
python3 scripts/pdfx.py scan paper_pdfx --pattern accession
python3 scripts/report_check.py reports/x.md --citations   # 定稿前自动校验
python3 scripts/export.py analysis/demo          # 打包给合作者
python3 scripts/examples.py make all --out examples/
```

**跑大批量前请设置联系邮箱** —— NCBI 的使用政策要求每个请求带上 `tool` 和 `email`，
并限速 3 次/秒（有 API key 则 10 次/秒）。`scitools` 已内置限速，邮箱和 key 由你提供：

```bash
export SCITOOLS_EMAIL=you@university.edu      # 同时用于 Crossref/OpenAlex 礼貌池
export SCITOOLS_NCBI_API_KEY=...              # 可选，把 NCBI 限额提到 10 次/秒
export SCITOOLS_TIMEOUT=60                    # 可选
```

各数据源的条款、许可与归属见 [DATA_SOURCES.md](DATA_SOURCES.md)。

## 关于 NSFC 检索

`scitools nsfc` 走的是 **Europe PMC 索引的基金致谢**，不是 NSFC 官方门户。
官方门户的检索接口返回加密数据、部分系统有验证码和登录，本工具不会去解密或绕过。
因此它只能看到"出版商报送了基金信息的论文"，给出的是**下限而非全集**；
权威立项信息请到 <https://kd.nsfc.cn/> 手工检索。

## 与 Claude Science 的差异

- **没有**云端计算内核、notebook 托管执行、Claude Science 的 MCP 服务器。这里用 skills + 本地脚本实现同样的工作流。
- 不运行任何 GPU 模型（AlphaFold、ProteinMPNN、RFdiffusion、ESM、scGPT 等）。相关技能会**明说做不到**并给出替代路径，而不是编造结果。
- 数据库通过公开 REST/GraphQL 接口直连，没有 Arca 这类聚合层。
- 技能名基本与 Claude Science 对齐，便于对照。Claude Science 独立桌面版将于 2026-12-16 停用并并入 Claude，本项目不随之变化。
- 额外补了 Claude Science 的 MCP 服务器里有、本插件 v0.2 还缺的能力：ID 互转、相关文献、
  自由文本引文匹配、预印本是否已发表、试验终点对标、研究者与中心、入排标准、
  FDA 不良事件/召回/器械记录、ChEMBL 计算性质。

## 声明

- [DISCLAIMER.md](DISCLAIMER.md) —— 与 Anthropic 无关；非医疗/临床建议；无担保。
- [DATA_SOURCES.md](DATA_SOURCES.md) —— 45+ 数据源的条款、许可、归属与速率要求。
- [SECURITY.md](SECURITY.md) —— 漏洞报告，以及让 agent 跑本插件时需要注意什么。
- [CONTRIBUTING.md](CONTRIBUTING.md) · [CHANGELOG.md](CHANGELOG.md) · [CITATION.cff](CITATION.cff)

## 仓库结构

```
.claude-plugin/marketplace.json      # Claude Code 市场
.agents/plugins/marketplace.json     # Codex 市场
plugins/science-kit/
  .claude-plugin/plugin.json         # Claude Code 清单
  .codex-plugin/plugin.json          # Codex 清单
  skills/<30>/SKILL.md
  commands/  agents/
  scripts/   scitools.py pdfx.py report_check.py export.py examples.py
  assets/    sci.mplstyle  icon.png
install.sh
DATA_SOURCES.md  DISCLAIMER.md  SECURITY.md  CONTRIBUTING.md  CHANGELOG.md  CITATION.cff
```

## License

MIT
