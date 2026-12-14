# mlwright: prior art and overlap (Step B, 2026-12-14)

Research only. Licences checked with the GitHub licence API on 2026-12-14; star counts are that day's.

## 1. Public agent skills, plugins and MCP servers

| Item | What it does | Licence | Learn | Skip |
|---|---|---|---|---|
| [Orchestra-Research/AI-Research-SKILLs](https://github.com/Orchestra-Research/AI-Research-SKILLs) (15k stars) | ~80-98 skills in 22 folders: architecture, fine-tuning, evaluation (lm-evaluation-harness, bigcode, nemo-evaluator), mlops (mlflow, wandb, swanlab, tensorboard), paper writing, autoresearch, ideation | MIT | Folder per stage; a paper-writing skill that carries conference checklists; an autoresearch loop | Tool manuals (one skill per library) are breadth, not method; they age fast and cost tokens. mlwright is method, tool-agnostic |
| [K-Dense-AI/scientific-agent-skills](https://github.com/k-dense-ai/scientific-agent-skills) (60k stars, formerly claude-scientific-skills) | 140-160 science skills, mostly library and database wrappers (scikit-learn, PyTorch Lightning, statsmodels, etc.) | MIT | Plain Agent Skills format that works across hosts | Wrapper-per-package; no experiment discipline, leakage or significance guidance as a workflow |
| [anthropics/skills](https://github.com/anthropics/skills) | Official example skills (documents, design, skill-creator) | per-skill (mostly Apache-2.0) | Skill structure, progressive disclosure | Has no ML-experimentation skill |
| [wandb/wandb-mcp-server](https://github.com/wandb/wandb-mcp-server) | Official MCP for W&B Models and Weave: query runs, traces, reports | MIT | Run query shape (filter by config, compare metrics) for an optional adapter | Needs a hosted account; mlwright stays file-first |
| MLflow MCP servers: [kkruglik/mlflow-mcp](https://github.com/kkruglik/mlflow-mcp) (MIT), [us-all/mlflow-mcp-server](https://github.com/us-all/mlflow-mcp-server), [yesid-lopez/mlflow-mcp-server](https://github.com/yesid-lopez/mlflow-mcp-server) | Browse experiments, compare runs, model registry from an agent | MIT / various | Run-comparison verbs worth mirroring in a local manifest diff | Server dependency; several are one-author toys |
| Aggregators: [skills.sh ai-ml-skills](https://skills.sh/wentorai/research-plugins/ai-ml-skills), [tessl registry](https://tessl.io/registry/skills/github/Orchestra-Research/AI-Research-SKILLs), [awesome-claude-code scientific](https://www.mintlify.com/hesreallyhim/awesome-claude-code/agent-skills/scientific) | Listings, mostly re-hosts of the two big libraries | n/a | Confirms the gap: nothing method-first (spec before run, paired tests, leakage audit) | - |

Finding: the public field is tool wrappers and research orchestration. No skill found that enforces an experiment spec before the run, a run manifest pinned to commit + config hash, seed-variance CIs with paired tests, or a leakage audit. That is mlwright's lane.

## 2. Name collision: "mlwright"

- PyPI: `https://pypi.org/pypi/mlwright/json` returns 404 (free).
- npm: `https://registry.npmjs.org/mlwright` returns 404 (free).
- GitHub repo search "mlwright": only personal accounts `mlwright09/mlwright09.github.io` (2016 page) and `mlwright-ds/mlwright-ds` (profile README). Both are people's usernames (M. L. Wright), not software. No project, no trademark conflict seen.
- Verdict: clear to use. Minor: a search for the name surfaces those user accounts, so the README should say "mlwright (agent plugin)".

## 3. Current practice, primary sources

- NeurIPS paper checklist: [Call for papers 2025](https://neurips.cc/Conferences/2025/CallForPapers), [author FAQ](https://neurips.cc/Conferences/2025/PaperInformation/NeurIPS-FAQ). Mandatory since 2021; items cover claims, limitations, reproducibility, open code/data, experimental settings, statistical significance (error bars defined: what variability, how computed, 1-sigma or CI), compute, ethics, broader impact, licences, new assets, human subjects, and (2025) declared LLM usage. Self-reported, so it verifies intent, not execution ([Recht commentary](https://goravjindal.github.io/cstheoryrss/2025/07/03/ben-recht-standard-error-of-what-now); [checklist-assistant study](https://arxiv.org/abs/2411.03417)). 2025-26 exact diffs not confirmed from primary text: refresh step should diff the style-file checklist. Lesson: mlwright's report generator should answer each item from the manifest, with evidence links.
- ML Reproducibility Checklist: Pineau et al., "Improving Reproducibility in ML Research" JMLR 2021, https://jmlr.org/papers/v22/20-303.html. Hyperparameter ranges, number of runs, measure of central tendency and variation, compute, data splits.
- Model Cards: Mitchell et al. FAT* 2019, https://arxiv.org/abs/1810.03993. Intended use, factors, metrics, disaggregated evaluation, caveats.
- Datasheets for Datasets: Gebru et al. CACM 2021, https://arxiv.org/abs/1803.09010. Motivation, composition, collection, preprocessing, uses, distribution, maintenance.
- REFORMS: Kapoor et al., Science Advances 2024, https://www.science.org/doi/10.1126/sciadv.adk3452 (site https://reforms.cs.princeton.edu). 32 items in 8 modules for ML-based science.
- Leakage taxonomy: Kapoor & Narayanan, Patterns 2023, https://doi.org/10.1016/j.patter.2023.100804. Eight types: no train/test split, preprocessing on train+test, feature selection on train+test, duplicates, illegitimate features, temporal leakage, non-independence between train and test, sampling bias in test. Proposes "model info sheets". Found in 294 papers across 17 fields.
- Statistical comparison: Dietterich 1998, Neural Computation 10(7), https://doi.org/10.1162/089976698300017197 (5x2cv paired t-test; McNemar for one split). Bouthillier et al. MLSys 2021, https://arxiv.org/abs/2103.03098 (variance from data sampling, init, order; randomize more sources, many runs, test probability of outperforming). Agarwal et al. NeurIPS 2021, https://arxiv.org/abs/2108.13264 and https://github.com/google-research/rliable (Apache-2.0; IQM, stratified bootstrap CIs, performance profiles, probability of improvement). Dror et al. ACL 2018 "Hitchhiker's Guide to Testing Statistical Significance in NLP", https://aclanthology.org/P18-1128 ; Dror et al. ACL 2019 "Deep Dominance", https://aclanthology.org/P19-1266 (almost stochastic order across seeds).
- Calibration: Guo et al. ICML 2017, https://arxiv.org/abs/1706.04599 (temperature scaling). ECE pitfalls: binning bias and bin-count sensitivity (Nixon et al. 2019, https://arxiv.org/abs/1904.01685; Kumar et al. 2019, https://arxiv.org/abs/1909.10155; Roelofs et al. AISTATS 2022, https://arxiv.org/abs/2012.08668). Practice: report Brier/log loss plus reliability diagram, equal-mass bins, debiased or adaptive ECE, never ECE alone.
- Tracking: [MLflow](https://mlflow.org) (Apache-2.0, local file store or server), [W&B](https://wandb.ai) (hosted), [DVC](https://dvc.org) (Apache-2.0, git-native data and `dvc exp`). File-based manifest (JSON per run: git commit, dirty flag, config sha256, data hashes, seed, env, metrics) needs no server, diffs in git, and can export to MLflow later. mlwright default: files; adapters optional.

## 4. Neighbour overlap

Paths from `installPath` in installed_plugins.json (datawright 0.19.0, trainwright 0.5.0, labwright 0.7.0, chartwright 1.6.0, harvestwright 0.46.0, everscout 0.19.0, evergreen 1.19.1).

| Neighbour | Owns | mlwright must call, never duplicate |
|---|---|---|
| datawright (`dw.py`) | Tabular data work and stats verbs; already has a leakage checklist (known-at-decision-time, selective labels, fit inside folds, shuffled-target leak test) | `split` (stable hashed key split, groups stay together), `drift` (PSI, new categories), `calibrate` (interval hit rate with binomial p, Brier), `conformal` (split-conformal intervals), `compare` (two-group test), `profile`/`check`/`schema-diff`/`dedupe`/`join` (duplicates and join leakage), `corr`, `lift`, `debias-weights`, `sim` |
| trainwright (`tw.py`) | Local GPU training recipes: LoRA, voice, small LLM fine-tunes; recipe JSON with base hash, licence, dataset manifest, seed, eval vs base; checkpoint pick; rerun diff | Training execution and recipe for those kinds. mlwright supplies the experiment spec and significance verdict, trainwright runs and records |
| labwright | Which local GPU host is free, where models live, download placement | Compute placement before a run |
| chartwright | All charts | Reliability diagrams, learning curves, performance profiles, CI plots |
| science-study-evaluator | Appraising someone else's paper or claim | Critiquing a published ML paper; mlwright only reproduces |
| harvestwright / everscout | Finding new techniques and watching a subject | Keeping mlwright's research fresh (papers beat) |
| evergreen (evergreen-test, evergreen-worth, refresh) | Evals of skills, token worth, research refresh | Testing mlwright itself; not ML model evaluation |

## mlwright holds only

- Problem framing card: decision, cost of errors, metric chosen from the goal, the trivial baseline and the bar to beat.
- Experiment spec written before the run (hypothesis, metric, seeds, test, stop rule), locked by hash.
- Run manifest: git commit + dirty flag, config sha256, data hashes, seed, environment; diff two runs.
- Seed-variance CIs, paired tests (5x2cv, McNemar, paired bootstrap, rliable IQM, almost stochastic order) and the verdict "better / no evidence".
- Leakage audit against the Kapoor-Narayanan eight types (calling datawright for the checks it has).
- Error analysis: slices, confusion, worst cases, disaggregated metrics.
- Paper reproduction protocol: claimed vs got table with tolerance.
- Model card and datasheet generators filled from manifests; NeurIPS/REFORMS checklist answered from evidence.
- Calibration method for classifiers and LLM confidences (ECE pitfalls, temperature scaling), using datawright `calibrate` for scoring.
- Decision log tying each choice to runs.
