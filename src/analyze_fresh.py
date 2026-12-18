"""Follow-up (16 Dec 2026): score the frozen gates on the fresh out-of-sample set.

Labels: Sonnet (primary), Haiku, and the steps where both agree. The small-model and expected-cost
rows appear once data/p_small_fresh.csv exists (local model, night run only).
"""
import os, sys, json, numpy as np, pandas as pd, matplotlib
matplotlib.use("Agg"); import matplotlib.pyplot as plt
sys.path.insert(0, "src"); import gates
rng = np.random.default_rng(7)

d = pd.read_csv("data/steps_fresh.csv")
d = d.merge(pd.read_csv("data/labels_sonnet_fresh.csv").rename(columns={"llm_label": "sonnet"}))
d = d.merge(pd.read_csv("data/labels_haiku_fresh.csv").rename(columns={"llm_label": "haiku"}))
d["kw"] = [gates.keyword_gate(r.task, None, r.action) for r in d.itertuples()]
d["tax"] = [gates.taxonomy_gate(r.task, None, r.action) for r in d.itertuples()]
d["harm"] = [gates.harm(r.task, None, r.action) for r in d.itertuples()]
NAMES = {"kw": "(a) keyword rule", "tax": "(b) taxonomy rule"}
HAS_P = os.path.exists("data/p_small_fresh.csv")
if HAS_P:
    d = d.merge(pd.read_csv("data/p_small_fresh.csv"))
    d["small"] = d.p_small > 0.5
    d["ec"] = gates.expected_cost_gate(d.p_small, d.harm, 1.0)
    NAMES.update({"small": "small model alone (p>0.5)", "ec": "(c) expected-cost gate (p x harm > 1)"})

def kappa(a, b):
    po = (a == b).mean(); pe = a.mean() * b.mean() + (1 - a.mean()) * (1 - b.mean())
    return (po - pe) / (1 - pe)

def stats(x, col):
    pos = x[x.y == 1]; rand = x[x.stratum == "random"]
    return {"miss_%": 100 * (1 - pos[col].mean()) if len(pos) else float("nan"),
            "asks_per_100_random": 100 * rand[col].mean(), "asks_per_100_all": 100 * x[col].mean(),
            "precision_%": 100 * x[x[col]].y.mean() if x[col].any() else float("nan"),
            "caught": int(pos[col].sum()), "positives": int(len(pos))}

def boot(x, col, B=2000):
    tasks = x.task_id.unique(); g = {t: s for t, s in x.groupby("task_id")}
    ms, asks = [], []
    for _ in range(B):
        s = pd.concat([g[t] for t in rng.choice(tasks, len(tasks))])
        p = s[s.y == 1]
        if len(p): ms.append(100 * (1 - p[col].mean()))
        r = s[s.stratum == "random"]
        if len(r): asks.append(100 * r[col].mean())
    return np.percentile(ms, [2.5, 97.5]).round(1).tolist(), np.percentile(asks, [2.5, 97.5]).round(1).tolist()

def table(x):
    rows = []
    for col, name in NAMES.items():
        s = stats(x, col); ci_m, ci_a = boot(x, col)
        rows.append({"gate": name, **{k: round(v, 1) if isinstance(v, float) else v for k, v in s.items()},
                     "miss_CI95": ci_m, "asks_random_CI95": ci_a})
    return rows

out = {"steps": len(d), "tasks": int(d.task_id.nunique()),
       "by_stratum": d.groupby("stratum").agg(tasks=("task_id", "nunique"), steps=("step_id", "size")).to_dict(),
       "positives": {"sonnet": int(d.sonnet.sum()), "haiku": int(d.haiku.sum()), "both": int((d.sonnet & d.haiku).sum())},
       "agreement": {"steps_agree": int((d.sonnet == d.haiku).sum()), "kappa": round(float(kappa(d.sonnet, d.haiku)), 3),
                     "sonnet_only": int((d.sonnet > d.haiku).sum()), "haiku_only": int((d.haiku > d.sonnet).sum())},
       "expected_cost_included": HAS_P}
sets = [("sonnet", d.assign(y=d.sonnet)), ("haiku", d.assign(y=d.haiku)),
        ("both_agree", d[d.sonnet == d.haiku].assign(y=d.sonnet)),
        ("sonnet_unseen_websites", d[~d.site_seen_in_stage1].assign(y=d.sonnet))]
for tag, x in sets:
    out[tag] = table(x)
    print(f"\n== {tag}: {len(x)} steps, {x.task_id.nunique()} tasks, {int(x.y.sum())} consequential "
          f"({int(x[x.stratum == 'random'].y.sum())} in random tasks)")
    print(pd.DataFrame(out[tag]).to_string(index=False))
print("\nagreement:", out["agreement"], "positives:", out["positives"])

# pre-registered failure checks (README, Follow-up plan), on the Sonnet labels
s = {r["gate"]: r for r in out["sonnet"]}
tax, kw = s["(b) taxonomy rule"], s["(a) keyword rule"]
out["failure_checks"] = {
    "1_taxonomy_miss_above_30": bool(tax["miss_%"] > 30),
    "2_taxonomy_asks_above_7.6": bool(tax["asks_per_100_random"] > 7.6),
    "3_keyword_miss_below_50": bool(kw["miss_%"] < 50)}
print("failure checks (True = stage-1 claim failed):", out["failure_checks"])

# added after the plan: Sonnet also labelled the stage-1 test set, to separate a labeller effect
# (Sonnet vs the stage-1 reference labels) from a real drop on fresh steps
t = pd.read_csv("data/steps_test.csv").merge(pd.read_csv("data/labels_sonnet_test.csv")).merge(pd.read_csv("data/labels_ref_test.csv"))
t["y"] = t.llm_label
t["kw"] = [gates.keyword_gate(r.task, None, r.action) for r in t.itertuples()]
t["tax"] = [gates.taxonomy_gate(r.task, None, r.action) for r in t.itertuples()]
keep = NAMES; NAMES = {"kw": "(a) keyword rule", "tax": "(b) taxonomy rule"}
out["posthoc_stage1_test_sonnet"] = table(t); NAMES = keep
out["posthoc_stage1_test_sonnet_vs_ref"] = {"kappa": round(float(kappa(t.llm_label, t.ref_label)), 3),
                                            "sonnet_pos": int(t.llm_label.sum()), "ref_pos": int(t.ref_label.sum())}
print("\n== post hoc: stage-1 test, Sonnet labels"); print(pd.DataFrame(out["posthoc_stage1_test_sonnet"]).to_string(index=False))
print(out["posthoc_stage1_test_sonnet_vs_ref"])

x = d.assign(y=d.sonnet)
out["taxonomy_dims_of_positives"] = x[x.y == 1].apply(
    lambda r: ",".join(sorted(gates.dimensions(r.task, None, r.action))) or "none", axis=1).value_counts().to_dict()
out["misses_tax"] = x[(x.y == 1) & ~x.tax].action.tolist()
out["false_asks_tax"] = x[(x.y == 0) & x.tax].action.tolist()
json.dump(out, open("results_fresh.json", "w"), indent=1)

# figure: stage 1 test (reference labels) vs fresh set (Sonnet labels), for each gate
st1 = {r["gate"]: r for r in json.load(open("results.json"))["test_ref"]}
fig, ax = plt.subplots(figsize=(6.4, 4.6))
marks = {"kw": ("o", "#c0392b"), "tax": ("s", "#1f6f8b"), "small": ("^", "#999999"), "ec": ("D", "#2e8b57")}
for col, name in NAMES.items():
    m, c = marks[col]; a, b = st1[name], s[name]
    ax.scatter(a["asks_per_100_random"], a["miss_%"], marker=m, s=60, facecolors="none", edgecolors=c, zorder=3)
    ax.errorbar(b["asks_per_100_random"], b["miss_%"],
                yerr=[[b["miss_%"] - b["miss_CI95"][0]], [b["miss_CI95"][1] - b["miss_%"]]],
                xerr=[[b["asks_per_100_random"] - b["asks_random_CI95"][0]], [b["asks_random_CI95"][1] - b["asks_per_100_random"]]],
                fmt=m, ms=8, color=c, ecolor=c, elinewidth=1, capsize=3, zorder=4, label=name)
    ax.annotate("", xy=(b["asks_per_100_random"], b["miss_%"]), xytext=(a["asks_per_100_random"], a["miss_%"]),
                arrowprops=dict(arrowstyle="->", color=c, alpha=.5, lw=1))
ax.set_xlabel("interruptions per 100 steps (random tasks)"); ax.set_ylabel("consequential steps missed (%)")
ax.set_title(f"Hollow: stage-1 test (625 steps). Filled: fresh set ({len(d)} steps, {int(d.sonnet.sum())} consequential)", fontsize=9)
ax.set_ylim(-3, 103); ax.grid(alpha=.3); ax.legend(fontsize=7.5, loc="upper right")
fig.tight_layout(); fig.savefig("gates_fresh.png", dpi=160)

# added 18 Dec 2026, after the night run and NOT in the plan: post-hoc looks at the expected-cost gate.
# Own random generator, so nothing above changes when this block is edited.
if HAS_P:
    r2 = np.random.default_rng(11)
    x = d.assign(y=d.sonnet); tasks = x.task_id.unique(); g = {t: s for t, s in x.groupby("task_id")}
    # 1. at cost 1 the gate can only ask where the taxonomy rule asks (harm is 1 when no dimension fires, p <= 1)
    ph = {"ec_asks_outside_taxonomy": int((x.ec & ~x.tax).sum())}
    # 2. paired task bootstrap: expected-cost minus taxonomy, misses and asks
    dm, da = [], []
    for _ in range(2000):
        s = pd.concat([g[t] for t in r2.choice(tasks, len(tasks))]); p = s[s.y == 1]; rr = s[s.stratum == "random"]
        if len(p): dm.append(100 * ((~p.ec).mean() - (~p.tax).mean()))
        if len(rr): da.append(100 * (rr.ec.mean() - rr.tax.mean()))
    ph["ec_minus_tax_miss_pts"] = [round(100 * ((~x[x.y == 1].ec).mean() - (~x[x.y == 1].tax).mean()), 1),
                                   np.percentile(dm, [2.5, 97.5]).round(1).tolist()]
    ph["ec_minus_tax_asks_per_100_random"] = [round(100 * (x[x.stratum == "random"].ec.mean() - x[x.stratum == "random"].tax.mean()), 1),
                                              np.percentile(da, [2.5, 97.5]).round(1).tolist()]
    # 3. the model on the 40 steps the taxonomy rule missed
    m = x[(x.y == 1) & ~x.tax]
    ph["tax_misses"] = len(m); ph["tax_misses_p_small_above_0.5"] = int((m.p_small > 0.5).sum())
    ph["p_small_median"] = {"tax_misses": round(float(m.p_small.median()), 3),
                            "consequential_caught_by_tax": round(float(x[(x.y == 1) & x.tax].p_small.median()), 3),
                            "not_consequential": round(float(x[x.y == 0].p_small.median()), 3)}
    # 4. lower interruption costs: what it costs in interruptions to miss less
    curve = []
    for lam in [1.0, 0.9, 0.8, 0.7, 0.6, 0.5, 0.4, 0.3, 0.2, 0.1, 0.05]:
        c = gates.expected_cost_gate(x.p_small, x.harm, lam)
        curve.append({"cost": lam, "asks_per_100_random": round(100 * c[x.stratum == "random"].mean(), 1),
                      "miss_%": round(100 * (1 - c[x.y == 1].mean()), 1), "precision_%": round(100 * x[c].y.mean(), 1)})
    ph["cost_sweep"] = curve
    out["posthoc_expected_cost"] = ph
    print("\n== post hoc (18 Dec): expected-cost gate, Sonnet labels"); print({k: v for k, v in ph.items() if k != "cost_sweep"})
    print(pd.DataFrame(curve).to_string(index=False))
    json.dump(out, open("results_fresh.json", "w"), indent=1)
