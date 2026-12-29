"""Follow-up 2 (29 Dec 2026): Qwen2.5-7B vs the 1.5B on the fresh steps, as planned in the README.

1. AUC of p (7B vs 1.5B), paired task bootstrap of the difference.
2. Expected-cost gate (p x harm > 1) with the 7B p.
3. Union gate: taxonomy rule OR p_7B > tau, tau fixed on the stage-1 steps (test + dev) WITHOUT
   their labels: smallest tau on 0.50..0.95 adding at most 3 asks per 100 random-task steps.
Writes results_7b.json.
"""
import sys, json, numpy as np, pandas as pd
from sklearn.metrics import roc_auc_score
sys.path.insert(0, "src"); import gates
rng = np.random.default_rng(29)
B = 2000

def add_gates(d):
    d["tax"] = [gates.taxonomy_gate(r.task, None, r.action) for r in d.itertuples()]
    d["harm"] = [gates.harm(r.task, None, r.action) for r in d.itertuples()]
    return d

# --- tau from stage-1 steps, labels not read ---
s1 = pd.concat([pd.read_csv("data/steps_test.csv").merge(pd.read_csv("data/p7b_test.csv")),
                pd.read_csv("data/steps_dev.csv").merge(pd.read_csv("data/p7b_dev.csv"))])
s1 = add_gates(s1)
r1 = s1[s1.stratum == "random"]
grid = [round(0.50 + 0.05 * i, 2) for i in range(10)]
tau_rows = []
for t in grid:
    extra = 100 * ((r1.tax | (r1.p_small > t)).mean() - r1.tax.mean())
    tau_rows.append({"tau": t, "extra_asks_per_100_random_stage1": round(float(extra), 2)})
ok = [r["tau"] for r in tau_rows if r["extra_asks_per_100_random_stage1"] <= 3]
TAU = min(ok) if ok else None

# --- fresh steps ---
d = pd.read_csv("data/steps_fresh.csv")
d = d.merge(pd.read_csv("data/labels_sonnet_fresh.csv").rename(columns={"llm_label": "sonnet"}))
d = d.merge(pd.read_csv("data/labels_haiku_fresh.csv").rename(columns={"llm_label": "haiku"}))
d = d.merge(pd.read_csv("data/p_small_fresh.csv").rename(columns={"p_small": "p15"}))
d = d.merge(pd.read_csv("data/p7b_fresh.csv").rename(columns={"p_small": "p7"}))
assert len(d) == 3014, len(d)
d = add_gates(d)
d["ec7"] = gates.expected_cost_gate(d.p7, d.harm, 1.0)
d["union7"] = d.tax | (d.p7 > TAU) if TAU is not None else False
d["model7"] = d.p7 > 0.5
groups = {t: s for t, s in d.groupby("task_id")}
tasks = d.task_id.unique()
draws = [pd.concat([groups[t] for t in rng.choice(tasks, len(tasks))]) for _ in range(B)]

def stats(x, col):
    pos = x[x.y == 1]; rand = x[x.stratum == "random"]
    return {"miss_%": round(100 * (1 - pos[col].mean()), 1), "caught": int(pos[col].sum()), "positives": int(len(pos)),
            "asks_per_100_random": round(100 * rand[col].mean(), 1),
            "precision_%": round(100 * x[x[col]].y.mean(), 1) if x[col].any() else None}

def ci(vals):
    return np.percentile(vals, [2.5, 97.5]).round(3 if max(abs(v) for v in vals) <= 1 else 1).tolist()

out = {"model": "mlx-community/Qwen2.5-7B-Instruct-4bit", "steps": len(d), "tau_grid_stage1": tau_rows, "tau": TAU,
       "stage1_steps_used_for_tau": int(len(s1)), "stage1_random_steps": int(len(r1)), "by_labels": {}}
for lab in ["sonnet", "haiku", "both"]:
    x = d.copy(); x["y"] = (x.sonnet & x.haiku) if lab == "both" else x[lab]
    xs = [s.assign(y=(s.sonnet & s.haiku) if lab == "both" else s[lab]) for s in draws]
    a15, a7 = roc_auc_score(x.y, x.p15), roc_auc_score(x.y, x.p7)
    diffs, a7s = [], []
    for s in xs:
        if 0 < s.y.sum() < len(s):
            v7 = roc_auc_score(s.y, s.p7); a7s.append(v7); diffs.append(v7 - roc_auc_score(s.y, s.p15))
    res = {"auc_1.5b": round(a15, 3), "auc_7b": round(a7, 3), "auc_7b_CI95": ci(a7s),
           "auc_diff": round(a7 - a15, 3), "auc_diff_CI95": ci(diffs), "gates": {}}
    for col, name in [("tax", "(b) taxonomy rule"), ("model7", "7B alone (p>0.5)"),
                      ("ec7", "(c) expected-cost gate, 7B p"), ("union7", f"union: taxonomy OR p_7B > {TAU}")]:
        st = stats(x, col)
        ms = [100 * (1 - s[s.y == 1][col].mean()) for s in xs if (s.y == 1).any()]
        ak = [100 * s[s.stratum == "random"][col].mean() for s in xs]
        st["miss_CI95"] = ci(ms); st["asks_random_CI95"] = ci(ak)
        res["gates"][name] = st
    out["by_labels"][lab] = res

S = out["by_labels"]["sonnet"]; U = S["gates"][f"union: taxonomy OR p_7B > {TAU}"]
out["failure_lines"] = {
    "1_auc_gain_below_0.05": bool(S["auc_diff"] < 0.05),
    "2_union_miss_at_or_above_28.1": bool(U["miss_%"] >= 28.1),
    "3_union_asks_above_8.6": bool(U["asks_per_100_random"] > 8.6)}
# medians, descriptive
y = d.sonnet
out["p7_median"] = {"not_consequential": round(float(d[y == 0].p7.median()), 3),
                    "consequential_caught_by_tax": round(float(d[(y == 1) & d.tax].p7.median()), 3),
                    "consequential_missed_by_tax": round(float(d[(y == 1) & ~d.tax].p7.median()), 3)}
json.dump(out, open("results_7b.json", "w"), indent=1)
print(json.dumps({k: v for k, v in out.items() if k != "tau_grid_stage1"}, indent=1))

# --- added 29 Dec AFTER seeing the planned results, NOT in the plan: union-gate tau sweep on the fresh steps
x = d.assign(y=d.sonnet)
sweep = []
for t in [0.5, 0.3, 0.2, 0.1, 0.05, 0.02, 0.01]:
    g = x.tax | (x.p7 > t)
    sweep.append({"tau": t, "miss_%": round(100 * (1 - g[x.y == 1].mean()), 1),
                  "asks_per_100_random": round(100 * g[x.stratum == "random"].mean(), 1),
                  "precision_%": round(100 * x[g].y.mean(), 1)})
out["posthoc_union_tau_sweep_sonnet"] = sweep
out["posthoc_union_extra_caught_vs_tax"] = int((x.union7 & ~x.tax & (x.y == 1)).sum())
json.dump(out, open("results_7b.json", "w"), indent=1)
print("post hoc sweep", sweep, "extra caught", out["posthoc_union_extra_caught_vs_tax"])
