"""Nighttime thermal contrast and expanding-window EPS estimates."""
import csv
import json
from datetime import date, timedelta
from pathlib import Path
from statistics import median, mean, linear_regression


def quarter(d):
    return f"{d.year}Q{1+(d.month-1)//3}"


def contrast(temp, qc):
    if len(temp) != 81 or len(qc) != 81:
        raise ValueError("Expected a 9 x 9 grid")

    def valid(i):
        return temp[i] >= 7500 and qc[i] & 3 <= 1 and qc[i] >> 6 <= 1

    controls = [temp[i] for i in range(81) if valid(i)
                and max(abs(i//9-4), abs(i%9-4)) >= 3]
    if valid(40) and len(controls) >= 28:
        return round((temp[40] - median(controls)) * .02, 3)


def observations(site="butler"):
    bands = {}
    for path in sorted(Path("raw").glob(f"{site}-*.json")):
        for r in json.loads(path.read_text())["subset"]:
            d = date.fromisoformat(r["calendar_date"])
            bands.setdefault(d, {})[r["band"]] = r["data"]
    for d, b in sorted(bands.items()):
        end = min(d + timedelta(days=7), date(d.year, 12, 31))
        if quarter(d) == quarter(end):
            yield d, quarter(d), contrast(b["LST_Night_1km"], b["QC_Night"])


def dates_used(q):
    year, n = map(int, q.split("Q"))
    start = date(year, 3*n-2, 1)
    first = start + timedelta(days=(-(start-date(year, 1, 1)).days) % 8)
    return [first + timedelta(days=8*i) for i in range(10)]


def aggregate(rows):
    groups = {}
    for d, q, heat in rows:
        groups.setdefault(q, {})[d] = heat
    for q, values in groups.items():
        dates = dates_used(q)
        if any(d not in values for d in dates):
            continue
        valid = [values[d] for d in dates if values[d] is not None]
        if len(values) >= 10 and len(valid) >= 6:
            yield q, len(valid), median(valid)


def estimate(history, heat, baseline):
    if len(history) < 12:
        return None
    x, y = zip(*history)
    if min(x) == max(x):
        return None
    slope, intercept = linear_regression(x, y)
    return round(baseline + intercept + slope * heat, 4)


def forecast(features, eps):
    history = []
    for q, count, heat in sorted(features):
        year, n = map(int, q.split("Q"))
        cutoff = date(year, n*3, 1) + timedelta(days=27)
        prev = quarter(date(year, n*3-2, 1) - timedelta(days=1))
        prior = eps.get(prev)
        current = eps.get(q)
        base = prior[1] if prior and prior[0] <= cutoff else None
        train = [(x, y) for reported, x, y in history if reported <= cutoff]
        pred = estimate(train, heat, base) if base is not None else None
        if current and current[0] <= cutoff:
            raise ValueError(f"Unexpected early release for {q}")
        yield q, count, heat, base, pred, current[1] if current else None
        if current and base is not None:
            history.append((current[0], heat, current[1]-base))


def save(name, header, rows):
    with open(name, "w", newline="") as f:
        writer = csv.writer(f, lineterminator="\n")
        writer.writerow(header.split())
        writer.writerows(rows)


if __name__ == "__main__":
    with open("earnings.csv") as f:
        eps = {r["quarter"]: (date.fromisoformat(r["reported"]), float(r["eps"]))
               for r in csv.DictReader(f)}
    rows = list(observations())
    save("heat.csv", "start quarter contrast_C", rows)
    results = list(forecast(aggregate(rows), eps))
    save("quarterly.csv", "quarter usable median_C prior_eps model_eps actual_eps", results)
    pairs = [r for r in results if None not in r]
    print(len(pairs), "scored quarters")
    if pairs:
        for label, i in [("Prior EPS", 3), ("Thermal model", 4)]:
            print(label, "MAE", round(mean(abs(r[i]-r[5]) for r in pairs), 4))
