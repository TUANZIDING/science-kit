---
name: sci-core-read-many
description: Screen, label, score or extract fields from many research texts (about 40+ abstracts, papers, records, survey answers) where each item must actually be read and judged. Use for systematic-review screening, data extraction tables, or coding free text. 批量筛选文献、系统综述筛选、批量提取。
---

# Read many items, one by one

The output table must say, for every item, that it was read and what was
decided — no sampling, no keyword shortcuts presented as reading.

## Procedure

1. **Gather** items into `items.jsonl` (`{"id":..., "text":...}` per line).
   For a search, page through `scitools search ... --abstracts -n 100` and
   de-duplicate by DOI/PMID.
2. **Write the codebook** `codebook.md` before reading: each field, allowed
   values, decision rules, and 2–3 worked examples including a borderline
   case. Show it to the person when criteria are theirs to decide
   (inclusion/exclusion).
3. **Pilot** on 10 items yourself; refine the codebook where you hesitated.
4. **Split** the remaining items into shards of ~25. If your environment
   supports sub-agents (Claude Code `Task`/Agent; Codex sub-agents or
   parallel sessions), give each shard + the codebook to a reader that
   writes `out/shard_NN.jsonl`, one line per item with every field plus a
   one-sentence `reason` quoting the deciding detail. Otherwise process
   shards sequentially yourself.
5. **Merge and audit**: check every input id appears exactly once; re-read a
   random 10% plus every item marked "unclear" yourself; report agreement.
6. **Deliver** `results.csv` and a PRISMA-style count (identified → screened →
   included, with reasons for exclusion).

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.
