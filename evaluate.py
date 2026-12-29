"""Paired out-of-sample scores and satellite processing-date audit."""
import csv
import json
from datetime import datetime, date
from math import sqrt
from pathlib import Path
from statistics import mean
from study import save, observations, aggregate, forecast, dates_used


def scores(rows, i):
    errors = [round(r[i]-r[5], 6) for r in rows]
    return (len(rows), round(mean(map(abs, errors)), 5),
            round(sqrt(mean(e*e for e in errors)), 5),
            sum(abs(e) <= .25 for e in errors),
            sum(abs(e) <= .50 for e in errors),
            sum((r[i]-r[3])*(r[5]-r[3]) > 0 for r in rows),
            sum(abs(e) < round(abs(r[3]-r[5]), 6) for e, r in zip(errors, rows)))


def run():
    with open('earnings.csv') as f:
        eps = {r['quarter']: (date.fromisoformat(r['reported']), float(r['eps']))
               for r in csv.DictReader(f)}
    processed = {}
    for path in Path('raw').glob('butler-*.json'):
        for r in json.loads(path.read_text())['subset']:
            d = date.fromisoformat(r['calendar_date'])
            p = datetime.strptime(str(r['proc_date'])[:7], '%Y%j').date()
            processed[d] = max(processed.get(d, p), p)
    rows = list(observations())
    available = {d: v for d, _, v in rows}
    coverage = []
    latest = date.min
    pairs = []
    changes = []
    for q, n, heat, prior, pred, actual in forecast(aggregate(rows), eps):
        cutoff = date(int(q[:4]), int(q[-1])*3, 28)
        latest = max(latest, max(processed[d] for d in dates_used(q)))
        if pred is not None and actual is not None:
            drift = round(prior + mean(change for reported, change in changes if reported <= cutoff), 4)
            pairs.append((q, n, heat, prior, pred, actual, drift, latest <= cutoff))
        if prior is not None and actual is not None:
            changes.append((eps[q][0], actual-prior))
    for q in sorted(eps):
        if q < '2016Q1':
            continue
        dates = dates_used(q)
        coverage.append((q, sum(d in available for d in dates),
                         sum(available.get(d) is not None for d in dates),
                         max((processed[d] for d in dates if d in processed), default=None)))
    save('coverage.csv', 'quarter windows usable last_processing', coverage)
    save('backtest.csv', 'quarter usable median_C prior_eps model_eps actual_eps drift_eps processed_by_cutoff', pairs)
    summary = []
    for sample, subset in [('all', pairs), ('processed', [r for r in pairs if r[-1]])]:
        if not subset:
            continue
        for label, i in [('prior', 3), ('drift', 6), ('thermal', 4)]:
            summary.append((sample, label, *scores(subset, i)))
            print(*summary[-1])
    save('scores.csv', 'sample model n MAE RMSE within_025 within_050 direction_hits beats_prior', summary)


if __name__ == '__main__':
    run()
