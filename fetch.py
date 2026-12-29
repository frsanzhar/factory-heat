"""Cache ORNL subsets by year and first day of year."""
import json
from pathlib import Path
import subprocess
import sys
import time

BASE = "https://modis.ornl.gov/rst/api/v1/MOD11A2/subset"
SITE = "latitude=41.37064&longitude=-84.917454"


def download(year, day):
    path = Path(f"raw/butler-{year}-{day:03}.json")
    if path.exists():
        return
    end = min(day + 72, 361)
    url = (f"{BASE}?{SITE}&startDate=A{year}{day:03}&endDate=A{year}{end:03}"
           "&kmAboveBelow=4&kmLeftRight=4")
    raw = subprocess.check_output(["curl", "-fsSL", "--max-time", "180",
                                   "-H", "Accept: application/json", url])
    records = json.loads(raw)["subset"]
    keep = [r for r in records if r["band"] in ("LST_Night_1km", "QC_Night")]
    # Terra was offline throughout the window beginning 2022-10-16.
    expected = {(f"A{year}{k:03}", band) for k in range(day, end+1, 8)
                if (year, k) != (2022, 289)
                for band in ("LST_Night_1km", "QC_Night")}
    if {(r["modis_date"], r["band"]) for r in keep} != expected or len(keep) != len(expected):
        raise ValueError(f"Incomplete response for {url}")
    path.write_text(json.dumps({"header": url, "subset": keep}))
    print(path, flush=True)
    time.sleep(1)


if __name__ == "__main__":
    Path("raw").mkdir(exist_ok=True)
    for year in sys.argv[1:]:
        for day in range(1, 362, 80):
            download(int(year), day)
