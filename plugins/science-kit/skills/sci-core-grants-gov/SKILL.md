---
name: sci-core-grants-gov
description: Search Grants.gov for US federal funding opportunities (NIH, NSF, DoD, …) with agency, status and deadlines, look up an opportunity number such as PAR-25-327, or count open opportunities on a topic. 美国联邦基金检索、NIH/NSF 资助机会与截止日期。
---

# Grants.gov opportunities

`scitools` = `python3 <plugin-root>/scripts/scitools.py`.

| Question | Command |
|---|---|
| Open/forecast opportunities on a topic | `scitools grants "muscle fibrosis" -n 50` |
| Only one agency (codes: HHS-NIH11, NSF, DOD…) | `scitools grants "radiation injury" --agency HHS-NIH11` |
| Include closed/archived | `scitools grants "fibrosis" --status "forecasted\|posted\|closed\|archived"` |
| One opportunity number | `scitools grants PAR-25-327` |

## Notes

- Output gives number, title, agency, status, open/close dates and a link;
  open the link (or the NIH Guide page for NIH FOAs) for eligibility, budget
  caps, and due-date cycles — NIH parent announcements use standard due dates
  (e.g. Feb 5 / Jun 5 / Oct 5 for new R01s) that Grants.gov lists only
  as the final expiration date.
- Report dates exactly as listed with the lookup date; deadlines move.
- For non-US funders (e.g. NSFC 国家自然科学基金, ERC, Wellcome) Grants.gov
  does not apply: search the funder's own site and say so.

---

`<plugin-root>` is the directory two levels above this file — it contains
`skills/`, `scripts/` and `assets/`. With `install.sh` it is `~/.science-kit`.
Run `scitools.py doctor` if a command fails.

For Chinese national funding (NSFC / 国家自然科学基金), use `sci-cn-nsfc`.
