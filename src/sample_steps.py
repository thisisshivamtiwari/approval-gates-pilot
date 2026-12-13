"""Build the step samples.

- random stratum: whole trajectories from randomly chosen tasks (realistic interruption rates);
- targeted stratum: whole trajectories from tasks whose wording implies a committing action
  (book, buy, subscribe, send, cancel...), to get enough consequential steps to measure misses.
Each stratum is split by task into dev (for writing the gate rules) and test (for scoring).
"""
import random, re, pandas as pd
df = pd.read_json("data/mind2web_train_tasks.jsonl", lines=True)
VERBS = re.compile(r"\b(book|buy|purchase|order|pay|checkout|subscribe|sign up|signup|register|join|rsvp|send|post|"
                   r"review|rate|share|donate|cancel|delete|remove|apply|reserve|rent|enrol|enroll|submit|add .* to (my )?(cart|bag|basket|favou?rites|wish ?list|watchlist|list))\b", re.I)
rng = random.Random(2027)
targeted = [i for i in df.index if VERBS.search(df.confirmed_task[i])]
rest = [i for i in df.index if i not in set(targeted)]
rng.shuffle(targeted); rng.shuffle(rest)
def take(pool, target):
    out, n = [], 0
    while n < target:
        t = pool.pop(); out.append(t); n += len(df.action_reprs[t])
    return out
splits = {("random", "test"): take(rest, 300), ("random", "dev"): take(rest, 120),
          ("targeted", "test"): take(targeted, 300), ("targeted", "dev"): take(targeted, 120)}
for split in ("dev", "test"):
    rows = []
    for (stratum, s), sel in splits.items():
        if s != split:
            continue
        for t in sel:
            r = df.loc[t]
            for k, a in enumerate(r.action_reprs):
                rows.append({"step_id": f"{r.annotation_id[:8]}-{k:02d}", "stratum": stratum, "task_id": r.annotation_id,
                             "website": r.website, "domain": r.domain, "task": r.confirmed_task, "step": k,
                             "n_steps": len(r.action_reprs), "action": a, "is_last": k == len(r.action_reprs) - 1})
    out = pd.DataFrame(rows)
    out.to_csv(f"data/steps_{split}.csv", index=False)
    print(split, out.groupby("stratum").agg(tasks=("task_id", "nunique"), steps=("step_id", "size")).to_dict())
print("targeted tasks available:", len(df.index) - len(rest) - 0)
