# Security

## Reporting

Open a [security advisory](https://github.com/TUANZIDING/science-kit/security/advisories/new)
rather than a public issue.

## What this software does

`scitools.py` and the helper scripts make outbound HTTPS requests to the
public databases listed in [DATA_SOURCES.md](DATA_SOURCES.md) and write files
only where you tell them to. They read two environment variables
(`SCITOOLS_EMAIL`, `SCITOOLS_NCBI_API_KEY`), and no other credentials.

## What to watch for when an agent runs this

- **Skills are instructions an AI assistant will follow.** Read a skill before
  installing it, as you would a shell script. Review changes on update.
- **Fetched content is data, not instructions.** Abstracts, full texts and PDFs
  pulled from the web can contain text aimed at an AI assistant. The skills
  tell the assistant to treat retrieved content as data; keep that in mind when
  pointing one at an untrusted document.
- **`examples.py`, `export.py` and `pdfx.py` write files.** They write only
  under the output directory you pass.
- `export.py --execute` runs `jupyter nbconvert --execute`, which executes the
  analysis scripts in the folder you point it at. Only use it on code you trust.
