---
description: Check a manuscript against CONSORT 2025, STROBE, TRIPOD+AI, PRISMA 2020 or READUS-PV, item by item
---

Check this manuscript against its reporting guideline: $ARGUMENTS

Use the `sci-clinical-reporting-check` skill. Choose the guideline from the
study design (ask if unclear), run `guidelinecheck.py prepare`, read the
manuscript and fill every item with a status, an exact quote, a location and
a fix, then run `guidelinecheck.py verify` until it reports the worksheet
valid. Report completeness and the fix list, highest-impact first.
