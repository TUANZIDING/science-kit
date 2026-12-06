# Contributing

## Adding a database command

1. Add `cmd_<name>` to `plugins/science-kit/scripts/scitools.py`. Use `_get`
   / `_post_json` / `_gql`, return JSON through `_out`, and keep it
   standard-library only — no third-party imports in that file, ever.
2. Register it in `main()` and add a line to the `CHECKS` list so
   `scitools doctor` tests it.
3. Add the host and its terms to [DATA_SOURCES.md](DATA_SOURCES.md).
4. **Run it against the live API before opening the PR**, and say in the PR
   what you ran and what came back. An untested command is worse than a
   missing one: it makes an assistant confidently report nothing.

The offline suite also fails when a skill cites a `scitools` command or
`--flag` that does not exist, when manifest versions disagree, or when the
README's skill/command counts are stale. Bump the version in
`scitools.py`, both `plugin.json` files, `.claude-plugin/marketplace.json`,
`CITATION.cff` and the top of `CHANGELOG.md` together.

## Adding or changing a skill

A skill is instructions an AI assistant follows without a human reading them
first, so the bar is correctness over completeness:

- The `description` decides when the skill fires. Name the concrete triggers.
- Say what the skill must **not** claim, not only what it should do. Most of
  the value here is in the "rules" sections.
- Never add an instruction that would have an assistant invent a number, a
  citation, or a result it did not retrieve.
- If a capability is missing (a model this kit cannot run), the skill says so
  plainly and offers the alternative. Do not paper over a gap.

## Testing

```bash
python3 -m unittest discover -s tests -p "test*.py"   # offline, stdlib only; CI runs this
python3 plugins/science-kit/scripts/scitools.py doctor
claude plugin validate plugins/science-kit --profile directory
codex plugin marketplace add . && codex plugin add science-kit@science-kit
```
