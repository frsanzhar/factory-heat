"""Download MOD11A2 in ten-composite batches and retain only the two night bands."""
from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import time
from fetch import BASE

SITES = {"columbia": (41.121613, -85.348602), "columbus": (33.44758, -88.572683)}
BANDS = ("LST_Night_1km", "QC_Night")


def download(job):
    site, year, day = job
    path = Path(f"raw/{site}-{year}-{day:03}.json")
    if path.exists():
        return
    lat, lon = SITES[site]
    end = min(day + 72, 361)
    url = (f"{BASE}?latitude={lat}&longitude={lon}&startDate=A{year}{day:03}"
           f"&endDate=A{year}{end:03}&kmAboveBelow=4&kmLeftRight=4")
    expected = {(f"A{year}{k:03}", band) for k in range(day, end+1, 8)
                if (year, k) != (2022, 289) for band in BANDS}
    for attempt in range(3):
        try:
            records = []
            # Smaller band-specific requests can recover from gateway timeouts.
            for band in ([None] if not attempt else BANDS):
                query = url if not band else url + "&band=" + band
                raw = subprocess.check_output(["curl", "-fsSL", "--max-time", "150",
                                               "-H", "Accept: application/json", query])
                response = json.loads(raw)
                if response["nrows"] != 9 or response["ncols"] != 9:
                    raise ValueError("Unexpected grid")
                records.extend(r for r in response["subset"] if r["band"] in BANDS)
            if (len(records) != len(expected)
                    or {(r["modis_date"], r["band"]) for r in records} != expected):
                raise ValueError("Unexpected grid or dates")
            path.write_text(json.dumps({"header": url, "subset": records}))
            print(path, flush=True)
            time.sleep(2)
            return
        except (ValueError, KeyError, subprocess.CalledProcessError) as exc:
            print(job, str(exc)[:60], flush=True)
            time.sleep(5*(attempt+1))
    return job


if __name__ == "__main__":
    jobs = [(s, y, d) for y in range(2016, 2026) for d in range(1, 362, 80) for s in SITES]
    with ThreadPoolExecutor(4) as pool:
        failed = [j for j in pool.map(download, jobs) if j]
    if failed:
        raise SystemExit(f"Retry these missing batches by rerunning mills.py: {failed}")
