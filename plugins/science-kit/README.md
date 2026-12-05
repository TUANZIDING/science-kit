# Science Kit — 科研插件（Claude Code + Codex 通用）

一个仿照 Claude Science 工作方式的开源科研插件：**每条引用都要在数据库里核实，每个数字都要来自真正跑过的代码**。同一个仓库既是 Claude Code 插件市场，也是 Codex 插件市场。

A Claude Science–style research plugin that installs in both **Claude Code** and **OpenAI Codex**: verified literature review, citation and retraction checks, reproducible analysis, journal-ready figures, traceable reports, biology/clinical database lookups, batch screening, and evidence-grounded topic selection.

> 非 Anthropic 官方产品。Claude Science 自带的云端计算内核、笔记本导出等功能这里没有；本插件用 Skills + 一个零依赖 Python CLI 实现可移植的核心工作流。

## 安装 Install

### Codex (CLI / App)

```bash
codex plugin marketplace add TUANZIDING/science-kit
codex plugin add science-kit@science-kit
```

或在 Codex 里输入 `/plugins`，在 "Science Kit" 市场标签下安装。更新：`codex plugin marketplace upgrade science-kit`。

### Claude Code

```bash
claude plugin marketplace add TUANZIDING/science-kit
claude plugin install science-kit@science-kit
```

或在 Claude Code 里：`/plugin marketplace add TUANZIDING/science-kit`，然后 `/plugin install science-kit@science-kit`。

### 其他 Agent / 手动安装（只装 skills）

```bash
git clone https://github.com/TUANZIDING/science-kit && cd science-kit
./install.sh            # 复制到 ~/.science-kit，并把 skills 链接到 ~/.claude/skills、~/.codex/skills、~/.agents/skills
```

依赖：Python ≥ 3.8 和网络。`scitools.py` 只用标准库。

## 包含的 Skills

| Skill | 用途 |
|---|---|
| `sci-lit-review` | 文献综述：多轮检索 → 读原文 → 证据分级 → 每条引用核实 |
| `sci-citation-check` | 参考文献真实性、标题/年份匹配、撤稿与勘误检查 |
| `sci-paper-reader` | 单篇论文精读：设计、逐图解读、方法学批评 |
| `sci-analysis` | 可重复数据分析：脚本化、效应量+CI、多重比较、拒绝伪重复 |
| `sci-figure-style` | 论文级作图规范 + `assets/sci.mplstyle`（Okabe–Ito 色盲友好） |
| `sci-report` | 每个数字脚注到产生它的脚本和输出文件的报告 |
| `sci-bio-lookup` | 基因/蛋白/通路富集/STRING 网络/PDB 结构/GEO 数据集 |
| `sci-clinical-drug` | ClinicalTrials.gov、FDA 说明书、ChEMBL 机制、适应症格局 |
| `sci-read-many` | 40+ 篇批量筛选/提取（支持子代理分片），PRISMA 计数 |
| `sci-topic-selection` | 3–5 个候选选题 + 新颖性/意义/可行性评分 + 实验设计大纲 |

## `scitools.py` — 零依赖数据库 CLI

```bash
S="python3 plugins/science-kit/scripts/scitools.py"
$S search "TGFBR2 fibro-adipogenic progenitors" -n 20 --since 2018 --abstracts
$S paper 10.1038/nature12373          # DOI / PMID / PMCID / 标题 → 元数据 + 撤稿标记
$S citecheck refs.txt                  # 每行一条参考文献
$S fulltext PMC3814315 --out paper.txt # 开放获取全文
$S citations 23903748                  # 被引
$S gene TGFBR2 ; $S protein P37173
$S pathways "TGFBR2,SMAD2,SMAD3,PDGFRA" ; $S string "TGFBR2,SMAD2,SMAD3"
$S trials --condition "pulmonary fibrosis" --status RECRUITING
$S druglabel nintedanib ; $S chembl pirfenidone
$S geo "muscle irradiation fibrosis" ; $S pdb "TGF-beta receptor"
```

数据源：Europe PMC（覆盖 PubMed/PMC/预印本）、Crossref、MyGene.info、UniProt、Reactome、STRING、RCSB PDB、NCBI GEO、ClinicalTrials.gov、openFDA、ChEMBL。所有命令输出 JSON。

## 仓库结构

```
.claude-plugin/marketplace.json      # Claude Code 市场
.agents/plugins/marketplace.json     # Codex 市场
plugins/science-kit/
  .claude-plugin/plugin.json         # Claude Code 插件清单
  .codex-plugin/plugin.json          # Codex 插件清单
  skills/<10 个 skill>/SKILL.md      # 两边通用的 SKILL.md 格式
  scripts/scitools.py
  assets/sci.mplstyle, icon.png
install.sh
```

## License

MIT
