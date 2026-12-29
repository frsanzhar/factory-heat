"""Compare factory and market data on the original Butler forecast calendar."""
import csv
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from statistics import mean

import numpy as np

from mills import SITES
from study import aggregate, dates_used, forecast, observations, quarter, save

PLANTS = ("butler", *SITES)
MARKETS = ("steel_move", "scrap_move")
SPECS = {"three_mills": PLANTS, "prices": MARKETS, "combined": PLANTS + MARKETS}
MODELS = ("prior", "drift", "butler", *SPECS)


def read(path):
    with open(path) as file:
        return list(csv.DictReader(file))


def previous(q):
    return quarter(date(int(q[:4]), 3*int(q[-1])-2, 1) - timedelta(days=1))


def price_features(cutoff, rows, units):
    """Apply quarter-to-date PPI changes to the preceding release's dollar values."""
    q = quarter(cutoff)
    prior = previous(q)
    months = {date.fromisoformat(r["month"]): (float(r["WPU1017"]), float(r["WPU1012"]))
              for r in rows if r["cutoff"] == cutoff.isoformat()}
    if len(months) != 6 or max(months) >= cutoff.replace(day=1):
        raise ValueError(f"Invalid vintage for {cutoff}")
    current = [p for m, p in months.items() if quarter(m) == q]
    base = [p for m, p in months.items() if quarter(m) == prior]
    if len(base) != 3:
        raise ValueError(f"Missing reference prices for {prior}")
    moves = [round(units[prior][i] * (mean(v[i] for v in current) /
                                     mean(v[i] for v in base) - 1), 6)
             if current else 0.0 for i in range(2)]
    return max(months), len(current), *moves


def ridge(train, now, columns, alpha=4.0):
    """OLS intercept and fixed ridge penalty on training-standardized predictors."""
    X = np.array([[r[c] for c in columns] for r in train], dtype=float)
    x = np.array([now[c] for c in columns], dtype=float)
    y = np.array([r["actual"] - r["prior"] for r in train])
    # Center missing observations at the training mean, including at prediction time.
    center = np.nansum(X, axis=0) / np.maximum(1, np.isfinite(X).sum(axis=0))
    X = np.nan_to_num(X - center)
    scale = X.std(axis=0)
    scale[scale < 1e-10] = 1
    X /= scale
    x = np.nan_to_num(x - center) / scale
    beta = np.linalg.solve(X.T @ X + alpha*np.eye(len(columns)), X.T @ (y-y.mean()))
    return round(float(now["prior"] + y.mean() + x @ beta), 4)


def plant_data(site):
    last = {}
    for path in Path("raw").glob(f"{site}-*.json"):
        for r in json.loads(path.read_text())["subset"]:
            d = date.fromisoformat(r["calendar_date"])
            processed = datetime.strptime(str(r["proc_date"])[:7], "%Y%j").date()
            last[d] = max(last.get(d, date.min), processed)
    if len(last) != 459:
        raise ValueError(f"Incomplete {site} archive, found {len(last)} dates")
    rows = list(observations(site))
    return last, {d: h for d, _, h in rows}, {q: h for q, _, h in aggregate(rows)}


def inputs():
    eps = {r["quarter"]: (date.fromisoformat(r["reported"]), float(r["eps"]))
           for r in read("earnings.csv")}
    units = {r["quarter"]: (int(r["steel_usd_ton"]), int(r["scrap_usd_ton_melted"]))
             for r in read("unit_prices.csv")}
    vintages = read("ppi.csv")
    plants = {s: plant_data(s) for s in PLANTS}
    coverage, features = [], []
    for q in sorted(eps)[1:]:
        cutoff = date(int(q[:4]), int(q[-1])*3, 28)
        prev = previous(q)
        if not eps[prev][0] <= cutoff < eps[q][0]:
            raise ValueError(f"Release date mismatch at {q}")
        last_month, n, steel, scrap = price_features(cutoff, vintages, units)
        row = dict(quarter=q, cutoff=cutoff, last_month=last_month, months=n,
                   steel_move=steel, scrap_move=scrap, prior=eps[prev][1],
                   released=eps[q][0], actual=eps[q][1])
        dates = dates_used(q)
        latest = date.min
        for site, (processing, values, medians) in plants.items():
            row[site] = round(medians[q], 3) if q in medians else None
            available = [d for d in dates if d in processing]
            processed = max(processing[d] for d in available)
            latest = max(processed, latest)
            coverage.append((q, site, len(available), sum(values[d] is not None for d in available),
                             row[site], processed))
        row["processed"] = latest
        features.append(row)
    save("plant_coverage.csv", "quarter site windows usable median_C processed", coverage)
    save("features.csv", " ".join(features[0]), [r.values() for r in features])
    return features, eps


def compare(features, eps):
    old = {q: pred for q, _, _, _, pred, _ in
           forecast(aggregate(observations()), eps) if pred is not None}
    results = []
    # Match the original eligible quarters even in the prices-only comparison.
    for r in features:
        q = r["quarter"]
        if q not in old:
            continue
        train = [t for t in features if t["butler"] is not None and
                 t["quarter"] < q and t["released"] <= r["cutoff"]]
        drift = r["prior"] + mean(t["actual"] - t["prior"] for t in train)
        result = dict(quarter=q, train_n=len(train), actual=r["actual"],
                      prior=r["prior"], drift=round(drift, 4), butler=old[q])
        for name, columns in SPECS.items():
            result[name] = ridge(train, r, columns)
        result["processed_by_cutoff"] = max(t["processed"] for t in train + [r]) <= r["cutoff"]
        results.append(result)
    return results


def score(rows, name):
    err = np.array([round(r[name] - r["actual"], 6) for r in rows])
    old = np.array([round(r["butler"] - r["actual"], 6) for r in rows])
    hits = sum((r[name]-r["prior"])*(r["actual"]-r["prior"]) > 0 for r in rows)
    return (len(rows), round(np.abs(err).mean(), 5), round(np.sqrt((err**2).mean()), 5),
            sum(abs(err) <= .50), hits if name != "prior" else None,
            sum(abs(err) < abs(old)) if name != "butler" else None)


def uncertainty(rows):
    """Paired MAE reductions, circular block bootstrap of the scored quarters."""
    n = len(rows)
    starts = np.random.default_rng(2025).integers(0, n, (10000, (n+3)//4))
    indices = ((starts[:, :, None] + np.arange(4)) % n).reshape(10000, -1)[:, :n]
    errors = {k: np.array([abs(r[k]-r["actual"]) for r in rows]) for k in MODELS}
    for base, candidate in [("butler", "combined"), ("butler", "prices"),
                            ("prices", "combined")]:
        gains = errors[base] - errors[candidate]
        bounds = np.quantile(gains[indices].mean(axis=1), [.025, .975])
        yield (base, candidate, round(gains.mean(), 5),
               *bounds.round(5), int(sum(gains > 0)))


def run():
    rows = compare(*inputs())
    save("comparison.csv", " ".join(rows[0]), [r.values() for r in rows])
    save("paired.csv", "baseline candidate MAE_reduction lower_95 upper_95 wins", uncertainty(rows))
    summary = []
    for sample, subset in [("all", rows), ("processed", [r for r in rows if r["processed_by_cutoff"]])]:
        for name in MODELS:
            summary.append((sample, name, *score(subset, name)))
            print(*summary[-1])
    save("comparison_scores.csv", "sample model n MAE RMSE within_050 direction_hits beats_butler", summary)


if __name__ == "__main__":
    run()
