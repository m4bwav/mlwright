# 2026-12-14: manifest step (0.1.4)

Fired runs skipped manifests because writing them cost one call per run with a required --config, and compare took a hand-built runs.json. Added `mw.py run` (per-seed runner writing manifests), optional --config, `no-manifest` finding, "Do this first" block in SKILL.md. M13 strict 3/3; M12 did not fire 0/3. Details: ai-docs/notes/prove.md "Manifest step".
