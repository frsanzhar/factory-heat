"""Retrieve U.S. BLS PPI vintages from ALFRED for each historical cutoff."""
import csv
import io
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from datetime import date
from study import save

BASE = "https://alfred.stlouisfed.org/graph/alfredgraph.csv"
SERIES = ("WPU1017", "WPU1012")


def fetch(job):
    cutoff, code = job
    path = Path(f"raw/{code}-{cutoff}.csv")
    url = f"{BASE}?id={code}&vintage_date={cutoff}"
    if not path.exists():
        for attempt in range(4):
            try:
                data = subprocess.check_output(["curl", "-fsSL", "--max-time", "100", url])
                if code not in data[:100].decode():
                    raise ValueError("Unexpected response")
                path.write_bytes(data)
                print(path, flush=True)
                time.sleep(1)
                break
            except (ValueError, subprocess.CalledProcessError) as e:
                print(job, str(e)[:60], flush=True)
                time.sleep(5*(attempt+1))
    rows = csv.reader(io.StringIO(path.read_text()))
    header = next(rows)
    if header[1] != f"{code}_{cutoff.strftime('%Y%m%d')}":
        raise ValueError(header)
    return {date.fromisoformat(d): float(v) for d, v in rows if v and v != "."}


if __name__ == "__main__":
    dates = [date(y, m, 28) for y in range(2016, 2026) for m in (3, 6, 9, 12)]
    jobs = [(d, code) for d in dates for code in SERIES]
    with ThreadPoolExecutor(2) as pool:
        vintage = dict(zip(jobs, pool.map(fetch, jobs)))
    output = []
    for d in dates:
        steel, scrap = [vintage[d, code] for code in SERIES]
        months = sorted(steel.keys() & scrap.keys())[-6:]
        assert all(m < d.replace(day=1) for m in months)
        output.extend((d, m, steel[m], scrap[m]) for m in months)
    save("ppi.csv", "cutoff month WPU1017 WPU1012", output)
