# AGENTS.md: mlwright

Agent plugin (one skill): machine learning experiments with records a fresh agent can check.

- Layout: `.claude-plugin/plugin.json`; `skills/mlwright/` (SKILL.md, references/, scripts/mw.py, evals/, evergreen files); `tests/` (unit tests, leak test, `fixtures/leaky` eval fixture).
- Before committing: `python -m unittest discover -s tests`. The leak test FAILS when no term list is found (`$MLWRIGHT_HOME/leak-terms.txt`, else `~/.mlwright/leak-terms.txt`).
- A verb or rule ships only if a bare-model baseline case failed without it ([ai-docs/notes/baseline.md](ai-docs/notes/baseline.md)). Cite the case id in SKILL.md.
- mw.py: Python 3.9+, standard library only; every verb prints JSON with findings that carry a `code` and a `hint`.
- No personal data, hostnames, IPs or local paths in tracked files, ai-docs/ included. Public examples use generic data.
- Python edits keep LF line endings; write Python with a file tool, not a shell heredoc.
- Design and notes: [ai-docs/plans/design.md](ai-docs/plans/design.md), [ai-docs/notes/](ai-docs/notes/).
