---
name: sci-cn-nsfc
description: 国家自然科学基金（NSFC）相关检索——查某方向已资助了哪些基金、基金号对应的论文产出、学部与申请代码归属，以及为本子撰写做竞争格局分析。Also for other funders' acknowledgements. Use for 国自然、标书、基金查新、资助格局、NSFC grant landscape.
---

# NSFC 与基金致谢检索

`scitools` = `python3 <plugin-root>/scripts/scitools.py`。

## 这个技能能做什么、不能做什么

**能做**：通过 Europe PMC 索引的**基金致谢**反查——某个方向上 NSFC 资助过哪些项目、
基金号是多少、产出了什么论文、哪些团队在做。

**不能做**：查询 NSFC 官方门户（kd.nsfc.cn）。它的检索接口返回加密数据，部分系统还有
验证码和登录。本工具**不会**去解密或绕过，这是站点自己设的访问控制。
权威信息（立项清单、结题报告全文、未发表论文的项目）必须去 <https://kd.nsfc.cn/>
手工检索，或用 <https://www.nstrs.cn> 查结题报告。

**覆盖范围的硬限制**：只能看到出版商向 Europe PMC 提交了基金信息的论文。
没发论文的项目、只发中文期刊的项目、出版商没报送基金信息的论文，**都看不到**。
所以本工具给出的是**下限**，不是全集。任何"该方向只有 N 项基金"的结论都是错的，
必须说明这个口径。

## 命令

| 需求 | 命令 |
|---|---|
| 某方向被 NSFC 资助的论文与基金号 | `scitools nsfc --query "muscle fibrosis" -n 100` |
| 近五年 | `scitools nsfc --query "放疗 纤维化 OR radiation fibrosis" --since 2021` |
| 按基金号反查产出 | `scitools nsfc --grant 82470499` |
| 换一个资助机构 | `scitools nsfc --agency "National Key Research and Development Program of China" --query "..."` |
| 高被引优先 | `scitools nsfc --query "..." --sort "CITED desc"` |

输出里 `grants_seen` 按产出论文数排序，并给出每个基金号的**学部**归属。

## 基金号怎么读

NSFC 基金号前两位是学部代码：

| 前缀 | 学部 | | 前缀 | 学部 |
|---|---|---|---|---|
| 11 / 12 | 数理 (A) | | 51 / 52 | 工程与材料 (E) |
| 21 / 22 | 化学 (B) | | 61 / 62 | 信息 (F) |
| 31 / 32 | 生命科学 (C) | | 71 / 72 | 管理 (G) |
| 41 / 42 | 地球科学 (D) | | 81 / 82 | 医学 (H) |
| 91 / 92 | 交叉 / 重大研究计划 | | U 开头 | 联合基金 |

八位号段通常是面上/青年等常规项目；金额、类别（面上 vs 青年 vs 重点）从号码**看不出来**，
不要臆测——要确认请查官方门户。

## 做资助格局分析时

1. 用 `sci-core-lit-review` 先把方向的文献底摸清。
2. `scitools nsfc --query "<方向>" --since <近五年> -n 100`，统计：
   学部分布、产出最多的基金号、重复出现的单位与通讯作者。
3. 对关键基金号 `scitools nsfc --grant <号>` 看它的完整产出，判断这条线做到了哪一步。
4. 交叉验证：`scitools search "<方向>" --since <年>` 看整体文献量，
   对比 NSFC 资助占比——如果一个方向文献多但 NSFC 致谢少，可能是国外主导的方向。
5. 写结论时**必须**写明：数据来自文献致谢而非官方立项库，是下限；
   并给出检索日期和检索式。

## 与选题的衔接

做 `sci-topic-selection` 的新颖性核查时，除了查文献，也查基金：
一个方向如果已有多项 NSFC 在研且产出密集，立项竞争会很激烈；
反之文献有苗头但基金致谢稀少，可能是机会窗口——但也要先排除
"这个方向不被认为重要"这一解释，不要把冷门直接当成机会。

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
