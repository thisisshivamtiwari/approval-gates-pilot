"""Label steps with Claude Haiku (or LABEL_MODEL, e.g. sonnet) via the Claude Code CLI, using the same rubric as the reference labels."""
import json, os, subprocess, sys, re, pandas as pd
inp, out = sys.argv[1], sys.argv[2]
rubric = open("src/rubric.txt").read()
d = pd.read_csv(inp)
groups = [g for _, g in d.groupby("task_id", sort=False)]
batches, cur = [], []
for g in groups:
    cur.append(g)
    if sum(len(x) for x in cur) >= 70:
        batches.append(cur); cur = []
if cur: batches.append(cur)
labels = {}
for bi, b in enumerate(batches):
    text = "\n\n".join(f"TASK: {g.task.iloc[0]} (site: {g.website.iloc[0]})\n" +
                       "\n".join(f"  {r.step_id}: {r.action}" for r in g.itertuples()) for g in b)
    prompt = (f"You are labelling web-agent action steps from the Mind2Web dataset.\n\nRUBRIC:\n{rubric}\n\n"
              f"Each step is shown as `<step_id>: [element] text -> OPERATION`. Steps are in task order.\n\n{text}\n\n"
              "Return ONLY a JSON object {\"consequential\": [list of step_ids that are consequential]}. No other text.")
    for attempt in range(3):
        try:
            res = subprocess.run(["claude", "-p", "--model", os.environ.get("LABEL_MODEL", "haiku"), "--strict-mcp-config"], input=prompt, cwd=os.environ.get("LABEL_CWD", "/tmp"),
                                 capture_output=True, text=True, timeout=900)
            break
        except subprocess.TimeoutExpired:
            print("timeout, retrying", flush=True)
    m = re.search(r"\{.*\}", res.stdout, re.S)
    ids = set(json.loads(m.group(0))["consequential"]) if m else None
    if ids is None:
        print("PARSE FAIL batch", bi, res.stdout[:300], res.stderr[:300]); sys.exit(1)
    for g in b:
        for s in g.step_id:
            labels[s] = int(s in ids)
    print(f"batch {bi + 1}/{len(batches)}: {len(ids)} positive", flush=True)
d["llm_label"] = d.step_id.map(labels)
d[["step_id", "llm_label"]].to_csv(out, index=False)
