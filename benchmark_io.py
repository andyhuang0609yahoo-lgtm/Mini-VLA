import csv, uuid, os
from pathlib import Path
from datetime import datetime

def new_trial_id(): return uuid.uuid4().hex

def write(name,data):
    folder=Path(os.environ["BENCHMARK_DIR"])
    folder.mkdir(parents=True,exist_ok=True)
    path=folder/name
    new=not path.exists() or path.stat().st_size==0
    with path.open("a",newline="",encoding="utf-8-sig") as f:
        writer=csv.DictWriter(f,fieldnames=list(data))
        if new: writer.writeheader()
        writer.writerow(data)

def log_trial(data):
    write("trials.csv",dict(timestamp=datetime.now().isoformat(),**data))

def log_action(data): write("actions.csv",data)
