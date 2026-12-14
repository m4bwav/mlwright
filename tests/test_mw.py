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


if __name__ == "__main__":
    unittest.main()
