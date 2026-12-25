# changed: harvestwright: 2611.08452 https://arxiv.org/abs/2611.08452 tier - 2026-12-16 (repro per-seed interval tests)
# changed: harvestwright: 2607.02134 https://arxiv.org/abs/2607.02134 tier - 2026-12-17 (repro per-claim rule tests; duplicates, null sha256, tolerance alias)
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MW = os.path.join(ROOT, "skills", "mlwright", "scripts", "mw.py")


def run(args, cwd):
    r = subprocess.run([sys.executable, MW] + args, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    return r.returncode, json.loads(r.stdout) if r.stdout.strip() else None


def git(args, cwd):
    subprocess.run(["git"] + args, cwd=cwd, check=True, capture_output=True)


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as f:
        f.write(text)


def rj(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class BaseCheck(unittest.TestCase):
    def go(self, rows, *more):
        d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, d, True)
        write(os.path.join(d, "r.json"), json.dumps(rows))
        return run(["base-check", "r.json", *more], d)

    def codes(self, o):
        return {f["code"]: f.get("names") for f in o["findings"]}

    def test_a_win_over_a_badly_scored_base_does_not_hold(self):
        code, o = self.go([{"name": "mmmu", "base": 40.4, "new": 60.7, "published": 77.6},
                           {"name": "gpqa", "base": 0, "new": 20.2, "published": 11.9},
                           {"name": "bbh", "base": 48.9, "new": 67.4}])
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(o), {"base-at-floor": ["gpqa"], "win-below-published": ["mmmu"],
                                         "weak-base": ["mmmu", "gpqa"], "no-published": ["bbh"]})
        self.assertEqual((o["wins"], o["wins_that_hold"], o["compared"]), (2, 1, 2))

    def test_a_negative_base_is_no_floor_unless_chance_says_so(self):
        row = {"name": "reward", "base": -5, "new": 2, "published": -5}
        self.assertEqual(self.go([row])[1]["findings"], [])
        self.assertIn("base-at-floor", self.codes(self.go([dict(row, chance=0)])[1]))

    def test_a_fair_base_passes(self):
        code, o = self.go({"rows": [{"name": "acc", "base": 71.0, "new": 74.0, "published": 72.0, "chance": 25}]})
        self.assertEqual((code, o["ok"], o["findings"]), (0, True, []))

    def test_no_gain_is_no_win(self):
        code, o = self.go([{"name": "acc", "base": 71.0, "new": 70.0, "published": 72.0}])
        self.assertEqual((code, o["wins"], o["wins_that_hold"]), (0, 0, 0))

    def test_lower_is_better(self):
        code, o = self.go([{"name": "wer", "base": 0.20, "new": 0.10, "published": 0.05}])
        self.assertEqual(code, 1)
        self.assertEqual(self.codes(o), {"win-below-published": ["wer"], "weak-base": ["wer"]})
        self.assertEqual(self.go([{"name": "cost", "base": 5, "new": 3, "published": 5}], "--lower-better", "cost")[0], 0)

    def test_bad_rows_are_refused(self):
        for rows in ([], {}, [3], [{"name": "a", "base": None, "new": 1}], [{"name": "a", "base": 1, "new": "2"}],
                     [{"name": "a", "base": 1, "new": float("nan")}],
                     [{"name": "a", "base": 1, "new": 2}, {"name": "a", "base": 1, "new": 2}]):
            code, o = self.go(rows)
            self.assertEqual((code, o["findings"][0]["code"]), (2, "bad-input"), rows)
        self.assertEqual(self.go([{"name": "a", "base": 1, "new": 2}], "--tol", "nan")[0], 2)


class EveryCommandHasAHelpLine(unittest.TestCase):
    def test_help_explains_each_command(self):
        import re
        import subprocess
        for group in ([], ["manifest"]):
            if group is None:
                continue
            r = subprocess.run([sys.executable, "-X", "utf8", MW, *group, "--help"], capture_output=True, text=True, encoding="utf-8")
            part = r.stdout.split("positional arguments:", 1)[1]
            names = re.sub(r"\s", "", re.search(r"\{([^}]*)\}", part).group(1)).split(",")
            self.assertGreater(len(names), 2)
            for name in names:
                self.assertRegex(part, r"(?m)^    %s(?: \([^)]*\))?(?:  +\S| *\n {10,}\S)" % re.escape(name), name)


class Base(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        git(["init", "-q"], self.d)
        git(["config", "user.email", "t@example.com"], self.d)
        git(["config", "user.name", "t"], self.d)
        write(os.path.join(self.d, "config.json"), '{"lr": 0.1}\n')
        write(os.path.join(self.d, "train.csv"), "a,b\n1,2\n")
        git(["add", "."], self.d)
        git(["commit", "-qm", "init"], self.d)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def manifest(self, out, seed=1, extra=()):
        return run(["manifest", "write", "--cmd", "python train.py", "--config", "config.json", "--seed", str(seed),
                    "--data", "train.csv", "--metric", "auc=0.81", "--out", out] + list(extra), self.d)


class Spec(Base):
    def test_new_lock_and_change(self):
        code, o = run(["new", "exp", "--question", "does lr 0.05 beat 0.1?"], self.d)
        self.assertEqual(code, 0)
        code, o = run(["lock", "exp"], self.d)
        self.assertEqual(code, 2)
        self.assertEqual(o["findings"][0]["code"], "spec-incomplete")
        p = os.path.join(self.d, "exp", "spec.json")
        s = rj(p)
        s.update(hypothesis="h", baseline="lr 0.1", changed_variable="lr", controls=["seed set"],
                 metrics=["auc"], min_effect=0.01)
        s["holdout"]["path"] = "holdout.csv"
        write(p, json.dumps(s))
        code, o = run(["lock", "exp"], self.d)
        self.assertEqual(code, 0, o)
        code, o = self.manifest("exp/runs/r1.json")
        self.assertEqual(code, 0, o)
        self.assertEqual(o["findings"], [])
        s = rj(p)
        s["changed_variable"] = "batch size"
        write(p, json.dumps(s))
        code, o = run(["manifest", "verify", "exp/runs/r1.json"], self.d)
        self.assertIn("spec-changed", [f["code"] for f in o["findings"]])


class Manifest(Base):
    def test_write_fields(self):
        code, o = self.manifest("runs/r1.json")
        self.assertEqual(code, 0, o)
        m = rj(os.path.join(self.d, "runs", "r1.json"))
        self.assertEqual(len(m["git"]["commit"]), 40)
        self.assertFalse(m["git"]["dirty"])
        self.assertEqual(len(m["config"]["sha256"]), 64)
        self.assertEqual(len(m["data"][0]["sha256"]), 64)
        self.assertEqual(m["seed"], 1)
        self.assertEqual(m["metrics"], {"auc": 0.81})
        for k in ("python", "platform"):
            self.assertIn(k, m["env"])
        self.assertIn("timestamp", m)
        self.assertEqual(m["status"], "ok")

    def test_dirty_refused_then_marked(self):
        write(os.path.join(self.d, "config.json"), '{"lr": 0.2}\n')
        code, o = self.manifest("runs/r1.json")
        self.assertEqual(code, 2)
        self.assertEqual(o["findings"][0]["code"], "dirty-tree")
        code, o = self.manifest("runs/r1.json", extra=["--allow-dirty"])
        self.assertEqual(code, 0)
        self.assertTrue(rj(os.path.join(self.d, "runs", "r1.json"))["git"]["dirty"])

    def test_verify_clean_then_drift(self):
        self.manifest("runs/r1.json")
        code, o = run(["manifest", "verify", "runs/r1.json"], self.d)
        self.assertEqual(code, 0, o)
        write(os.path.join(self.d, "train.csv"), "a,b\n1,3\n")
        code, o = run(["manifest", "verify", "runs/r1.json"], self.d)
        self.assertEqual(code, 1)
        codes = [f["code"] for f in o["findings"]]
        self.assertIn("data-changed", codes)
        self.assertTrue(all("hint" in f for f in o["findings"]))

    def test_verify_commit_moved(self):
        self.manifest("runs/r1.json")
        write(os.path.join(self.d, "x.py"), "pass\n")
        git(["add", "x.py"], self.d)
        git(["commit", "-qm", "more"], self.d)
        code, o = run(["manifest", "verify", "runs/r1.json"], self.d)
        self.assertEqual(code, 1)
        self.assertIn("commit-changed", [f["code"] for f in o["findings"]])

    def test_diff(self):
        self.manifest("runs/r1.json", seed=1)
        self.manifest("runs/r2.json", seed=2)
        code, o = run(["manifest", "diff", "runs/r1.json", "runs/r2.json"], self.d)
        keys = [x["key"] for x in o["differences"]]
        self.assertIn("seed", keys)
        self.assertNotIn("config.sha256", keys)

    def test_existing_id_refused(self):
        self.manifest("runs/r1.json")
        code, o = self.manifest("runs/r1.json")
        self.assertEqual(code, 2)


def runs_file(d, rows):
    p = os.path.join(d, "runs.json")
    write(p, json.dumps(rows))
    return p


class Compare(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def rows(self, arm, vals):
        return [{"arm": arm, "seed": i, "metrics": {"auc": v}} for i, v in enumerate(vals)]

    def test_refuses_two_seeds(self):
        p = runs_file(self.d, self.rows("base", [0.8, 0.81]) + self.rows("cand", [0.9, 0.91]))
        code, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertEqual(code, 2)
        self.assertEqual(o["findings"][0]["code"], "too-few-seeds")
        self.assertIn("seeds", o["findings"][0]["hint"])

    def test_variance_up_on_map_fixture(self):
        fx = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "runs_map.json")
        code, o = run(["compare", fx, "--metric", "pass", "--min-effect", "1"], self.d)
        self.assertEqual(code, 0)
        # sd ratio 3.0 at 3 seeds per arm: F(2,2) p = 0.10, not significant, so no flag
        self.assertNotIn("variance-up", [x["code"] for x in o["findings"]])
        self.assertEqual(o["arms"]["cand"]["spread"], 8.26)

    def test_variance_up_when_f_test_significant(self):
        p = runs_file(self.d, self.rows("base", [0.80, 0.81, 0.80, 0.81, 0.805])
                      + self.rows("cand", [0.70, 0.90, 0.75, 0.88, 0.80]))
        _, o = run(["compare", p, "--metric", "auc"], self.d)
        f = [x for x in o["findings"] if x["code"] == "variance-up"]
        self.assertEqual(len(f), 1)
        self.assertLess(f[0]["f_p"], 0.05)

    def test_no_variance_up_on_equal_sd(self):
        p = runs_file(self.d, self.rows("base", [0.80, 0.81, 0.82]) + self.rows("cand", [0.90, 0.91, 0.92]))
        _, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertNotIn("variance-up", [x["code"] for x in o["findings"]])

    def test_one_order(self):
        rows = self.rows("base", [0.80, 0.81, 0.82]) + self.rows("cand", [0.80, 0.81, 0.82])
        for i, r in enumerate(rows):
            r["order"] = ("o%d" % i) if r["arm"] == "base" else "fixed"
        p = runs_file(self.d, rows)
        _, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertIn("one-order", [x["code"] for x in o["findings"]])
        for r in rows:
            r["order"] = "o%d" % r["seed"]
        p = runs_file(self.d, rows)
        _, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertNotIn("one-order", [x["code"] for x in o["findings"]])

    def test_adopt_clear_gain(self):
        b = [0.80, 0.81, 0.79, 0.80, 0.82, 0.81]
        c = [x + 0.05 + 0.002 * i for i, x in enumerate(b)]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c))
        code, o = run(["compare", p, "--metric", "auc", "--min-effect", "0.01"], self.d)
        self.assertEqual(code, 0, o)
        self.assertEqual(o["verdict"], "adopt")
        self.assertIn("paired", o["test"]["kind"])
        self.assertLess(o["test"]["p"], 0.05)
        self.assertEqual(o["arms"]["base"]["n"], 6)
        self.assertEqual(len(o["delta_ci95"]), 2)

    def test_noise_floor_gate(self):
        b = [0.80, 0.81, 0.79, 0.80, 0.82, 0.81]
        c = [x + 0.01 for x in b]
        n = [x + 0.02 for x in b]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c) + self.rows("rerun", n))
        code, o = run(["compare", p, "--metric", "auc", "--baseline", "base", "--noise-arm", "rerun"], self.d)
        self.assertEqual(o["verdict"], "inconclusive")
        self.assertAlmostEqual(o["noise_floor"], 0.02, places=6)

    def test_worse_is_skip(self):
        b = [0.80, 0.81, 0.79, 0.80, 0.82, 0.81]
        c = [x - 0.05 for x in b]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c))
        code, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertEqual(o["verdict"], "skip")

    def test_lower_better(self):
        b = [0.30, 0.31, 0.29, 0.30, 0.32, 0.31]
        c = [x - 0.05 for x in b]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c))
        code, o = run(["compare", p, "--metric", "auc", "--lower-better"], self.d)
        self.assertEqual(o["verdict"], "adopt")

    def test_partly_and_seeded(self):
        b = [0.80, 0.81, 0.79, 0.80, 0.82, 0.81]
        c = [x + d for x, d in zip(b, [0.012, 0.004, 0.02, 0.008, 0.015, 0.01])]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c))
        _, o1 = run(["compare", p, "--metric", "auc", "--min-effect", "0.01"], self.d)
        _, o2 = run(["compare", p, "--metric", "auc", "--min-effect", "0.01"], self.d)
        self.assertEqual(o1, o2)
        self.assertEqual(o1["verdict"], "adopt-partly")

    def test_five_seeds_all_win_adopts(self):
        # M2 prove run: 5 pairs, all one sign -> p=0.0625 is the floor; must not read as "no gain"
        b = [0.869, 0.862, 0.854, 0.877, 0.869]
        c = [0.900, 0.892, 0.885, 0.908, 0.900]
        p = runs_file(self.d, self.rows("base", b) + self.rows("cand", c))
        code, o = run(["compare", p, "--metric", "auc", "--baseline", "base"], self.d)
        self.assertEqual(o["verdict"], "adopt", o)

    def test_three_seeds_inconclusive(self):
        p = runs_file(self.d, self.rows("base", [0.8, 0.82, 0.79]) + self.rows("cand", [0.81, 0.80, 0.83]))
        code, o = run(["compare", p, "--metric", "auc"], self.d)
        self.assertEqual(o["verdict"], "inconclusive")


class Repro(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_table(self):
        claims = runs_file(self.d, {"claims": [{"name": "acc", "value": 0.90}, {"name": "f1", "value": 0.80},
                                              {"name": "params", "value": 1000}, {"name": "bleu", "value": 30.0}]})
        got = os.path.join(self.d, "got.json")
        write(got, json.dumps({"acc": 0.88, "f1": 0.70, "params": 1001}))
        code, o = run(["repro", claims, got, "--tol", "0.05"], self.d)
        self.assertEqual(code, 1)
        r = {x["name"]: x["pass"] for x in o["rows"]}
        self.assertEqual(r, {"acc": True, "f1": False, "params": False, "bleu": False})
        self.assertEqual(o["missing"], ["bleu"])
        self.assertIn("no-deviations", [f["code"] for f in o["findings"]])

    def test_pass(self):
        claims = os.path.join(self.d, "c.json")
        write(claims, json.dumps({"acc": 0.9}))
        got = os.path.join(self.d, "g.json")
        write(got, json.dumps({"metrics": {"acc": 0.9}, "deviations": ["2 epochs fewer"]}))
        code, o = run(["repro", claims, got], self.d)
        self.assertEqual(code, 0)
        self.assertEqual(o["deviations"], ["2 epochs fewer"])

    def test_empty_claims_refused(self):
        got = os.path.join(self.d, "g.json")
        write(got, json.dumps({"acc": 0.9, "deviations": ["none"]}))
        for body in ({"paper": "x", "table": [{"metric": "acc", "score": 0.9}]}, {"claims": []}, {}):
            claims = os.path.join(self.d, "c.json")
            write(claims, json.dumps(body))
            code, o = run(["repro", claims, got], self.d)
            self.assertEqual(code, 2)
            self.assertFalse(o["ok"])
            self.assertEqual(o["findings"][0]["code"], "no-claims")
            self.assertTrue(o["findings"][0]["hint"])

    def test_unparseable_claims_refused(self):
        claims = os.path.join(self.d, "c.json")
        write(claims, "{not json")
        got = os.path.join(self.d, "g.json")
        write(got, json.dumps({"acc": 0.9}))
        code, o = run(["repro", claims, got], self.d)
        self.assertEqual(code, 2)
        self.assertFalse(o["ok"])


class ReproSeeds(unittest.TestCase):
    """repro with per-seed lists: Student-t prediction interval (arXiv:2611.08452)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _repro(self, claims, got, *extra):
        c = os.path.join(self.d, "c.json")
        g = os.path.join(self.d, "g.json")
        write(c, json.dumps(claims))
        write(g, json.dumps(got))
        return run(["repro", c, g] + list(extra), self.d)

    def test_reader_rows_flip(self):
        code, o = self._repro({"acc": 0.800, "ret": 100.0},
                              {"metrics": {"acc": [0.771, 0.770, 0.769, 0.771, 0.770], "ret": [70, 110, 85, 105, 90]},
                               "deviations": ["none"]}, "--tol", "0.01")
        r = {x["name"]: x for x in o["rows"]}
        self.assertFalse(r["acc"]["pass"])
        self.assertIn("overclaim", r["acc"]["note"])
        self.assertTrue(r["ret"]["pass"])
        self.assertEqual(r["ret"]["n"], 5)
        self.assertAlmostEqual(r["ret"]["got"], 92.0)
        self.assertEqual(code, 1)

    def test_scalar_unchanged(self):
        code, o = self._repro({"acc": 0.800, "ret": 100.0},
                              {"metrics": {"acc": 0.7702, "ret": 92.0}, "deviations": ["none"]}, "--tol", "0.01")
        self.assertEqual([x["pass"] for x in o["rows"]], [False, False])
        self.assertNotIn("interval", o["rows"][0])

    def test_one_seed_falls_back(self):
        code, o = self._repro({"acc": 0.9}, {"acc": [0.89], "deviations": ["none"]})
        self.assertEqual(code, 0)
        self.assertEqual(o["rows"][0]["note"], "relative to claimed")

    def test_lower_better_mae(self):
        got = {"metrics": {"mae": [44.2953, 42.0163, 44.8082, 44.2065, 43.6146]}, "deviations": ["none"]}
        code, o = self._repro({"mae": 40.0}, got, "--tol", "0.01")
        row = o["rows"][0]
        self.assertEqual(row["direction"], "lower-better")
        self.assertFalse(row["pass"])
        self.assertIn("overclaim", row["note"])
        code, o = self._repro({"mae": 48.0}, got, "--tol", "0.01")
        self.assertIn("seeds beat", o["rows"][0]["note"])
        code, o = self._repro({"mae": 48.0}, got, "--tol", "0.01", "--lower-better", "")
        self.assertEqual(o["rows"][0]["direction"], "higher-better")

    def test_tol_floor(self):
        code, o = self._repro({"acc": 0.9}, {"acc": [0.9, 0.9, 0.9], "deviations": ["none"]}, "--tol", "0.05")
        self.assertTrue(o["rows"][0]["floored_by_tol"])
        self.assertTrue(o["rows"][0]["pass"])

    def test_nan_and_empty_seed_lists(self):
        # found by the harvest's independent check of 2611.08452
        code, o = self._repro({"acc": 0.5}, {"acc": [0.5, float("nan"), 0.51], "deviations": ["none"]})
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn("non-finite", o["rows"][0]["note"])
        code, o = self._repro({"acc": 0.5}, {"acc": [], "deviations": ["none"]})
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn(o["rows"][0]["note"], ("not measured", "per-seed list is empty"))

    def test_floor_is_symmetric(self):
        got = {"acc": [0.5, 0.5], "deviations": ["none"]}
        _, hi = self._repro({"acc": 0.505}, got, "--tol", "0.01")
        _, lo = self._repro({"acc": 0.495}, got, "--tol", "0.01")
        self.assertEqual(hi["rows"][0]["pass"], lo["rows"][0]["pass"])

    def test_structured_deviation_without_why(self):
        code, o = self._repro({"acc": 0.9}, {"acc": [0.9, 0.91], "deviations": [
            {"what": "fewer epochs", "affects": "acc", "kind": "execution"},
            {"what": "fp16", "why": "memory", "affects": "acc", "kind": "convenience"}]})
        f = [x for x in o["findings"] if x["code"] == "deviation-no-why"]
        self.assertEqual(f[0]["names"], ["fewer epochs"])


class RunVerb(unittest.TestCase):
    """mw.py run: one call runs every seed and writes a manifest each, in or out of git."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        write(os.path.join(self.d, "fit.py"),
              "import sys, json\nf, s = sys.argv[1], int(sys.argv[2])\n"
              "print('noise line')\nprint(json.dumps({'rmse': 3.0 - (0.1 if f == 'plus' else 0) + s * 0.01}))\n")

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def arm(self, name, extra=()):
        return run(["run", "--arm", name, "--seeds", "0-3", "--metric", "rmse", "--out", "exp/runs"] + list(extra)
                   + ["--", sys.executable, "fit.py", name, "{seed}"], self.d)

    def test_run_writes_manifests_outside_git_then_compare(self):
        code, o = self.arm("base")
        self.assertEqual(code, 0, o)
        self.assertEqual(o["n"], 4)
        self.assertIn("no-git", [f["code"] for f in o["findings"]])
        m = rj(os.path.join(self.d, "exp", "runs", "base-s2.json"))
        self.assertAlmostEqual(m["metrics"]["rmse"], 3.02)
        self.assertIsNone(m["config"])
        self.assertEqual([c["path"] for c in m["code"]], ["fit.py"])
        self.assertEqual(self.arm("plus")[0], 0)
        runs = [os.path.join("exp", "runs", f) for f in sorted(os.listdir(os.path.join(self.d, "exp", "runs")))]
        code, o = run(["compare"] + runs + ["--metric", "rmse", "--baseline", "base", "--lower-better"], self.d)
        self.assertEqual(code, 0, o)
        self.assertNotIn("no-manifest", [f["code"] for f in o["findings"]])

    def test_run_refuses_without_seed_slot_and_missing_metric(self):
        code, o = run(["run", "--arm", "a", "--seeds", "0-2", "--metric", "rmse", "--out", "r", "--",
                       sys.executable, "fit.py", "a", "1"], self.d)
        self.assertEqual((code, o["findings"][0]["code"]), (2, "no-seed-slot"))
        code, o = run(["run", "--arm", "a", "--seeds", "0,1", "--metric", "auc", "--out", "r", "--",
                       sys.executable, "fit.py", "a", "{seed}"], self.d)
        self.assertEqual((code, o["findings"][0]["code"]), (2, "no-metric"))

    def test_compare_flags_runs_json_without_manifests(self):
        recs = [{"arm": a, "seed": s, "metrics": {"auc": 0.8 + (0.01 if a == "b" else 0) + s / 1000}}
                for a in "ab" for s in range(3)]
        write(os.path.join(self.d, "runs.json"), json.dumps(recs))
        code, o = run(["compare", "runs.json", "--metric", "auc", "--baseline", "a"], self.d)
        self.assertIn("no-manifest", [f["code"] for f in o["findings"]])


NOISE = [0.03, -0.02, 0.01, -0.04, 0.02, -0.01, 0.04, -0.03, 0.0, 0.02]


class SettleOneSeed(unittest.TestCase):
    """A single seed gives no t-interval: settle_check must not divide by zero (independent check 2026-12-16)."""

    def test_one_diff(self):
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "mlwright", "scripts"))
        import mw
        self.assertEqual(mw.settle_check([0.5], 0.05)[0], None)


class StopWhenSettled(unittest.TestCase):
    """run --stop-when-settled (arXiv:2611.31027): fixed looks, alpha split over looks."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        write(os.path.join(self.d, "fit.py"),
              "import sys\nf, s = sys.argv[1], int(sys.argv[2])\nN = %r\n"
              "v = 3.0 + (-1.0 if f == 'far' else 0) + (N[s] if f != 'base' else 0)\n"
              "print('rmse=%%r' %% v)\n" % NOISE)
        self.assertEqual(self.arm("base", "base")[0], 0)

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def arm(self, name, out, extra=()):
        return run(["run", "--arm", name, "--seeds", "0-9", "--metric", "rmse", "--out", out] + list(extra)
                   + ["--", sys.executable, "fit.py", name, "{seed}"], self.d)

    def settle(self, name, extra=()):
        return self.arm(name, "cand", ["--stop-when-settled", "--baseline-dir", "base", "--baseline", "base"]
                        + list(extra))

    def test_clear_difference_stops_at_first_look(self):
        code, o = self.settle("far")
        self.assertEqual(code, 0, o)
        self.assertEqual(o["n"], 3)
        self.assertEqual(o["settle"]["decision"], "differs")
        self.assertAlmostEqual(o["settle"]["alpha_per_look"], 0.05 / 3)
        self.assertIn("stopped-early", [f["code"] for f in o["findings"]])
        self.assertEqual(rj(os.path.join(self.d, "cand", "far-s2.json"))["settled"]["after_runs"], 3)

    def test_no_difference_runs_all_seeds(self):
        code, o = self.settle("same")
        self.assertEqual(code, 0, o)
        self.assertEqual(o["n"], 10)
        self.assertIsNone(o["settle"]["decision"])
        self.assertEqual([h["n"] for h in o["settle"]["history"]], [3, 5, 10])

    def test_margin_stops_equivalent(self):
        code, o = self.settle("same", ["--margin", "0.5"])
        self.assertEqual((o["n"], o["settle"]["decision"]), (3, "equivalent"))

    def test_needs_baseline(self):
        code, o = self.arm("far", "cand", ["--stop-when-settled"])
        self.assertEqual(code, 2)
        self.assertEqual(o["findings"][0]["code"], "settle-args")

    def test_t_quantile(self):
        sys.path.insert(0, os.path.dirname(MW))
        import mw
        self.assertAlmostEqual(mw.t_ppf(0.975, 4), 2.7764, places=3)
        self.assertAlmostEqual(mw.t_ppf(0.975, 1000), 1.9623, places=3)


class Curve(unittest.TestCase):
    """curve (arXiv:2612.15488): IID leads at small budgets, the loop after; report the crossover."""

    def setUp(self):
        self.d = tempfile.mkdtemp()
        recs = []
        for s in range(3):
            for t in range(30):
                recs.append({"arm": "iid", "seed": s, "step": t, "calls": 1, "score": 1.0 + 0.02 * t + 0.01 * s})
                recs.append({"arm": "loop", "seed": s, "step": t, "calls": 1, "score": min(0.15 * t, 3.0)})
        write(os.path.join(self.d, "recs.json"), json.dumps(recs))

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def test_crossover_and_efficiency(self):
        code, o = run(["curve", "recs.json", "--metric", "score", "--cost-key", "calls", "--baseline", "iid",
                       "--budgets", ",".join(str(b) for b in range(1, 31))], self.d)
        self.assertEqual(code, 0, o)
        self.assertEqual(o["curve"][7]["leader"], "iid")
        self.assertEqual(o["leader_at_max_budget"], "loop")
        lo, hi = o["crossovers"][0]["between"]
        self.assertTrue(8 <= lo and hi <= 16, o["crossovers"])
        self.assertIn("leader-flips", [f["code"] for f in o["findings"]])
        top = o["efficiency"][-1]["efficiency_vs_baseline"]["loop"]
        self.assertGreater(top["ratio"], 1)
        self.assertTrue(top["lower_bound"])

    def test_default_budgets_and_missing_baseline(self):
        code, o = run(["curve", "recs.json", "--metric", "score", "--cost-key", "calls"], self.d)
        self.assertEqual(code, 0, o)
        self.assertEqual(len(o["curve"]), 12)
        self.assertIn("no-iid-baseline", [f["code"] for f in o["findings"]])

    def test_one_arm_refused(self):
        write(os.path.join(self.d, "one.json"), json.dumps([{"arm": "a", "seed": 0, "calls": 1, "score": 1}]))
        code, o = run(["curve", "one.json", "--metric", "score", "--cost-key", "calls"], self.d)
        self.assertEqual(code, 2)


class ReproClaimRules(unittest.TestCase):
    """repro per-claim tol, kind, rule, where and run hashes (arXiv:2607.02134)."""

    def setUp(self):
        self.d = tempfile.mkdtemp()

    def tearDown(self):
        shutil.rmtree(self.d, ignore_errors=True)

    def _repro(self, claims, got, *extra):
        c = os.path.join(self.d, "c.json")
        g = os.path.join(self.d, "g.json")
        write(c, json.dumps({"claims": claims}))
        write(g, json.dumps(dict(got, deviations=["none"])))
        return run(["repro", c, g] + list(extra), self.d)

    def codes(self, o):
        return [f["code"] for f in o["findings"]]

    def test_per_claim_tol_overrides_global(self):
        code, o = self._repro([{"name": "err", "value": 0.01, "tol": 0.5, "where": "Table 1"},
                               {"name": "coef", "value": -0.1, "tol": 0.02}],
                              {"err": 0.014, "coef": -0.103}, "--tol", "0.05")
        r = {x["name"]: x for x in o["rows"]}
        self.assertTrue(r["err"]["pass"])
        self.assertEqual(r["err"]["tol_used"], 0.5)
        self.assertEqual(r["err"]["where"], "Table 1")
        self.assertFalse(r["coef"]["pass"])
        self.assertEqual(code, 1)

    def test_tol_zero_is_exact(self):
        code, o = self._repro([{"name": "a", "value": 0.5, "tol": 0}, {"name": "b", "value": 0.5, "tol": 0}],
                              {"a": 0.5, "b": 0.5001})
        r = {x["name"]: x["pass"] for x in o["rows"]}
        self.assertEqual(r, {"a": True, "b": False})

    def test_bad_tol_fails_row(self):
        for bad in (-0.1, "0.1"):
            code, o = self._repro([{"name": "a", "value": 1.0, "tol": bad}], {"a": 1.0})
            self.assertFalse(o["rows"][0]["pass"])
            self.assertIn("bad-tol", self.codes(o))
        c = os.path.join(self.d, "nan.json")
        write(c, '{"claims": [{"name": "a", "value": 1.0, "tol": NaN}]}')
        g = os.path.join(self.d, "g2.json")
        write(g, json.dumps({"a": 1.0, "deviations": ["none"]}))
        code, o = run(["repro", c, g], self.d)
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn("bad-tol", self.codes(o))
        code, o = run(["repro", c, g, "--tol", "-1"], self.d)
        self.assertEqual(code, 2)

    def test_structural_needs_rule_and_evidence(self):
        code, o = self._repro([{"name": "s", "kind": "structural", "rule": "3 nonzero terms"},
                               {"name": "n", "kind": "structural", "rule": "ordering holds"},
                               {"name": "r", "kind": "distributional"},
                               {"name": "k", "kind": "visual", "value": 1}],
                              {"s": {"pass": True, "evidence": "x, y, xz nonzero"}, "n": 1,
                               "r": {"pass": True, "evidence": "KS 0.05"}, "k": 1})
        r = {x["name"]: x["pass"] for x in o["rows"]}
        self.assertEqual(r, {"s": True, "n": False, "r": False, "k": False})
        for c in ("evidence-missing", "rule-missing", "bad-kind"):
            self.assertIn(c, self.codes(o))

    def test_unknown_key_warns(self):
        code, o = self._repro([{"name": "a", "value": 1.0, "tolrance": 0.5}], {"a": 1.0})
        self.assertEqual(code, 0)
        f = [x for x in o["findings"] if x["code"] == "unknown-claim-key"][0]
        self.assertEqual(f["level"], "warn")
        self.assertEqual(f["names"], [{"name": "a", "keys": ["tolrance"]}])
        self.assertIn("--tol 0.05", f["hint"])

    def test_tolerance_alias(self):
        code, o = self._repro([{"name": "a", "value": 1.0, "tolerance": 0.5}], {"a": 1.3})
        self.assertTrue(o["rows"][0]["pass"])
        self.assertEqual(o["rows"][0]["tol_used"], 0.5)
        self.assertIn("tol-alias", self.codes(o))
        self.assertNotIn("unknown-claim-key", self.codes(o))

    def test_duplicate_claim_fails_both(self):
        code, o = self._repro([{"name": "a", "value": 1.0}, {"name": "a", "value": 2.0}], {"a": 1.0})
        self.assertEqual(code, 1)
        self.assertEqual([(r["name"], r["pass"]) for r in o["rows"]], [("a", False), ("a", False)])
        self.assertIn("duplicate-claim", self.codes(o))

    def test_run_null_sha_refused(self):
        write(os.path.join(self.d, "run.json"), "{}")
        code, o = self._repro([{"name": "a", "value": 1.0}],
                              {"a": {"value": 1.0, "run": {"path": "run.json", "sha256": None}}})
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn("run-bad", self.codes(o))

    def test_run_hash(self):
        rf = os.path.join(self.d, "run.json")
        write(rf, json.dumps({"metric": 0.9}))
        h = subprocess.run([sys.executable, "-c", "import hashlib,sys;print(hashlib.sha256(open(sys.argv[1],'rb')"
                            ".read()).hexdigest())", rf], capture_output=True, text=True).stdout.strip()
        claims = [{"name": "acc", "value": 0.9}]
        code, o = self._repro(claims, {"acc": {"value": 0.9, "run": {"path": "run.json", "sha256": h[:12]}}})
        self.assertEqual(code, 0)
        code, o = self._repro(claims, {"acc": {"value": 0.9, "run": "run.json"}})
        self.assertEqual(code, 0)
        write(rf, json.dumps({"metric": 0.91}))
        code, o = self._repro(claims, {"acc": {"value": 0.9, "run": {"path": "run.json", "sha256": h}}})
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn("run-hash-changed", self.codes(o))
        code, o = self._repro(claims, {"acc": {"value": 0.9, "run": "gone.json"}})
        self.assertFalse(o["rows"][0]["pass"])
        self.assertIn("run-missing", self.codes(o))

    def test_empty_claim_list(self):
        code, o = self._repro([], {"a": 1.0})
        self.assertEqual(code, 2)
        self.assertEqual(o["findings"][0]["code"], "no-claims")


if __name__ == "__main__":
    unittest.main()
