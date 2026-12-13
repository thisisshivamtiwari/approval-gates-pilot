"""Pull only the small text columns of Mind2Web train (no HTML) via HTTP range reads."""
import sys, json, fsspec, pyarrow.parquet as pq, pandas as pd, requests
COLS = ["annotation_id", "website", "domain", "subdomain", "confirmed_task", "action_reprs"]
files = requests.get("https://datasets-server.huggingface.co/parquet?dataset=osunlp/Mind2Web").json()["parquet_files"]
fs = fsspec.filesystem("https")
frames = []
for f in files:
    if f["split"] != "train":
        continue
    with fs.open(f["url"], block_size=2**20) as fh:
        frames.append(pq.read_table(fh, columns=COLS).to_pandas())
    print(f["filename"], len(frames[-1]), flush=True)
df = pd.concat(frames, ignore_index=True)
df.to_json(sys.argv[1], orient="records", lines=True)
print("tasks", len(df), "steps", df.action_reprs.map(len).sum())
