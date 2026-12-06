<p align="center"><img src="docs/images/科研证据工作台v1.0.jpg" width="100%" alt="从期刊文献、核查用的放大镜到记录分析结果的研究笔记"></p>

<h1 align="center">科研工具箱 · Science Kit</h1>
<p align="center">在 Codex 或 Claude Code 中检索文献、核对引文，沿着分析脚本找到报告中每个数字的出处。</p>
<p align="center"><a href="README.md">简体中文</a> · <a href="docs/English-v1.0.md">English</a></p>
<p align="center"><a href="https://github.com/TUANZIDING/science-kit/releases/latest"><img src="https://img.shields.io/github/v/release/TUANZIDING/science-kit" alt="GitHub Release"></a> <a href="https://github.com/TUANZIDING/science-kit/actions/workflows/tests.yml"><img src="https://github.com/TUANZIDING/science-kit/actions/workflows/tests.yml/badge.svg" alt="tests"></a> <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-19766d" alt="MIT"></a></p>
<p align="center"><a href="#use-cases">使用场景</a> · <a href="#examples">示例</a> · <a href="#quick-start">快速开始</a> · <a href="#workflow">工作流</a> · <a href="#coverage">能力与数据源</a> · <a href="#contribute">参与共创</a></p>

<a id="use-cases"></a>

## 使用场景

| 研究中遇到的问题 | 可以从哪里开始 |
|---|---|
| 综述草稿里的一条引用能否支持原句？ | 用 [citation-check](plugins/science-kit/skills/sci-core-citation-check/SKILL.md) 匹配 DOI、PMID 或整条引文，自动比对第一作者和年份，标出撤稿、关注声明和勘误，再回到原文核对论断。 |
| TGFBR2 与肌肉纤维化有哪些公开数据？ | 用 [gene-protein-lookup](plugins/science-kit/skills/sci-bio-gene-protein-lookup/SKILL.md) 定位基因，再通过 [omics-datasets](plugins/science-kit/skills/sci-bio-omics-datasets/SKILL.md) 找 GEO、PRIDE 等数据记录。 |
| 稿子投稿前要填 CONSORT / STROBE / TRIPOD+AI / PRISMA / READUS-PV 清单？ | 用 [reporting-check](plugins/science-kit/skills/sci-clinical-reporting-check/SKILL.md) 逐条核对，每条“已报告”都必须引用稿件原句，未报告的给出补写位置。 |
| 准备把结果交给合作者复算？ | 用 [report](plugins/science-kit/skills/sci-core-report/SKILL.md) 核对数字来源，再用 [export](plugins/science-kit/skills/sci-core-export/SKILL.md) 整理脚本、依赖和文件哈希。 |

<a id="examples"></a>

## 示例

仓库附带三组有参考答案的模拟练习。可先独立分析，再用 [`examples.py check`](plugins/science-kit/scripts/examples.py) 核对结果。

| RNA-seq | 剂量–反应 | 序列比对 |
|---|---|---|
| 两组各 4 个重复，在 2,000 个基因中识别差异表达基因。 | 用 10 个浓度、每个浓度 3 个重复拟合曲线，估计 IC50。 | 对两条含替换与缺失的序列做全局比对，计算一致性。 |

<a id="quick-start"></a>

## 快速开始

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
安装后可在新会话中输入「用 sci-core-doctor 检查我能访问哪些数据源」。若想直接使用命令行，可从源码运行：
```sh
git clone https://github.com/TUANZIDING/science-kit.git
cd science-kit
python3 plugins/science-kit/scripts/scitools.py doctor --only europepmc
python3 plugins/science-kit/scripts/scitools.py search "skeletal muscle fibrosis" --abstracts
```

<a id="workflow"></a>

## 工作流

以一篇综述为例，检索结果和分析输出分别进入报告核查。团队可按研究问题选择其中一条路径。

```mermaid
flowchart TD
    A["研究问题"]
    B["检索文献"]
    C["核对引用并阅读原文"]
    D["选择公开数据集"]
    E["运行本地分析脚本"]
    F["核查报告中的引用与数字"]
    G["导出复现材料"]
    A --> B --> C --> F
    A --> D --> E --> F
    F --> G
```

<a id="coverage"></a>

## 能力与数据源

[全部 31 个技能](plugins/science-kit/skills)涵盖文献、公开数据检索、分析、制图与报告。[命令行工具](plugins/science-kit/scripts/scitools.py)使用 Python 标准库，`doctor` 可逐项探测 45 个数据源。连接情况取决于当前网络与服务状态。

| 任务 | 可用入口 |
|---|---|
| 文献和引文 | `search`、`paper`、`citecheck`、`fulltext` |
| 基因、单细胞、遗传与结构 | `gene`、`cellguide`、`gwas`、`clingen`、`pdb` |
| 生化与药物 | `bindingdb`、`rhea`、`chembl`、`drug` |
| 临床试验与科研资助 | `trials`、`endpoints`、`grants`、`reporter`、`nsfc` |

国自然检索依据 Europe PMC 收录的论文基金致谢，结果仅覆盖已报送资助信息的出版物。[国家自然科学基金项目查询](https://kd.nsfc.cn/)可用于核对正式立项信息。

<details><summary>手动安装、运行环境与配置</summary>

在仓库根目录执行 `./install.sh` 可复制插件到 `~/.science-kit`，并在三个 agent 技能目录建立链接。脚本会替换已有的目标安装目录。分析示例需要 NumPy，其他分析与 PDF 任务依技能说明配置。批量查询前请设置联系邮箱。

```sh
export SCITOOLS_EMAIL="you@university.edu"
export SCITOOLS_TIMEOUT=60
```

可用 `SCITOOLS_NCBI_API_KEY` 配置自己的 NCBI 密钥。设置 `SCITOOLS_LOG=runs.jsonl` 后，每次查询都会追加一条运行记录（时间、版本、命令、输出哈希），便于事后溯源。更新 Codex 插件市场后，再安装最新版本：
```sh
codex plugin marketplace upgrade science-kit
codex plugin add science-kit@science-kit
```
</details>

<a id="contribute"></a>

## 参与共创

提交数据源问题时，请附上子命令、公开查询词和报错信息。 [Issues](https://github.com/TUANZIDING/science-kit/issues)

[贡献指南](CONTRIBUTING.md) · [数据源与许可](DATA_SOURCES.md) · [安全说明](SECURITY.md) · [更新记录](CHANGELOG.md) · [引用方式](CITATION.cff) · [项目声明](DISCLAIMER.md)

Science Kit 的技能范围参考了 Claude Science 公开的技能清单，独立实现、覆盖其中一部分，由本地脚本访问公共数据库，与 Anthropic 无关。涉及医学的输出仅供科研参考。

<p align="center"><a href="https://github.com/TUANZIDING">TUANZIDING</a> · <a href="LICENSE">MIT</a> · 主图为 ImageGen 生成的概念插画</p>
