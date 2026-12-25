#!/usr/bin/env python3
# harvestwright: paper 2612.15488 https://arxiv.org/abs/2612.15488 tier - 2026-12-16 (curve: best-so-far vs compute, crossover, iso-score efficiency)
# harvestwright: paper 2611.31027 https://arxiv.org/abs/2611.31027 tier - 2026-12-16 (run --stop-when-settled: fixed interim looks, Bonferroni t-interval)
# changed: harvestwright: 2611.08452 https://arxiv.org/abs/2611.08452 tier - 2026-12-16 (repro: per-seed lists, Student-t prediction interval, structured deviations)
# changed: harvestwright: 2608.18066 https://arxiv.org/abs/2608.18066 tier - 2026-12-16 (compare: spread, variance-up F test, one-order)
# changed: harvestwright: 2607.02134 https://arxiv.org/abs/2607.02134 tier - 2026-12-17 (repro: per-claim tol, kind, rule, where; run hash recheck; duplicates, null sha256, tolerance alias)
"""mw.py: experiment records for ML work. Python 3.9+, standard library only.

Verbs (all print JSON with findings and hints):
  new <dir> --question Q          experiment folder + spec.json template
  lock <dir>                      stamp spec sha256; later commands warn spec-changed
  run --arm A --seeds 0-4 --metric M --out DIR -- CMD {seed}
                                  run CMD once per seed, read M from its output, write a manifest each
      [--stop-when-settled --baseline-dir D --baseline B --looks 3,5,10 [--margin X]]
                                  stop at a fixed look once the difference is settled
  manifest write --cmd C [--config F] --seed N [--data F ...] [--metric k=v ...] --out runs/<id>.json
  manifest verify <manifest>      re-hash config/data, compare commit; exit 1 on drift
  manifest diff <a> <b>           what differs between two runs
  compare <manifests... | runs.json> --metric M
                                  per-arm mean, sd, bootstrap CI, paired sign-flip test, verdict
  curve <records...> --metric M --cost-key C [--baseline iid]
                                  best-so-far score vs compute per arm, crossover budgets, efficiency
  repro <claims.json> <got.json> --tol 0.05 [--level 0.95] [--lower-better m1,m2]
                                  claimed vs got table; a per-seed list in got.json passes when the
                                  claim lies in the Student-t prediction interval of the seeds
                                  (half-width floored at tol x |seed mean|; arXiv:2611.08452)

Exit codes: 0 ok, 1 drift / failed check, 2 refused (bad input, dirty tree, too few seeds).
"""
import argparse
import datetime
import hashlib
import io
import json
import math
import os
import platform
import random
import re
import subprocess
import sys

SCHEMA = 1
SPEC_FIELDS = ["question", "hypothesis", "baseline", "changed_variable", "controls",
               "metrics", "holdout", "min_effect"]


# ---------- helpers ----------

def out(obj, code=0):
    sys.stdout.write(json.dumps(obj, indent=2, sort_keys=False) + "\n")
    return code


def finding(code, hint, level="warn", **extra):
    f = {"code": code, "level": level, "hint": hint}
    f.update(extra)
    return f


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def now():
    return datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0).isoformat()


def load_json(path):
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def save_json(path, obj):
    d = os.path.dirname(os.path.abspath(path))
    os.makedirs(d, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        json.dump(obj, f, indent=2)
        f.write("\n")


def git(args, cwd):
    try:
        r = subprocess.run(["git"] + args, cwd=cwd, capture_output=True, text=True)
    except OSError:
        return None
    return r.stdout.strip() if r.returncode == 0 else None


def git_state(cwd):
    commit = git(["rev-parse", "HEAD"], cwd)
    if commit is None:
        return None, None
    status = git(["status", "--porcelain", "--untracked-files=no"], cwd)
    return commit, bool(status)


# ---------- spec ----------

def spec_hash(spec):
    body = {k: v for k, v in spec.items() if k != "lock"}
    return hashlib.sha256(json.dumps(body, sort_keys=True).encode("utf-8")).hexdigest()


def find_spec(start):
    d = os.path.abspath(start)
    if os.path.isfile(d):
        d = os.path.dirname(d)
    for _ in range(4):
        p = os.path.join(d, "spec.json")
        if os.path.isfile(p):
            return p
        parent = os.path.dirname(d)
        if parent == d:
            break
        d = parent
    return None


def spec_findings(start):
    p = find_spec(start)
    if not p:
        return None, []
    spec = load_json(p)
    lock = spec.get("lock")
    if not lock:
        return p, [finding("spec-unlocked", "run `mw.py lock <dir>` before the first run so later edits show")]
    if lock.get("sha256") != spec_hash(spec):
        return p, [finding("spec-changed", "spec.json changed after lock: runs before and after test different "
                           "questions; revert, or start a new experiment folder", spec=p)]
    return p, []


def cmd_new(a):
    d = a.dir
    p = os.path.join(d, "spec.json")
    if os.path.exists(p):
        return out({"ok": False, "findings": [finding("exists", "spec.json already there; edit it or pick a new folder",
                                                       "error")]}, 2)
    spec = {
        "schema_version": SCHEMA,
        "question": a.question,
        "hypothesis": "",
        "baseline": "",
        "changed_variable": "",
        "controls": [],
        "metrics": [],
        "holdout": {"path": "", "source_family": "", "used": False},
        "min_effect": None,
        "created": now(),
    }
    os.makedirs(os.path.join(d, "runs"), exist_ok=True)
    save_json(p, spec)
    return out({"ok": True, "spec": p, "hint": "fill every field (one changed variable; the holdout is drawn "
                "before round one and used once), then `mw.py lock " + d + "`"})


def cmd_lock(a):
    p = os.path.join(a.dir, "spec.json")
    if not os.path.isfile(p):
        return out({"ok": False, "findings": [finding("no-spec", "run `mw.py new` first", "error")]}, 2)
    spec = load_json(p)
    empty = [k for k in SPEC_FIELDS if spec.get(k) in ("", [], None) and k != "min_effect"]
    h = spec.get("holdout")
    if isinstance(h, dict) and not h.get("path"):
        empty.append("holdout.path")
    fs = []
    if empty:
        fs.append(finding("spec-incomplete", "fill these before locking", "error", fields=empty))
        return out({"ok": False, "findings": fs}, 2)
    if spec.get("min_effect") is None:
        fs.append(finding("no-min-effect", "set min_effect (smallest gain worth acting on) so compare can rule "
                          "adopt vs adopt-partly"))
    spec["lock"] = {"sha256": spec_hash(spec), "locked_at": now()}
    save_json(p, spec)
    return out({"ok": True, "spec": p, "sha256": spec["lock"]["sha256"], "findings": fs})


# ---------- manifest ----------

def parse_metric(s):
    if "=" not in s:
        raise ValueError("metric must be k=v: %r" % s)
    k, v = s.split("=", 1)
    try:
        v = int(v) if v.strip().lstrip("-").isdigit() else float(v)
    except ValueError:
        pass
    return k.strip(), v


def cmd_manifest_write(a):
    fs = []
    repo = a.repo or os.getcwd()
    commit, dirty = git_state(repo)
    if commit is None:
        fs.append(finding("no-git", "no git commit: the code version is not pinned; put the code under git "
                          "and rerun so a fresh agent can check out this exact code"))
    elif dirty and not a.allow_dirty:
        return out({"ok": False, "findings": [finding("dirty-tree", "commit the changes first; --allow-dirty "
                   "writes the manifest but marks it dirty (not reproducible from the commit)", "error")]}, 2)
    elif dirty:
        fs.append(finding("dirty-run", "uncommitted changes were in the tree; this run cannot be rebuilt from the commit"))
    if a.config and not os.path.isfile(a.config):
        return out({"ok": False, "findings": [finding("file-missing", "config not found", "error", path=a.config)]}, 2)
    data = []
    for p in a.data or []:
        if not os.path.isfile(p):
            return out({"ok": False, "findings": [finding("file-missing", "data file not found", "error", path=p)]}, 2)
        data.append({"path": p, "sha256": sha256_file(p), "bytes": os.path.getsize(p)})
    try:
        metrics = dict(parse_metric(m) for m in a.metric or [])
    except ValueError as e:
        return out({"ok": False, "findings": [finding("bad-metric", str(e), "error")]}, 2)
    spec_path, sfs = spec_findings(a.out)
    fs += sfs
    rid = a.id or os.path.splitext(os.path.basename(a.out))[0]
    if os.path.exists(a.out) and not a.force:
        return out({"ok": False, "findings": [finding("exists", "each run gets a new id; pick another --out or "
                   "pass --force", "error", path=a.out)]}, 2)
    m = {
        "schema_version": SCHEMA,
        "id": rid,
        "arm": a.arm,
        "cmd": a.cmd,
        "seed": a.seed,
        "git": {"commit": commit, "dirty": bool(dirty) if commit else None, "repo": os.path.abspath(repo) if a.abs_paths else None},
        "config": {"path": a.config, "sha256": sha256_file(a.config)} if a.config else None,
        "code": code_files(a.cmd),
        "data": data,
        "metrics": metrics,
        "env": {"python": platform.python_version(), "platform": platform.platform(),
                "machine": platform.machine()},
        "spec": {"path": spec_path, "sha256": load_json(spec_path).get("lock", {}).get("sha256")} if spec_path else None,
        "timestamp": now(),
        "status": a.status,
    }
    if not metrics:
        fs.append(finding("no-metrics", "add --metric k=v for every number you will report; a number with no "
                          "manifest cannot be checked"))
    save_json(a.out, m)
    return out({"ok": True, "manifest": a.out, "id": rid, "commit": commit, "findings": fs})


def cmd_manifest_verify(a):
    m = load_json(a.manifest)
    fs = []
    base = a.base or os.getcwd()

    def resolve(p):
        return p if os.path.isabs(p) else os.path.join(base, p)

    cfg = m.get("config") or {}
    if cfg.get("path"):
        p = resolve(cfg["path"])
        if not os.path.isfile(p):
            fs.append(finding("file-missing", "config is gone; restore it or record why", "error", path=cfg["path"]))
        elif sha256_file(p) != cfg.get("sha256"):
            fs.append(finding("config-changed", "config differs from the run; diff it against the commit or rerun "
                              "and write a new manifest", "error", path=cfg["path"]))
    for d in m.get("data") or []:
        p = resolve(d["path"])
        if not os.path.isfile(p):
            fs.append(finding("file-missing", "data file is gone", "error", path=d["path"]))
        elif sha256_file(p) != d.get("sha256"):
            fs.append(finding("data-changed", "data differs from the run: the numbers no longer describe this "
                              "file; find what regenerated it", "error", path=d["path"]))
    g = m.get("git") or {}
    if g.get("commit"):
        cur, dirty = git_state(a.repo or base)
        if cur is None:
            fs.append(finding("no-git-here", "cannot read the current commit; run verify inside the repo or pass --repo"))
        elif cur != g["commit"]:
            fs.append(finding("commit-changed", "code moved since the run; `git checkout %s` to rerun it exactly"
                              % g["commit"][:12], "error", run=g["commit"], now=cur))
        elif dirty:
            fs.append(finding("dirty-now", "the tree has uncommitted changes; a rerun now may not match"))
    else:
        fs.append(finding("no-commit", "the run pinned no commit; it cannot be rebuilt exactly", "error"))
    if g.get("dirty"):
        fs.append(finding("dirty-run", "the run was made from a dirty tree", "error"))
    _, sfs = spec_findings(a.manifest)
    fs += sfs
    bad = [f for f in fs if f["level"] == "error"]
    return out({"ok": not bad, "manifest": a.manifest, "id": m.get("id"), "findings": fs,
                "hint": "pins hold; a fresh agent can rerun `%s` with seed %s" % (m.get("cmd"), m.get("seed"))
                if not bad else "fix each error before trusting or comparing this run"}, 1 if bad else 0)


def flat(m):
    r = {}
    for k in ("cmd", "seed", "arm", "status"):
        r[k] = m.get(k)
    r["git.commit"] = (m.get("git") or {}).get("commit")
    r["git.dirty"] = (m.get("git") or {}).get("dirty")
    r["config.sha256"] = (m.get("config") or {}).get("sha256")
    for d in m.get("data") or []:
        r["data:" + d["path"]] = d.get("sha256")
    for k, v in (m.get("metrics") or {}).items():
        r["metric:" + k] = v
    for k, v in (m.get("env") or {}).items():
        r["env." + k] = v
    return r


def cmd_manifest_diff(a):
    fa, fb = flat(load_json(a.a)), flat(load_json(a.b))
    diffs = [{"key": k, "a": fa.get(k), "b": fb.get(k)} for k in sorted(set(fa) | set(fb)) if fa.get(k) != fb.get(k)]
    inputs = [d["key"] for d in diffs if not d["key"].startswith(("metric:", "env.", "seed", "arm", "status"))]
    hint = ("inputs differ (%s): metric gaps may come from these, not the change under test" % ", ".join(inputs)
            if len(inputs) > 1 else "one input differs; the metric gap is attributable to it (or to seed noise)"
            if inputs else "same inputs; any metric gap is run-to-run noise")
    return out({"ok": True, "differences": diffs, "hint": hint})


# ---------- compare ----------

def mean(xs):
    return sum(xs) / len(xs)


def sd(xs):
    if len(xs) < 2:
        return 0.0
    m = mean(xs)
    return math.sqrt(sum((x - m) ** 2 for x in xs) / (len(xs) - 1))


def pct(xs, q):
    xs = sorted(xs)
    i = q * (len(xs) - 1)
    lo, hi = int(math.floor(i)), int(math.ceil(i))
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def boot_ci(xs, rng, b):
    ms = [mean([xs[rng.randrange(len(xs))] for _ in xs]) for _ in range(b)]
    return [pct(ms, 0.025), pct(ms, 0.975)]


def boot_diff_ci(a, c, rng, b):
    ms = [mean([c[rng.randrange(len(c))] for _ in c]) - mean([a[rng.randrange(len(a))] for _ in a]) for _ in range(b)]
    return [pct(ms, 0.025), pct(ms, 0.975)]


def signflip_p(diffs, rng, b):
    n = len(diffs)
    obs = abs(sum(diffs))
    if n <= 16:
        hits = 0
        for mask in range(1 << n):
            s = sum(d if not (mask >> i) & 1 else -d for i, d in enumerate(diffs))
            if abs(s) >= obs - 1e-12:
                hits += 1
        return hits / float(1 << n), "exact"
    hits = sum(1 for _ in range(b) if abs(sum(d if rng.random() < 0.5 else -d for d in diffs)) >= obs - 1e-12)
    return (hits + 1) / float(b + 1), "monte-carlo"


def label_perm_p(a, c, rng, b):
    obs = abs(mean(c) - mean(a))
    pool = list(a) + list(c)
    hits = 0
    for _ in range(b):
        rng.shuffle(pool)
        if abs(mean(pool[len(a):]) - mean(pool[:len(a)])) >= obs - 1e-12:
            hits += 1
    return (hits + 1) / float(b + 1)


def load_records(paths, metric):
    """Return list of {arm, seed, value, id}."""
    recs = []
    for p in paths:
        obj = load_json(p)
        items = obj if isinstance(obj, list) else obj.get("runs") if isinstance(obj, dict) and "runs" in obj else [obj]
        for it in items:
            mets = it.get("metrics") if isinstance(it.get("metrics"), dict) else it
            if metric not in mets:
                raise KeyError("%s: run %s has no metric %r" % (p, it.get("id", "?"), metric))
            recs.append({"arm": it.get("arm") or "default", "seed": it.get("seed"),
                         "value": float(mets[metric]), "id": it.get("id"),
                         "manifest": "schema_version" in it, "order": it.get("order")})
    return recs


def code_files(cmd):
    """sha256 of files named in the command (the script), so a run outside git still pins its code."""
    res = []
    for t in (cmd or "").replace('"', " ").replace("'", " ").split():
        if os.path.isfile(t) and os.path.getsize(t) < (50 << 20):
            res.append({"path": t, "sha256": sha256_file(t)})
    return res


def parse_seeds(text):
    seeds = []
    for part in text.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part[1:]:
            lo, hi = part[0] + part[1:].split("-", 1)[0], part[1:].split("-", 1)[1]
            seeds += list(range(int(lo), int(hi) + 1))
        else:
            seeds.append(int(part))
    return seeds


METRIC_RE = r"\b%s\b\s*[=:]\s*(-?[0-9]*\.?[0-9]+(?:[eE][-+]?[0-9]+)?)"


def read_metric(stdout, name):
    """Last JSON line holding `name`, else the last `name=v` or `name: v` in the output."""
    for line in reversed(stdout.splitlines()):
        line = line.strip()
        if line.startswith("{"):
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if isinstance(obj, dict):
                src = obj.get("metrics") if isinstance(obj.get("metrics"), dict) else obj
                if name in src:
                    return float(src[name])
    hits = re.findall(METRIC_RE % re.escape(name), stdout)
    if hits:
        return float(hits[-1])
    raise ValueError("metric %r not found in the command output; print it as JSON or %s=value" % (name, name))


def _betacf(a, b, x):
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1.0)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        m2 = 2 * m
        for num in (m * (b - m) * x / ((a + m2 - 1) * (a + m2)),
                    -(a + m) * (a + b + m) * x / ((a + m2) * (a + m2 + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-12:
            break
    return h


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b)."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    lb = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    if x < (a + 1) / (a + b + 2):
        return math.exp(lb) * _betacf(a, b, x) / a
    return 1.0 - math.exp(lb) * _betacf(b, a, 1 - x) / b


def t_cdf(t, df):
    p = 0.5 * betainc(df / 2.0, 0.5, df / (df + t * t))
    return 1 - p if t > 0 else p


def t_ppf(q, df):
    lo, hi = -1e4, 1e4
    for _ in range(200):
        mid = (lo + hi) / 2
        if t_cdf(mid, df) < q:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def parse_looks(text, total):
    looks = sorted(set(int(x) for x in text.split(",") if x.strip()))
    looks = [k for k in looks if 3 <= k < total] + [total]
    return looks


def settle_check(diffs, alpha_look, margin=None):
    """Two-sided t-interval of the mean paired difference at level 1 - alpha_look.
    Returns (decision, [lo, hi]): 'differs' if the interval excludes 0, 'equivalent' if it lies
    inside (-margin, margin), else None."""
    n = len(diffs)
    if n < 2:
        return None, [float("-inf"), float("inf")]  # a t-interval needs at least two seeds
    m = mean(diffs)
    h = t_ppf(1 - alpha_look / 2.0, n - 1) * sd(diffs) / math.sqrt(n)
    lo, hi = m - h, m + h
    if lo > 0 or hi < 0:
        return "differs", [lo, hi]
    if margin is not None and -margin < lo and hi < margin:
        return "equivalent", [lo, hi]
    return None, [lo, hi]


def cmd_run(a):
    cmd = list(a.command)
    if cmd and cmd[0] == "--":
        cmd = cmd[1:]
    if not cmd:
        return out({"ok": False, "findings": [finding("no-command", "put the command after --, with {seed} where "
                   "the seed goes", "error")]}, 2)
    if not any("{seed}" in t for t in cmd):
        return out({"ok": False, "findings": [finding("no-seed-slot", "put {seed} in the command so each run "
                   "gets its seed", "error")]}, 2)
    try:
        seeds = parse_seeds(a.seeds)
    except ValueError:
        return out({"ok": False, "findings": [finding("bad-seeds", "use 0-4 or 0,1,2", "error")]}, 2)
    settle = None
    if a.stop_when_settled:
        if not a.baseline_dir or not a.baseline:
            return out({"ok": False, "findings": [finding("settle-args", "--stop-when-settled needs --baseline-dir "
                       "and --baseline (the arm already run on the same seeds)", "error")]}, 2)
        try:
            looks = parse_looks(a.looks, len(seeds))
        except ValueError:
            return out({"ok": False, "findings": [finding("bad-looks", "use --looks 3,5,10", "error")]}, 2)
        bpaths = [os.path.join(a.baseline_dir, f) for f in sorted(os.listdir(a.baseline_dir)) if f.endswith(".json")] \
            if os.path.isdir(a.baseline_dir) else []
        try:
            brecs = [r for r in load_records(bpaths, a.metric[0]) if r["arm"] == a.baseline] if bpaths else []
        except (KeyError, ValueError, OSError) as e:
            return out({"ok": False, "findings": [finding("bad-input", str(e), "error")]}, 2)
        bmap = {r["seed"]: r["value"] for r in brecs}
        missing = [s_ for s_ in seeds if s_ not in bmap]
        if missing:
            return out({"ok": False, "findings": [finding("baseline-seeds", "run the baseline arm on every seed first; "
                       "missing seeds %s" % missing, "error")]}, 2)
        settle = {"looks": looks, "alpha": a.alpha, "alpha_per_look": a.alpha / len(looks), "margin": a.margin,
                  "metric": a.metric[0], "baseline": a.baseline, "decision": None, "at": None}
    commit, dirty = git_state(a.repo or os.getcwd())
    if commit and dirty and not a.allow_dirty:
        return out({"ok": False, "findings": [finding("dirty-tree", "commit the changes first; --allow-dirty "
                   "writes the manifests but marks them dirty", "error")]}, 2)
    runs, fs = [], []
    for s_ in seeds:
        argv = [t.replace("{seed}", str(s_)) for t in cmd]
        line = subprocess.list2cmdline(argv) if os.name == "nt" else " ".join(argv)
        r = subprocess.run(argv, capture_output=True, text=True)
        if r.returncode != 0:
            return out({"ok": False, "runs": runs, "findings": [finding(
                "run-failed", "command failed on seed %d" % s_, "error", stderr=(r.stderr or "")[-800:])]}, 2)
        try:
            vals = {m: read_metric(r.stdout or "", m) for m in a.metric}
        except ValueError as e:
            return out({"ok": False, "runs": runs, "findings": [finding(
                "no-metric", str(e), "error", stdout=(r.stdout or "")[-800:])]}, 2)
        mpath = os.path.join(a.out, "%s-s%d.json" % (a.arm, s_))
        ns = argparse.Namespace(cmd=line, config=a.config, seed=s_, data=a.data,
                                metric=["%s=%r" % kv for kv in vals.items()], out=mpath, arm=a.arm, id=None,
                                status="ok", repo=a.repo, allow_dirty=True, force=a.force, abs_paths=False)
        buf, old = io.StringIO(), sys.stdout
        sys.stdout = buf
        try:
            code = cmd_manifest_write(ns)
        finally:
            sys.stdout = old
        res = json.loads(buf.getvalue())
        if code != 0:
            return out({"ok": False, "runs": runs, "findings": res.get("findings", [])}, code)
        for f in res.get("findings", []):
            if f["code"] not in [x["code"] for x in fs]:
                fs.append(f)
        runs.append({"seed": s_, "manifest": mpath, "id": res.get("id"), "metrics": vals})
        if settle and len(runs) in settle["looks"]:
            diffs = [r["metrics"][settle["metric"]] - bmap[r["seed"]] for r in runs]
            dec, ci = settle_check(diffs, settle["alpha_per_look"], a.margin)
            settle.setdefault("history", []).append({"n": len(runs), "mean_diff": round(mean(diffs), 6),
                                                     "ci": [round(x, 6) for x in ci], "decision": dec})
            if dec:
                settle.update(decision=dec, at=len(runs))
                m = load_json(mpath)
                m["settled"] = {"decision": dec, "after_runs": len(runs), "of": len(seeds),
                                "alpha_per_look": settle["alpha_per_look"], "looks": settle["looks"]}
                save_json(mpath, m)
                break
    if settle:
        if settle["decision"] is None:
            fs.append(finding("not-settled", "all %d seeds ran and the difference is still unsettled at alpha/looks; "
                              "run compare for the verdict" % len(runs), "info"))
        else:
            fs.append(finding("stopped-early" if settle["at"] < len(seeds) else "settled-at-end",
                              "%s after %d of %d seeds (per-look alpha %.4g); confirm with compare"
                              % (settle["decision"], settle["at"], len(seeds), settle["alpha_per_look"]), "info"))
    return out({"ok": True, "arm": a.arm, "n": len(runs), "runs": runs, "findings": fs, "settle": settle,
                "next": "mw.py compare %s/*.json --metric %s --baseline <arm>" % (a.out, a.metric[0])})


def betainc(a, b, x):
    """Regularized incomplete beta I_x(a, b) by Lentz continued fraction."""
    if x <= 0:
        return 0.0
    if x >= 1:
        return 1.0
    if x > (a + 1) / (a + b + 2):
        return 1.0 - betainc(b, a, 1.0 - x)
    lfront = math.lgamma(a + b) - math.lgamma(a) - math.lgamma(b) + a * math.log(x) + b * math.log(1 - x)
    tiny = 1e-300
    c, d = 1.0, 1.0 - (a + b) * x / (a + 1)
    d = 1.0 / (d if abs(d) > tiny else tiny)
    h = d
    for m in range(1, 300):
        for num in (m * (b - m) * x / ((a + 2 * m - 1) * (a + 2 * m)),
                    -(a + m) * (a + b + m) * x / ((a + 2 * m) * (a + 2 * m + 1))):
            d = 1.0 + num * d
            d = 1.0 / (d if abs(d) > tiny else tiny)
            c = 1.0 + num / c
            c = c if abs(c) > tiny else tiny
            h *= d * c
        if abs(d * c - 1.0) < 1e-12:
            break
    return math.exp(lfront) * h / a


def f_sf(f, d1, d2):
    """P(F(d1, d2) > f)."""
    return betainc(d2 / 2.0, d1 / 2.0, d2 / (d2 + d1 * f)) if f > 0 else 1.0


def cmd_compare(a):
    try:
        recs = load_records(a.inputs, a.metric)
    except (KeyError, ValueError, OSError) as e:
        return out({"ok": False, "findings": [finding("bad-input", str(e), "error")]}, 2)
    unpinned = sum(1 for r in recs if not r.get("manifest"))
    arms = []
    for r in recs:
        if r["arm"] not in arms:
            arms.append(r["arm"])
    by = {k: [r for r in recs if r["arm"] == k] for k in arms}
    base = a.baseline or arms[0]
    noise = a.noise_arm
    cands = [k for k in arms if k not in (base, noise)]
    if base not in by or len(cands) != 1 or (noise and noise not in by):
        return out({"ok": False, "arms": arms, "findings": [finding(
            "arms", "need a baseline arm and exactly one candidate arm (plus an optional --noise-arm); set 'arm' "
            "in each manifest (`manifest write --arm`) and pass --baseline", "error")]}, 2)
    cand = cands[0]
    short = {k: len(v) for k, v in by.items() if len(v) < 3}
    if short:
        return out({"ok": False, "findings": [finding(
            "too-few-seeds", "run more seeds: at least 3 per arm (5 if the result lands near the noise floor); "
            "one run per arm cannot separate a change from seed noise", "error", counts=short)]}, 2)
    rng = random.Random(a.seed)
    sign = -1.0 if a.lower_better else 1.0
    summary = {}
    for k, v in by.items():
        xs = [r["value"] for r in v]
        summary[k] = {"n": len(xs), "mean": round(mean(xs), 6), "sd": round(sd(xs), 6),
                      "ci95": [round(x, 6) for x in boot_ci(xs, rng, a.boot)], "seeds": [r["seed"] for r in v],
                      "spread": round(max(xs) - min(xs), 6)}
    bmap = {r["seed"]: r["value"] for r in by[base] if r["seed"] is not None}
    cmap = {r["seed"]: r["value"] for r in by[cand] if r["seed"] is not None}
    matched = sorted(set(bmap) & set(cmap), key=str)
    fs = []
    if unpinned:
        fs.append(finding("no-manifest", "%d of %d runs have no manifest, so their numbers cannot be checked; "
                          "rerun them with `mw.py run` (writes one per seed) and compare the manifests"
                          % (unpinned, len(recs))))
    av, cv = [r["value"] for r in by[base]], [r["value"] for r in by[cand]]
    if len(matched) >= 3:
        diffs = [cmap[s] - bmap[s] for s in matched]
        delta = mean(diffs)
        ci = boot_ci(diffs, rng, a.boot)
        p, how = signflip_p(diffs, rng, a.perm)
        test = {"kind": "paired sign-flip permutation (%s)" % how, "matched_seeds": len(matched), "p": round(p, 6)}
        if len(matched) <= 5:
            fs.append(finding("low-power", "with %d pairs the smallest possible two-sided p is %.3f; run more seeds "
                              "if you need p<0.05" % (len(matched), 2.0 / (1 << len(matched)))))
    else:
        delta = mean(cv) - mean(av)
        ci = boot_diff_ci(av, cv, rng, a.boot)
        p = label_perm_p(av, cv, rng, a.perm)
        test = {"kind": "unpaired label permutation", "matched_seeds": len(matched), "p": round(p, 6)}
        fs.append(finding("unpaired", "seeds do not match across arms; rerun both arms on the same seeds for a "
                          "paired test (more power)"))
    noise_floor = None
    if noise:
        nv = [r["value"] for r in by[noise]]
        nmap = {r["seed"]: r["value"] for r in by[noise] if r["seed"] is not None}
        nm = sorted(set(bmap) & set(nmap), key=str)
        noise_floor = abs(mean([nmap[s] - bmap[s] for s in nm])) if len(nm) >= 3 else abs(mean(nv) - mean(av))
    # harvestwright: paper-2608.18066 https://arxiv.org/abs/2608.18066 tier - 2026-12-16
    # a candidate can tie on the mean while its seeds swing far wider; say so (does not change the verdict)
    bsd, csd = summary[base]["sd"], summary[cand]["sd"]
    # one-sided F test on the variance ratio; --max-sd-ratio stays as a floor on the effect size
    dfc, dfb = len(by[cand]) - 1, len(by[base]) - 1
    f_p = f_sf((csd / bsd) ** 2, dfc, dfb) if bsd > 0 else 0.0
    if ((bsd > 0 and csd / bsd >= a.max_sd_ratio) or (bsd == 0 and csd > 0)) and f_p < 0.05:
        fs.append(finding("variance-up", "candidate sd %.6g is %s the baseline's %.6g (spread %.6g vs %.6g); rerun "
                          "more seeds and report the worst run next to the mean"
                          % (csd, "%.2fx" % (csd / bsd) if bsd else "above", bsd, summary[cand]["spread"],
                             summary[base]["spread"]), sd_ratio=round(csd / bsd, 3) if bsd else None,
                          f_p=round(f_p, 6)))
    sp_path = find_spec(a.inputs[0])
    stateful = bool(sp_path and load_json(sp_path).get("stateful"))
    orders = {k: {r["order"] for r in by[k] if r["order"] is not None} for k in by}
    others = [k for k in (base, noise) if k]
    one_order = len(orders[cand]) == 1 and any(len(orders[k]) > 1 for k in others)
    if one_order or (stateful and not any(orders.values())):
        fs.append(finding("one-order", "the candidate ran in one task order (or no order is recorded for a stateful "
                          "method); rerun it on shuffled orders, since a stateful method's score can depend on order"))
    min_effect = a.min_effect
    if min_effect is None:
        sp = sp_path
        if sp:
            min_effect = load_json(sp).get("min_effect")
            _, sfs = spec_findings(a.inputs[0])
            fs += sfs
    # with few pairs the sign-flip test cannot reach alpha; then a result at the smallest possible p counts
    p_floor = 2.0 / (1 << len(matched)) if len(matched) >= 3 else 0.0
    sig = p < a.alpha or (p_floor >= a.alpha and p <= p_floor + 1e-9)
    good = delta * sign
    lo_good, hi_good = sorted([ci[0] * sign, ci[1] * sign])
    if noise_floor is not None and abs(delta) <= noise_floor:
        verdict, why = "inconclusive", "gap %.6g is inside the no-change noise floor %.6g" % (abs(delta), noise_floor)
    elif lo_good > 0 and sig:
        if min_effect is None or lo_good >= min_effect:
            verdict, why = "adopt", "better on %s; CI clears %s" % (a.metric, "0" if min_effect is None else "min_effect")
        elif good >= min_effect:
            verdict, why = "adopt-partly", "mean gain reaches min_effect but the CI lower bound does not; claim the narrower gain"
        else:
            verdict, why = "skip", "real but smaller than min_effect %.6g" % min_effect
    elif hi_good < 0 and sig:
        verdict, why = "skip", "candidate is worse on %s" % a.metric
    elif min(len(av), len(cv)) < 5:
        verdict, why = "inconclusive", "CI spans 0 with under 5 seeds per arm; run 5 or more"
    else:
        verdict, why = "skip", "no detectable gain at %d seeds per arm" % min(len(av), len(cv))
    if min_effect is None:
        fs.append(finding("no-min-effect", "pass --min-effect (or set it in spec.json) so a tiny real gain is not adopted"))
    return out({"ok": True, "metric": a.metric, "direction": "lower-better" if a.lower_better else "higher-better",
                "baseline": base, "candidate": cand, "arms": summary,
                "delta": round(delta, 6), "delta_ci95": [round(x, 6) for x in ci], "test": test,
                "noise_floor": None if noise_floor is None else round(noise_floor, 6), "min_effect": min_effect,
                "bootstrap": {"resamples": a.boot, "seed": a.seed},
                "verdict": verdict, "why": why, "findings": fs,
                "hint": "report the verdict with these numbers and the manifest ids; never one number"})


# ---------- curve ----------

def load_curve_records(paths, metric, cost_key):
    """Return {arm: {seed: [(cumulative_cost, score), ...]}} from manifests or lists of
    {arm, seed, step?, <cost_key>, <metric>} (cost per record; cumulated in step order)."""
    raw = []
    for p in paths:
        obj = load_json(p)
        items = obj if isinstance(obj, list) else obj.get("runs") if isinstance(obj, dict) and "runs" in obj else [obj]
        for i, it in enumerate(items):
            mets = it.get("metrics") if isinstance(it.get("metrics"), dict) else it
            for k in (metric, cost_key):
                if k not in mets and k not in it:
                    raise KeyError("%s: record %s has no %r" % (p, it.get("id", i), k))
            raw.append((it.get("arm") or "default", it.get("seed"), it.get("step", len(raw)),
                        float(mets.get(cost_key, it.get(cost_key))), float(mets.get(metric, it.get(metric)))))
    by = {}
    for arm, seed, step, cost, score in raw:
        by.setdefault(arm, {}).setdefault(seed, []).append((step, cost, score))
    res = {}
    for arm, seeds in by.items():
        res[arm] = {}
        for seed, rows in seeds.items():
            rows.sort(key=lambda r: (r[0] is None, r[0]))
            tot, pts = 0.0, []
            for _, cost, score in rows:
                tot += cost
                pts.append((tot, score))
            res[arm][seed] = pts
    return res


def best_at(pts, budget, sign):
    best = None
    for c, s in pts:
        if c > budget + 1e-12:
            break
        if best is None or s * sign > best * sign:
            best = s
    return best


def curve_table(data, lower_better=False, budgets=None, points=12):
    sign = -1.0 if lower_better else 1.0
    arms = list(data)
    if not budgets:
        lo = min(pts[0][0] for a in arms for pts in data[a].values() if pts)
        hi = min(max(pts[-1][0] for pts in data[a].values() if pts) for a in arms)
        if hi <= lo:
            budgets = [hi]
        else:
            r = (hi / lo) ** (1.0 / (points - 1)) if lo > 0 else None
            budgets = [lo * r ** i for i in range(points)] if r else [lo + (hi - lo) * i / (points - 1) for i in range(points)]
            budgets[-1] = hi
    rows = []
    for b in budgets:
        row = {"budget": round(b, 6), "arms": {}}
        for a_ in arms:
            vals = [best_at(p, b, sign) for p in data[a_].values()]
            vals = [v for v in vals if v is not None]
            row["arms"][a_] = {"best_mean": round(mean(vals), 6) if vals else None, "n": len(vals),
                               "per_compute": round(mean(vals) / b, 6) if vals and b > 0 else None}
        ok = [(v["best_mean"], k) for k, v in row["arms"].items() if v["best_mean"] is not None]
        row["leader"] = max(ok, key=lambda t: t[0] * sign)[1] if ok else None
        rows.append(row)
    cross = []
    for prev, cur in zip(rows, rows[1:]):
        if prev["leader"] and cur["leader"] and prev["leader"] != cur["leader"]:
            cross.append({"between": [prev["budget"], cur["budget"]], "from": prev["leader"], "to": cur["leader"]})
    return rows, cross


def cost_to_reach(pts, target, sign):
    for c, s in pts:
        if s * sign >= target * sign:
            return c
    return None


def cmd_curve(a):
    try:
        data = load_curve_records(a.inputs, a.metric, a.cost_key)
    except (KeyError, ValueError, OSError) as e:
        return out({"ok": False, "findings": [finding("bad-input", str(e), "error")]}, 2)
    if len(data) < 2:
        return out({"ok": False, "findings": [finding("arms", "need two arms: the loop and an IID best-of-n baseline "
                   "at the same compute (set 'arm' on each record)", "error")]}, 2)
    sign = -1.0 if a.lower_better else 1.0
    budgets = [float(x) for x in a.budgets.split(",")] if a.budgets else None
    rows, cross = curve_table(data, a.lower_better, budgets, a.points)
    base = a.baseline if a.baseline in data else None
    fs = []
    if a.baseline and not base:
        fs.append(finding("no-baseline", "arm %r not found; arms are %s" % (a.baseline, list(data))))
    if not base:
        fs.append(finding("no-iid-baseline", "name the best-of-n independent-samples arm with --baseline; an "
                          "iterative or agent loop is only a gain over IID sampling at equal compute"))
    # iso-score efficiency: compute each arm needs (median over seeds) to reach rank-based targets
    finals = sorted(best_at(p, float("inf"), sign) for d in data.values() for p in d.values())
    targets = [pct(finals, q) for q in (0.25, 0.5, 0.75)]
    if a.lower_better:
        targets = targets[::-1]
    eff = []
    for t in targets:
        e = {"target": round(t, 6), "cost": {}}
        for arm, d in data.items():
            cs = [cost_to_reach(p, t, sign) for p in d.values()]
            hit = sorted(c for c in cs if c is not None)
            e["cost"][arm] = {"median": round(pct(hit, 0.5), 6) if len(hit) * 2 > len(cs) else None,
                              "reached": "%d/%d" % (len(hit), len(cs))}
        if base:
            bc = e["cost"][base]["median"]
            bmax = max(p[-1][0] for p in data[base].values())
            e["efficiency_vs_baseline"] = {}
            for k, v in e["cost"].items():
                if k == base or not v["median"]:
                    continue
                # baseline never reached the target: its whole budget is a lower bound on what it needs
                e["efficiency_vs_baseline"][k] = {"ratio": round((bc or bmax) / v["median"], 4),
                                                  "lower_bound": bc is None}
        eff.append(e)
    if cross:
        fs.append(finding("leader-flips", "the leader changes with budget; a compare at one budget can pick "
                          "either arm. Report the curve and the crossover"))
    final = rows[-1]
    return out({"ok": True, "metric": a.metric, "cost_key": a.cost_key,
                "direction": "lower-better" if a.lower_better else "higher-better", "baseline": base,
                "curve": rows, "crossovers": cross, "leader_at_max_budget": final["leader"],
                "efficiency": eff, "findings": fs,
                "hint": "report best-so-far vs compute for every arm, the crossover budgets, and the compute "
                        "ratio to reach each target; never one budget"})


# ---------- repro ----------

def _num(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _numlist(v):
    return isinstance(v, list) and len(v) > 0 and all(_num(x) for x in v)


def claim_map(obj):
    if isinstance(obj, dict) and isinstance(obj.get("claims"), list):
        return {c["name"]: c["value"] for c in obj["claims"]}, obj.get("deviations")
    if isinstance(obj, dict) and isinstance(obj.get("metrics"), dict):
        return dict(obj["metrics"]), obj.get("deviations")
    if isinstance(obj, dict):
        return {k: v for k, v in obj.items() if _num(v) or _numlist(v)}, obj.get("deviations")
    raise ValueError("expected {name: value}, {claims: [...]} or a manifest")


# harvestwright: 2607.02134 https://arxiv.org/abs/2607.02134 tier - 2026-12-17 (per-claim acceptance rules)
CLAIM_KEYS = ("name", "value", "tol", "kind", "rule", "where")
CLAIM_KINDS = ("numeric", "structural", "distributional")
GOT_KEYS = ("name", "value", "run", "pass", "evidence")


def _got_entry(v):
    return _num(v) or _numlist(v) or isinstance(v, list) or (
        isinstance(v, dict) and any(k in v for k in ("value", "pass", "evidence", "run")))


def claim_specs(obj):
    """Claims as {name: spec}. A {claims: [...]} row may carry tol, kind, rule, where; other keys are listed."""
    unknown = []
    if isinstance(obj, dict) and isinstance(obj.get("claims"), list):
        specs = {}
        for c in obj["claims"]:
            if not isinstance(c, dict) or "name" not in c:
                raise ValueError("each claim needs a name")
            extra = sorted(k for k in c if k not in CLAIM_KEYS and k != "tolerance")
            if extra:
                unknown.append({"name": c["name"], "keys": extra})
            c = dict(c)
            if "tolerance" in c and "tol" not in c:
                c["tol"] = c["tolerance"]
                c["_alias"] = True
            key = c["name"]
            if key in specs:
                specs[key]["_dup"] = True
                c["_dup"] = True
                n = 2
                while "%s#%d" % (key, n) in specs:
                    n += 1
                key = "%s#%d" % (key, n)
            specs[key] = c
        return specs, unknown
    flat, _ = claim_map(obj)
    return {k: {"name": k, "value": v} for k, v in flat.items()}, unknown


def got_entries(obj):
    """Got values as {name: number | list | {value, run, pass, evidence}} plus deviations."""
    if isinstance(obj, dict) and isinstance(obj.get("claims"), list):
        res = {}
        for c in obj["claims"]:
            if isinstance(c, dict) and "name" in c:
                res[c["name"]] = {k: v for k, v in c.items() if k != "name"}
        return res, obj.get("deviations")
    if isinstance(obj, dict) and isinstance(obj.get("metrics"), dict):
        return dict(obj["metrics"]), obj.get("deviations")
    if isinstance(obj, dict):
        return {k: v for k, v in obj.items() if k != "deviations" and _got_entry(v)}, obj.get("deviations")
    raise ValueError("expected {name: value}, {claims: [...]} or a manifest")


def check_run(run, base):
    """A got row's run: a path (must exist) or {path, sha256} (rehashed; a 12+ char prefix is enough).
    Returns (code, note) for a failure or None."""
    if isinstance(run, str):
        path, want = run, None
    elif isinstance(run, dict) and isinstance(run.get("path"), str):
        if "sha256" in run and not isinstance(run["sha256"], str):
            return "run-bad", "run sha256 is null or not a string; record the hash or give the path alone"
        path, want = run["path"], run.get("sha256")
    else:
        return "run-bad", "run is a path or {path, sha256}"
    full = path if os.path.isabs(path) else os.path.join(base, path)
    if not os.path.isfile(full):
        return "run-missing", "run file not found: %s" % path
    if want is not None:
        want = str(want).lower()
        if len(want) < 12:
            return "run-bad", "run sha256 needs at least 12 hex characters"
        if not sha256_file(full).startswith(want):
            return "run-hash-changed", "run file changed since its sha256 was recorded: %s" % path
    return None


def tol_for(spec, default):
    """Per-claim tol if given, else --tol. Returns (tol, error note)."""
    if "tol" not in spec:
        return default, None
    t = spec["tol"]
    if not _num(t) or not math.isfinite(float(t)) or t < 0:
        return None, "tol must be a finite number >= 0 (got %r)" % (t,)
    return float(t), None


# harvestwright: 2611.08452 https://arxiv.org/abs/2611.08452 tier - 2026-12-16
LOWER_BETTER_HINTS = ("mae", "mse", "rmse", "loss", "error", "err", "perplexity", "ppl", "wer", "cer", "latency")


def is_lower_better(name, explicit):
    if explicit is not None:
        return name in explicit
    low = name.lower()
    return any(re.search(r"(^|[^a-z])" + h + r"($|[^a-z])", low) for h in LOWER_BETTER_HINTS)


def seed_interval(values, claimed, level, tol):
    """Student-t prediction interval for one new seed: mean +- t(1-(1-level)/2, n-1) sd sqrt(1+1/n),
    half-width floored at tol x |seed mean| (arXiv:2611.08452 compatibility interval)."""
    n = len(values)
    m = sum(values) / n
    sd = math.sqrt(sum((x - m) ** 2 for x in values) / (n - 1))
    half = t_ppf(1 - (1 - level) / 2, n - 1) * sd * math.sqrt(1 + 1.0 / n)
    floor = tol * abs(m) if m else tol  # from the seed mean, so both edges get the same floor
    floored = half < floor
    half = max(half, floor)
    return m, sd, m - half, m + half, floored


def check_deviations(devs):
    """Structured deviations are {what, why, affects, kind}; warn on entries missing why."""
    fs = []
    if not isinstance(devs, list):
        return fs
    no_why = [d.get("what", "?") for d in devs if isinstance(d, dict) and not str(d.get("why") or "").strip()]
    if no_why:
        fs.append(finding("deviation-no-why", "give each deviation a 'why' (and 'affects', 'kind': execution, "
                          "correctness or convenience) so a reader can judge whether it explains a gap",
                          names=no_why))
    bad_kind = [d.get("what", "?") for d in devs if isinstance(d, dict) and d.get("kind") not in
                (None, "execution", "correctness", "convenience")]
    if bad_kind:
        fs.append(finding("deviation-bad-kind", "kind is one of execution, correctness, convenience", names=bad_kind))
    return fs


def numeric_row(name, cv, gv, tol, a, lower):
    """One numeric claim against a single value or a per-seed list; returns the row dict."""
    if isinstance(gv, list):
        if not gv or not _numlist(gv):
            return {"name": name, "claimed": cv, "got": gv, "rel_diff": None, "pass": False,
                    "note": "per-seed list is empty" if not gv else "per-seed list must hold numbers only"}
        if not all(math.isfinite(float(x)) for x in gv):
            return {"name": name, "claimed": cv, "got": [x if math.isfinite(float(x)) else None for x in gv],
                    "rel_diff": None, "pass": False, "note": "non-finite seed value (NaN or inf)"}
        if len(gv) == 1:
            gv = gv[0]
        else:
            lb = is_lower_better(name, lower)
            m, sd, lo, hi, floored = seed_interval([float(x) for x in gv], float(cv), a.level, tol)
            ok = lo <= float(cv) <= hi
            note = "inside %g%% prediction interval of %d seeds" % (a.level * 100, len(gv))
            if not ok:
                better = (float(cv) < lo) if lb else (float(cv) > hi)
                note = ("claim is better than the seeds support (overclaim)" if better
                        else "claim is worse than the seeds (seeds beat the paper)")
            return {"name": name, "claimed": cv, "got": round(m, 6), "n": len(gv), "sd": round(sd, 6),
                    "interval": [round(lo, 6), round(hi, 6)], "level": a.level,
                    "floored_by_tol": floored, "direction": "lower-better" if lb else "higher-better",
                    "rel_diff": round(abs(m - float(cv)) / (abs(float(cv)) or 1.0), 6),
                    "pass": bool(ok), "note": note}
    if not _num(gv) or not math.isfinite(float(gv)):
        return {"name": name, "claimed": cv, "got": gv if _num(gv) and math.isfinite(float(gv)) else None,
                "rel_diff": None, "pass": False, "note": "got is not a finite number"}
    if isinstance(cv, int) and isinstance(gv, int) and not isinstance(cv, bool):
        ok, rd, note = cv == gv, (abs(gv - cv) / abs(cv) if cv else (0.0 if gv == cv else None)), "integer: exact match"
    else:
        denom = abs(float(cv)) if cv else 1.0
        rd = abs(float(gv) - float(cv)) / denom
        ok, note = rd <= tol, "relative to claimed" if cv else "claimed is 0: absolute difference"
    return {"name": name, "claimed": cv, "got": gv,
            "rel_diff": None if rd is None else round(rd, 6), "pass": bool(ok), "note": note}


# harvestwright: inclusionai-uni-merge-qwen3.5 https://huggingface.co/collections/inclusionAI/uni-merge tier - 2026-12-25
def cmd_basecheck(a):
    """A gain over a base that scores below its own publisher's figure is first a statement about the harness."""
    try:
        rows = load_json(a.rows)
    except (ValueError, OSError) as e:
        return out({"ok": False, "findings": [finding("bad-input", str(e), "error")]}, 2)
    rows = rows.get("rows") if isinstance(rows, dict) else rows
    if not isinstance(rows, list) or not rows:
        return out({"ok": False, "findings": [finding(
            "bad-input", "expected a list of {name, base, new, published, chance}", "error")]}, 2)
    if not math.isfinite(a.tol) or a.tol < 0:
        return out({"ok": False, "findings": [finding("bad-tol", "--tol is a finite number >= 0", "error")]}, 2)
    lower = None if a.lower_better is None else set(x.strip() for x in a.lower_better.split(",") if x.strip())
    res, floor, weak, hollow, bare, names = [], [], [], [], [], set()
    for i, r in enumerate(rows):
        name = r.get("name") if isinstance(r, dict) else None
        vals = {k: r.get(k) for k in ("base", "new", "published", "chance")} if name else {}
        bad = [k for k, v in vals.items() if (v is not None or k in ("base", "new")) and not (_num(v) and math.isfinite(v))]
        if not name or bad or name in names:
            why = "has no name" if not name else "is listed twice" if name in names else "needs finite numbers for " + ", ".join(bad)
            return out({"ok": False, "findings": [finding("bad-input", "row %d %s" % (i + 1, why), "error")]}, 2)
        names.add(name)
        base, new, pub, chance = (vals[k] for k in ("base", "new", "published", "chance"))
        sign = -1 if is_lower_better(name, lower) else 1
        won = sign * (new - base) > 0
        row = {"name": name, "base": base, "new": new, "published": pub, "gain": round(new - base, 4), "holds": None}
        if sign > 0 and (base == 0 if chance is None else base <= chance):
            floor.append(name)
        if pub is None:
            bare.append(name)
        else:
            row["gain_over_published"] = round(new - pub, 4)
            row["holds"] = won and sign * (new - pub) > 0
            if sign * (pub - base) > a.tol * abs(pub):
                weak.append(name)
            if won and not row["holds"]:
                hollow.append(name)
        res.append(row)
    fs = []
    if floor:
        fs.append(finding("base-at-floor", "the base scores at or below chance: read its raw answers (first token, "
                          "stripping, template, length cut) before calling it ability", "error", names=floor))
    if hollow:
        fs.append(finding("win-below-published", "beats the base as scored here, not the base as its publisher scored it: "
                          "rerun the base with its own card's settings before quoting the gain", "error", names=hollow))
    if weak:
        fs.append(finding("weak-base", "the base scores under its published figure by more than --tol: the harness, "
                          "split or thinking mode differs", names=weak))
    if bare:
        fs.append(finding("no-published", "no published score given; look for one in the base's own card", names=bare))
    known = [r for r in res if r["holds"] is not None]
    return out({"ok": not (floor or hollow), "wins": sum(bool(r["holds"]) or r["name"] in hollow for r in known),
                "wins_that_hold": sum(bool(r["holds"]) for r in known), "compared": len(known), "rows": res, "findings": fs},
               1 if floor or hollow else 0)


def cmd_repro(a):
    try:
        claims, unknown = claim_specs(load_json(a.claims))
        got, devs = got_entries(load_json(a.got))
    except (ValueError, OSError, KeyError, TypeError) as e:
        return out({"ok": False, "findings": [finding("bad-input", str(e), "error")]}, 2)
    if not claims:
        return out({"ok": False, "findings": [finding(
            "no-claims", "no numeric claims found in the claims file; write it as {name: value}, "
            "{'claims': [{'name': ..., 'value': ...}]} or {'metrics': {...}}", "error")]}, 2)
    lower = None if a.lower_better is None else set(x.strip() for x in a.lower_better.split(",") if x.strip())
    if not 0 < a.level < 1:
        return out({"ok": False, "findings": [finding("bad-level", "--level is a fraction such as 0.95", "error")]}, 2)
    if not math.isfinite(a.tol) or a.tol < 0:
        return out({"ok": False, "findings": [finding("bad-tol", "--tol is a finite number >= 0", "error")]}, 2)
    base = os.path.dirname(os.path.abspath(a.got))
    rows, missing = [], []
    errs = {}  # code -> names

    def err(code, name):
        errs.setdefault(code, []).append(name)

    aliased = [s.get("name") for s in claims.values() if s.get("_alias")]
    for key, spec in claims.items():
        name = spec.get("name", key)
        kind = spec.get("kind", "numeric")
        cv = spec.get("value")
        tol, tol_bad = tol_for(spec, a.tol)
        extra = {"kind": kind, "tol_used": tol}
        if "where" in spec:
            extra["where"] = spec["where"]
        if kind != "numeric":
            extra["rule"] = spec.get("rule")
        entry = got.get(name)
        if spec.get("_dup"):
            err("duplicate-claim", name)
            row = {"name": name, "claimed": cv, "got": None, "rel_diff": None, "pass": False,
                   "note": "claim name appears more than once; each row fails until the names are unique"}
        elif name not in got:
            missing.append(name)
            row = {"name": name, "claimed": cv, "got": None, "rel_diff": None, "pass": False, "note": "not measured"}
        elif kind not in CLAIM_KINDS:
            err("bad-kind", name)
            row = {"name": name, "claimed": cv, "got": None, "rel_diff": None, "pass": False,
                   "note": "kind is one of numeric, structural, distributional"}
        elif tol_bad:
            err("bad-tol", name)
            row = {"name": name, "claimed": cv, "got": None, "rel_diff": None, "pass": False, "note": tol_bad}
        elif kind != "numeric":
            rule = str(spec.get("rule") or "").strip()
            ev = entry.get("evidence") if isinstance(entry, dict) else None
            verdict = entry.get("pass") if isinstance(entry, dict) else None
            if not rule:
                err("rule-missing", name)
                ok, note = False, "a %s claim needs a 'rule' written before the run" % kind
            elif not isinstance(verdict, bool) or not str(ev or "").strip():
                err("evidence-missing", name)
                ok, note = False, "a %s claim needs got {pass: true|false, evidence: ...}; a number alone does not pass" % kind
            else:
                ok, note = verdict, "judged by the recorded rule"
            row = {"name": name, "claimed": cv, "got": entry, "rel_diff": None, "pass": bool(ok), "note": note}
        elif not _num(cv) or not math.isfinite(float(cv)):
            err("bad-claim", name)
            row = {"name": name, "claimed": cv, "got": None, "rel_diff": None, "pass": False,
                   "note": "a numeric claim needs a finite value"}
        else:
            gv = entry.get("value") if isinstance(entry, dict) else entry
            row = numeric_row(name, cv, gv, tol, a, lower)
        if isinstance(entry, dict) and "run" in entry:
            extra["run"] = entry["run"]
            bad = check_run(entry["run"], base)
            if bad:
                err(bad[0], name)
                row["pass"] = False
                row["note"] = row["note"] + "; " + bad[1]
        row.update(extra)
        rows.append(row)
    fs = []
    if missing:
        fs.append(finding("missing-claims", "measure every claimed number or say why it cannot be", "error", names=missing))
    hints = {"bad-kind": "kind is numeric (default), structural or distributional",
             "bad-tol": "a per-claim tol is a finite number >= 0, taken from the paper's own accuracy class",
             "bad-claim": "a numeric claim needs a finite 'value'",
             "rule-missing": "write the acceptance rule for each structural or distributional claim before the run",
             "evidence-missing": "give structural and distributional rows {pass, evidence} in got.json",
             "run-missing": "the run named in got.json is gone; rerun or point at the manifest that produced the value",
             "run-hash-changed": "the run file was edited after its hash was recorded; the value is not traceable",
             "duplicate-claim": "give each claim a unique name; duplicates are not merged or overwritten",
             "run-bad": "run is a manifest path or {path, sha256} with 12+ hex characters"}
    for code, names in errs.items():
        fs.append(finding(code, hints[code], "error", names=names))
    if unknown:
        fs.append(finding("unknown-claim-key", "claim keys are name, value, tol, kind, rule, where; "
                          "other keys are ignored (a missing tol falls back to --tol %g)" % a.tol, names=unknown))
    if aliased:
        fs.append(finding("tol-alias", "'tolerance' was read as 'tol'; write 'tol' (without either, --tol %g applies)"
                          % a.tol, names=aliased))
    if not devs:
        fs.append(finding("no-deviations", "list every way your setup differs from the paper (data version, "
                          "epochs, hardware, library versions, upstream SHA) under 'deviations' in got.json"))
    fs.extend(check_deviations(devs))
    failed = [r["name"] for r in rows if not r["pass"]]
    return out({"ok": not failed, "tolerance": a.tol, "rows": rows, "passed": len(rows) - len(failed),
                "failed": len(failed), "missing": missing, "deviations": devs or [], "findings": fs,
                "hint": "reproduced within tolerance" if not failed else
                "not reproduced: report each failing row with the deviations; do not round it to a pass"},
               1 if failed else 0)


# ---------- cli ----------

def build():
    ap = argparse.ArgumentParser(prog="mw.py", description=__doc__.split("\n")[0])
    ap.add_argument("--json", action="store_true", default=True, help="JSON output (the default and only format)")
    sub = ap.add_subparsers(dest="verb", required=True)

    p = sub.add_parser("new", help="experiment folder + spec.json")
    p.add_argument("dir")
    p.add_argument("--question", required=True)
    p.set_defaults(fn=cmd_new)

    p = sub.add_parser("lock", help="stamp spec.json sha256")
    p.add_argument("dir")
    p.set_defaults(fn=cmd_lock)

    m = sub.add_parser("manifest", help="write | verify | diff run manifests")
    ms = m.add_subparsers(dest="mverb", required=True)
    w = ms.add_parser("write", help="record one run: command, config and data hashes, seed, metrics, commit")
    w.add_argument("--cmd", required=True, help="the exact command that produced the run")
    w.add_argument("--config", help="config file to hash (optional; files named in --cmd are hashed anyway)")
    w.add_argument("--seed", required=True, type=int)
    w.add_argument("--data", nargs="*", default=[])
    w.add_argument("--metric", nargs="*", default=[], help="k=v pairs")
    w.add_argument("--out", required=True, help="runs/<id>.json")
    w.add_argument("--arm", default="default", help="arm label for compare (baseline, candidate, noise)")
    w.add_argument("--id")
    w.add_argument("--status", default="ok")
    w.add_argument("--repo", help="git repo of the code (default: cwd)")
    w.add_argument("--allow-dirty", action="store_true")
    w.add_argument("--force", action="store_true", help="overwrite an existing manifest")
    w.add_argument("--abs-paths", action="store_true", help="record the absolute repo path (off: keeps manifests shareable)")
    w.set_defaults(fn=cmd_manifest_write)
    v = ms.add_parser("verify", help="hash config and data again and compare the commit; exit 1 when something moved")
    v.add_argument("manifest")
    v.add_argument("--base", help="folder relative paths resolve from (default: cwd)")
    v.add_argument("--repo")
    v.set_defaults(fn=cmd_manifest_verify)
    d = ms.add_parser("diff", help="what differs between two runs")
    d.add_argument("a")
    d.add_argument("b")
    d.set_defaults(fn=cmd_manifest_diff)

    p = sub.add_parser("run", help="run a command per seed and write a manifest each")
    p.add_argument("--arm", required=True)
    p.add_argument("--seeds", required=True, help="0-4 or 0,1,2")
    p.add_argument("--metric", required=True, nargs="+", help="metric name(s) to read from the output")
    p.add_argument("--out", required=True, help="folder for the manifests, e.g. exp/<slug>/runs")
    p.add_argument("--config")
    p.add_argument("--data", nargs="*", default=[])
    p.add_argument("--repo")
    p.add_argument("--allow-dirty", action="store_true")
    p.add_argument("--force", action="store_true")
    p.add_argument("--stop-when-settled", action="store_true",
                   help="at the fixed looks only, stop once the t-interval of the paired difference vs --baseline "
                        "excludes 0 (or lies inside +-margin). Each look uses alpha/number_of_looks (Bonferroni), "
                        "so the chance of a false stop over all looks stays at most alpha")
    p.add_argument("--baseline-dir", help="folder with the baseline arm's manifests (same seeds, already run)")
    p.add_argument("--baseline", help="baseline arm name in --baseline-dir")
    p.add_argument("--looks", default="3,5,10", help="seed counts at which to look (fixed in advance; the full "
                   "count is always the last look). Default 3,5,10")
    p.add_argument("--alpha", type=float, default=0.05, help="overall error rate, split across looks")
    p.add_argument("--margin", type=float, help="no-difference margin: stop 'equivalent' when the interval is inside it")
    p.add_argument("command", nargs=argparse.REMAINDER, help="-- CMD with {seed}")
    p.set_defaults(fn=cmd_run)

    c = sub.add_parser("compare", help="compare arms across seeds")
    c.add_argument("inputs", nargs="+", help="manifests or a runs.json list of {arm, seed, metrics}")
    c.add_argument("--metric", required=True)
    c.add_argument("--baseline", help="baseline arm name (default: first arm seen)")
    c.add_argument("--noise-arm", help="arm that reran the baseline with no change (noise floor)")
    c.add_argument("--max-sd-ratio", type=float, default=1.5,
                   help="flag variance-up when candidate sd / baseline sd reaches this (default 1.5)")
    c.add_argument("--min-effect", type=float, help="smallest gain worth acting on (default: spec.json)")
    c.add_argument("--lower-better", action="store_true")
    c.add_argument("--alpha", type=float, default=0.05)
    c.add_argument("--seed", type=int, default=0, help="seed for bootstrap and permutation")
    c.add_argument("--boot", type=int, default=2000)
    c.add_argument("--perm", type=int, default=10000)
    c.set_defaults(fn=cmd_compare)

    cv = sub.add_parser("curve", help="best-so-far score vs compute per arm, crossovers, iso-score efficiency")
    cv.add_argument("inputs", nargs="+", help="manifests or JSON lists of {arm, seed, step, <cost>, <metric>}")
    cv.add_argument("--metric", required=True)
    cv.add_argument("--cost-key", required=True, help="compute spent by each record (calls, tokens, GPU s); cumulated per seed")
    cv.add_argument("--baseline", help="the IID best-of-n arm")
    cv.add_argument("--budgets", help="comma list of budgets (default: log-spaced up to the smallest arm max)")
    cv.add_argument("--points", type=int, default=12)
    cv.add_argument("--lower-better", action="store_true")
    cv.set_defaults(fn=cmd_curve)

    b = sub.add_parser("base-check", help="is the base in a gain table scored fairly? base and new beside the base's published score")
    b.add_argument("rows", help="JSON list of {name, base, new, published, chance}")
    b.add_argument("--tol", type=float, default=0.1, help="relative gap to the published score that counts as weak")
    b.add_argument("--lower-better", help="comma list of metrics where lower is better (default: guessed from the name)")
    b.set_defaults(fn=cmd_basecheck)
    r = sub.add_parser("repro", help="claimed vs got with tolerance or a per-seed prediction interval")
    r.add_argument("claims")
    r.add_argument("got")
    r.add_argument("--tol", type=float, default=0.05, help="relative tolerance (integers must match exactly); "
                   "with per-seed lists, the floor on the interval half-width as a fraction of |seed mean|")
    r.add_argument("--level", type=float, default=0.95, help="prediction interval level for per-seed lists")
    r.add_argument("--lower-better", help="comma list of metrics where lower is better "
                   "(default: guessed from names such as mae, rmse, loss, error)")
    r.set_defaults(fn=cmd_repro)
    return ap


def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, ValueError):
        pass
    a = build().parse_args(argv)
    return a.fn(a)


if __name__ == "__main__":
    sys.exit(main())
