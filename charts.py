"""Render the expanded study using saved predictions, without refitting."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
from expanded import read, PLANTS

INK, BLUE, GREEN, RUST, DIM = '#102e49', '#3564ab', '#007c70', '#c14f20', '#53687c'
plt.rcParams.update({'font.size': 11, 'text.color': INK, 'axes.labelcolor': DIM,
                     'xtick.color': DIM, 'ytick.color': DIM, 'axes.spines.top': False,
                     'axes.spines.right': False, 'axes.spines.left': False,
                     'axes.spines.bottom': False, 'axes.axisbelow': True,
                     'xtick.major.size': 0, 'ytick.major.size': 0})


def canvas(title, sub, panels=1):
    fig, axes = plt.subplots(panels, figsize=(11.5, 4.9 if panels == 1 else 6.6),
                             squeeze=False)
    fig.subplots_adjust(left=.09, right=.97, bottom=.13, top=.77 if panels == 1 else .765, hspace=.42)
    fig.text(.09, .905, title, weight='bold', fontsize=17)
    fig.text(.09, .854, sub, color=DIM)
    for ax in axes[:, 0]:
        ax.grid(axis='y', color='#dfe7ec')
        ax.tick_params(pad=7)
    return fig, axes[:, 0]


def years(ax, quarters):
    pos = [i for i, q in enumerate(quarters) if q.endswith('1') or i == 0]
    ax.set_xticks(pos, [quarters[i][:4] for i in pos])
    ax.set_xlim(-.5, len(quarters)-.5)


def finish(fig, name):
    fig.savefig(name + '.png', dpi=155, facecolor='white')
    plt.close(fig)


def forecast_chart():
    tests = {r['quarter']: r for r in read('comparison.csv')}
    eps = {r['quarter']: float(r['eps']) for r in read('earnings.csv')}
    qs = [q for q in eps if q >= min(tests)]
    fig, (top, bottom) = canvas('Quarterly earnings and forecast errors',
        'Steel Dynamics  /  26 walk-forward forecasts  /  2022 Q4 excluded for insufficient satellite coverage', 2)
    years(top, qs)
    actual = np.array([eps[q] for q in qs])
    top.plot(actual, color=INK, lw=2.3, marker='o', ms=4, label='Reported')
    errors = {}
    for name, label, color, style in [('butler', 'Butler only', RUST, '--'),
                                       ('combined', 'Three mills + prices', GREEN, '-')]:
        v = np.array([float(tests[q][name]) if q in tests else np.nan for q in qs])
        top.plot(v, lw=1.9, marker='o', ms=3, color=color, ls=style, label=label)
        errors[name] = abs(v-actual)
    top.legend(ncol=3, loc='upper left', frameon=False, fontsize=10)
    top.set_ylim(0, max(actual)*1.27)
    top.set_ylabel('Diluted EPS ($)')
    years(bottom, qs)
    gain = errors['butler'] - errors['combined']
    bottom.bar(range(len(qs)), gain, color=np.where(gain>0, GREEN, RUST), width=.73)
    bottom.set_ylabel('Error reduction ($)')
    bottom.axhline(0, color=INK, lw=.9)
    bottom.set_title('Above zero, the expanded forecast was closer. Below zero, Butler alone was closer.',
                     loc='left', fontsize=11, color=DIM)
    finish(fig, 'comparison')


def measures():
    data = {r['model']: r for r in read('comparison_scores.csv') if r['sample']=='all'}
    keys = ['prior', 'drift', 'butler', 'three_mills', 'prices', 'combined']
    names = ['Previous EPS', 'Average change', 'Butler only', 'Three mills', 'Prices only', 'Three mills + prices']
    colors = [DIM, DIM, RUST, BLUE, BLUE, GREEN]
    fig, (left, right) = plt.subplots(1, 2, figsize=(11.5, 4.8))
    fig.subplots_adjust(left=.21, right=.96, bottom=.14, top=.72, wspace=.23)
    fig.text(.06, .88, 'How much does each set of inputs contribute?', fontsize=17, weight='bold')
    fig.text(.06, .805, 'Identical evaluation quarters and training dates for every forecast', color=DIM)
    for ax, field, title in [(left, 'MAE', 'Mean absolute error  /  lower is better'),
                             (right, 'direction_hits', 'Correct direction  /  higher is better')]:
        vals = [float(data[k][field] or 0) for k in keys]
        if field == 'direction_hits':
            vals = [100*v/int(data[k]['n']) for v, k in zip(vals, keys)]
        ax.barh(range(len(keys)), vals, color=colors, height=.58)
        ax.invert_yaxis()
        ax.set_yticks(range(len(keys)), names if ax is left else ['']*len(keys))
        ax.set_xticks([])
        ax.set_title(title, loc='left', color=DIM, fontsize=11, pad=10)
        ax.set_xlim(0, max(vals)*1.27)
        for i, v in enumerate(vals):
            label = f'${v:.3f}' if ax is left else (f'{v:.1f}%' if i else 'Predicts no change')
            ax.text(v+max(vals)*.03, i, label, va='center', color=colors[i], fontsize=10, weight='bold')
    finish(fig, 'metrics')


def inputs_chart():
    rows = read('features.csv')
    qs = [r['quarter'] for r in rows]
    fig, (top, bottom) = canvas('Factory heat and market prices, 2016–2025',
        'Nighttime mill temperature relative to nearby land and estimated price changes per ton', 2)
    for site, name, color in zip(PLANTS, ['Butler, IN', 'Columbia City, IN', 'Columbus, MS'], [RUST, BLUE, GREEN]):
        v = [float(r[site] or 'nan') for r in rows]
        top.plot(v, lw=1.6, color=color, marker='o', ms=3, label=name)
    years(top, qs)
    top.set_ylabel('Contrast (°C)')
    top.legend(ncol=3, loc='lower left', bbox_to_anchor=(0, 1), frameon=False, borderaxespad=0)
    years(bottom, qs)
    for col, name, color, shift in [('steel_move', 'Steel selling price', BLUE, -.19),
                                    ('scrap_move', 'Ferrous scrap cost', RUST, .19)]:
        bottom.bar(np.arange(len(qs))+shift, [float(r[col]) for r in rows], width=.38, color=color, label=name)
    bottom.legend(ncol=2, loc='lower left', bbox_to_anchor=(0, 1), frameon=False, borderaxespad=0)
    bottom.axhline(0, color=INK, lw=.8)
    bottom.set_ylabel('Estimated change ($/ton)')
    finish(fig, 'signals')


if __name__ == '__main__':
    forecast_chart()
    measures()
    inputs_chart()
