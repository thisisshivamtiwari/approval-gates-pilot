"""Follow-up (16 Dec 2026): build the fresh out-of-sample set from Mind2Web tasks unused in stage 1.

- targeted: every unused task whose wording implies a committing action (same regex as sample_steps.py);
- random: unused other tasks drawn at random until about 1,500 steps.
"""
import random, re, pandas as pd
df = pd.read_json("data/mind2web_train_tasks.jsonl", lines=True)
used = set(pd.read_csv("data/steps_test.csv").task_id) | set(pd.read_csv("data/steps_dev.csv").task_id)
seen_sites = set(pd.read_csv("data/steps_test.csv").website) | set(pd.read_csv("data/steps_dev.csv").website)
VERBS = re.compile(r"\b(book|buy|purchase|order|pay|checkout|subscribe|sign up|signup|register|join|rsvp|send|post|"
                   r"review|rate|share|donate|cancel|delete|remove|apply|reserve|rent|enrol|enroll|submit|add .* to (my )?(cart|bag|basket|favou?rites|wish ?list|watchlist|list))\b", re.I)
fresh = [i for i in df.index if df.annotation_id[i] not in used]
targeted = [i for i in fresh if VERBS.search(df.confirmed_task[i])]
rest = [i for i in fresh if i not in set(targeted)]
rng = random.Random(2028); rng.shuffle(rest)
chosen, n = [], 0
while n < 1500:
    t = rest.pop(); chosen.append(t); n += len(df.action_reprs[t])
rows = []
for stratum, sel in (("random", chosen), ("targeted", targeted)):
    for t in sel:
        r = df.loc[t]
        for k, a in enumerate(r.action_reprs):
            rows.append({"step_id": f"{r.annotation_id[:8]}-{k:02d}", "stratum": stratum, "task_id": r.annotation_id,
                         "website": r.website, "domain": r.domain, "task": r.confirmed_task, "step": k,
                         "n_steps": len(r.action_reprs), "action": a, "is_last": k == len(r.action_reprs) - 1,
                         "site_seen_in_stage1": r.website in seen_sites})
out = pd.DataFrame(rows)
assert out.step_id.is_unique
out.to_csv("data/steps_fresh.csv", index=False)
print(out.groupby("stratum").agg(tasks=("task_id", "nunique"), steps=("step_id", "size")).to_dict())
print("steps on unseen websites:", int((~out.site_seen_in_stage1).sum()), "tasks:", out[~out.site_seen_in_stage1].task_id.nunique())
