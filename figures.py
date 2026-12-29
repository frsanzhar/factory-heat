"""Generate figures from the saved study tables."""
import csv
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

navy, teal, orange, gray = "#132c47", "#06786e", "#bf4d20", "#59697a"
plt.rcParams.update({"font.size": 11, "text.color": navy, "axes.labelcolor": gray,
                     "xtick.color": gray, "ytick.color": gray, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.spines.left": False,
                     "axes.spines.bottom": False, "axes.axisbelow": True})


def read(name):
    with open(name + '.csv') as f:
        return {r['quarter']: r for r in csv.DictReader(f)}


def frame(title, ylabel, labels):
    fig, ax = plt.subplots(figsize=(11, 4.6))
    fig.subplots_adjust(left=.09, right=.975, bottom=.15, top=.75)
    fig.text(.09, .895, title, fontsize=17, weight="bold")
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", color="#dfe6eb")
    ax.tick_params(length=0, pad=8)
    ax.set_xticks([i for i, q in enumerate(labels) if q.endswith('1')],
                  [q[:4] for q in labels if q.endswith('1')])
    ax.set_xlim(-.6, len(labels)-.4)
    return fig, ax


def finish(fig, ax, file):
    ax.legend(loc="lower left", bbox_to_anchor=(0, 1.01), ncol=3, frameon=False, borderaxespad=0)
    fig.savefig(file + '.png', dpi=160, facecolor="white")
    plt.close(fig)


coverage, features, tests = read('coverage'), read('quarterly'), read('backtest')
fig, ax = frame("Nighttime surface temperature at the Butler mill", "Difference (°C)", coverage)
ax.axhline(0, color=gray, lw=.9)
ax.bar(range(len(coverage)), [float(features.get(q, {}).get("median_C", "nan")) for q in coverage],
       color=teal, width=.72, label="Mill pixel minus surrounding land")
ax.scatter([i for i, q in enumerate(coverage) if q not in features],
           [0]*(len(coverage)-len(features)), color=orange, marker='x', s=52, label="Insufficient coverage")
finish(fig, ax, 'heat')

labels = [q for q in coverage if q >= min(tests)]
fig, ax = frame("Steel Dynamics earnings and walk-forward estimates", "Diluted EPS (USD)", labels)
eps = read("earnings")
ax.plot([float(eps[q]['eps']) for q in labels], color=navy, lw=2.5, marker='o', ms=4, label="Reported")
for field, name, color, style in [('model_eps', 'Thermal model', orange, '-'), ('prior_eps', 'Previous quarter', teal, '--')]:
    ax.plot([float(tests.get(q, {}).get(field, 'nan')) for q in labels], color=color,
            lw=1.8, ls=style, marker='o', ms=3, label=name)
ax.yaxis.set_major_locator(MultipleLocator(1))
finish(fig, ax, 'forecasts')

fig, ax = frame("Where did heat improve the forecast?", "Reduction in absolute error (USD)", labels)
ax.axhline(0, color=gray, lw=.9)
for sign, color, name in [(1, teal, 'Thermal estimate closer'), (-1, orange, 'Previous quarter closer')]:
    for i, q in enumerate(labels):
        if q not in tests:
            continue
        r = tests[q]
        gain = abs(float(r['prior_eps'])-float(r['actual_eps']))-abs(float(r['model_eps'])-float(r['actual_eps']))
        if gain*sign > 0:
            ax.bar(i, gain, color=color, width=.7, label=name)
            name = None
finish(fig, ax, 'errors')
