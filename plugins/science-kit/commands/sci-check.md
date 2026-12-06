---
description: Verify the references in a draft are real and not retracted
---

Check the references in: $ARGUMENTS

Use the `sci-core-citation-check` skill. Extract every reference, run
`scitools citecheck`, confirm the resolved title/year/journal match what the
draft claims, and report a table with a status for each: OK, MISMATCH,
NOT_FOUND, RETRACTED, EXPRESSION_OF_CONCERN, HAS_UPDATES, UNSUPPORTED or ERROR.
Show each reference's `issues` (what does not match) and `warnings`.
