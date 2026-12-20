"""Reproduces fig:elasticity-boxplot and fig:elasticity-boxplot-by-forcing
(figures/figure6_elasticity_boxplots.png; Figure 6 of the revised paper).

(a) screened ratio Delta_Q/Delta_P pooled over the three perturbed forcings,
by WMO region (data as in script 52); (b) single-forcing-pair elasticity
(data as in script 53), one subplot per WMO region with the three forcings
side by side. One box per model plus the ensemble mean; Tukey 1.5 IQR
whiskers, no fliers. Both panels share the y range -5 to 10, which holds
every box; whiskers beyond it are cut at the axis limit (stated in the
caption). Drawn at its printed size (5.5 in text width, 9 pt text).
"""
import importlib.util
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
HERE = Path(__file__).resolve().parent

import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
from matplotlib.gridspec import GridSpec

from mmge.paths import data_file, FIG_DIR


def load(name):
    spec = importlib.util.spec_from_file_location(name, HERE / f'{name}.py')
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


A = load('52_elasticity_boxplot_by_region')
B = load('53_elasticity_boxplot_by_forcing')
REGION_ORDER, PERTURBED, SUBGROUPS = A.REGION_ORDER, A.PERTURBED, A.SUBGROUPS
COLORS, LABELS = A.SUBGROUP_COLORS, A.SUBGROUP_LABELS
FS, PFS = 9, 10
TITLE = dict(B.REGION_DISPLAY)
# Same names as in the text, broken over lines so they fit under their group.
REGION_TICK = {r: r + '\n' for r in REGION_ORDER}
REGION_TICK['North America, Central America, Caribbean'] = 'North/Central\nAmerica and\nthe Caribbean'
REGION_TICK['South America'] = 'South\nAmerica'
REGION_TICK['South-West Pacific'] = 'South-West\nPacific'
TITLE['North America, Central America, Caribbean'] = 'North/Central America\nand the Caribbean'


def collect(pair_fn, screen_extra=None):
    dp = xr.open_dataset(data_file('elasticity', 'delta_p_by_forcing.nc'))['delta_p_over_p']
    dq = xr.open_dataset(data_file('elasticity', 'delta_q_by_forcing_model.nc'))['delta_q_over_q']
    rc = xr.open_dataset(data_file('elasticity', 'wmo_region_mask.nc'))['region_code']
    sel = {r: (rc == A.REGION_NAME_TO_CODE[r]).values for r in REGION_ORDER}
    data = {r: {f: {} for f in PERTURBED} for r in REGION_ORDER}
    for f in PERTURBED:
        per = []
        for m in A.MODELS:
            e = pair_fn(dp.sel(forcing=f), dq.sel(forcing=f, model=m))
            if screen_extra:
                e = screen_extra(e)
            per.append(e)
            for r in REGION_ORDER:
                v = e.values[sel[r]]
                data[r][f][m] = v[np.isfinite(v)]
        ens = xr.concat(per, dim='model').mean(dim='model', skipna=True).values
        for r in REGION_ORDER:
            v = ens[sel[r]]
            data[r][f]['ensemble'] = v[np.isfinite(v)]
    return data


def boxes(ax, groups, x0s, step=0.18, w=0.15):
    n = len(SUBGROUPS)
    off = (np.arange(n) - (n - 1) / 2) * step
    for vals_by_sub, x0 in zip(groups, x0s):
        for s, sub in enumerate(SUBGROUPS):
            v = vals_by_sub[sub]
            if v.size == 0:
                continue
            bp = ax.boxplot([v], positions=[x0 + off[s]], widths=w, patch_artist=True, showfliers=False,
                            boxprops=dict(linewidth=0.6), whiskerprops=dict(linewidth=0.6),
                            capprops=dict(linewidth=0.6), medianprops=dict(color='black', linewidth=1.0))
            bp['boxes'][0].set_facecolor(COLORS[s])
            bp['boxes'][0].set_alpha(0.85)
    ax.axhline(0, color='0.6', linewidth=0.6, zorder=0)
    ax.axhline(1, color='0.6', linewidth=0.6, linestyle='--', zorder=0)


def main():
    da = collect(A.screened_ratio)
    pooled = {r: {s: np.concatenate([da[r][f][s] for f in PERTURBED]) for s in SUBGROUPS} for r in REGION_ORDER}
    db = collect(B.single_pair_elasticity, lambda e: e.where(np.abs(e) <= B.MAX_ABS_RATIO))

    spacing = len(SUBGROUPS) * 0.18 + 0.45
    with plt.rc_context({'font.size': FS, 'axes.linewidth': 0.7}):
        fig = plt.figure(figsize=(5.5, 6.0))
        outer = GridSpec(2, 1, figure=fig, height_ratios=[1.0, 2.25], left=0.105, right=0.985,
                         top=0.975, bottom=0.08, hspace=0.30)
        gb = outer[1].subgridspec(2, 3, hspace=0.36, wspace=0.04)
        # (a)
        ax = fig.add_subplot(outer[0])
        xa = np.arange(len(REGION_ORDER)) * spacing
        boxes(ax, [pooled[r] for r in REGION_ORDER], xa)
        ax.set_xticks(xa)
        ax.set_xticklabels([REGION_TICK[r] for r in REGION_ORDER], linespacing=1.0, va='top')
        ax.tick_params(axis='x', length=0, pad=4)
        ax.set_xlim(xa[0] - spacing / 2, xa[-1] + spacing / 2)
        ax.set_ylim(-5, 10)
        ax.set_yticks(np.arange(-5, 11, 5))
        ax.set_ylabel(r'Elasticity, $\varepsilon$ [-]')
        for i in range(1, len(xa)):
            ax.axvline((xa[i - 1] + xa[i]) / 2, color='0.5', linestyle=':', linewidth=0.8, zorder=0)
        ax.text(-0.115, 1.03, '(a)', transform=ax.transAxes, fontsize=PFS, fontweight='bold', va='bottom')
        # (b) 2x3
        sp_b = len(SUBGROUPS) * 0.2 + 0.22
        xb = np.arange(len(PERTURBED)) * sp_b
        axes_b = []
        for i, r in enumerate(REGION_ORDER):
            axb = fig.add_subplot(gb[i // 3, i % 3], sharey=axes_b[0] if axes_b else None)
            axes_b.append(axb)
            boxes(axb, [db[r][f] for f in PERTURBED], xb, step=0.2, w=0.17)
            axb.set_xticks(xb)
            axb.set_xticklabels([B.FORCING_LABELS[f] for f in PERTURBED], fontsize=8)
            axb.tick_params(axis='x', length=0, pad=3)
            axb.set_xlim(xb[0] - sp_b / 2, xb[-1] + sp_b / 2)
            for j in range(1, len(xb)):
                axb.axvline((xb[j - 1] + xb[j]) / 2, color='0.5', linestyle=':', linewidth=0.8, zorder=0)
            axb.set_title(TITLE[r], fontsize=FS, pad=3, linespacing=1.0)
            if i % 3:
                axb.tick_params(axis='y', labelleft=False)
        axes_b[0].set_ylim(-5, 10)  # all boxes inside; whiskers beyond are cut at the frame, as in (a)
        axes_b[0].set_yticks(np.arange(-5, 11, 5))
        fig.text(0.02, (axes_b[0].get_position().y1 + axes_b[3].get_position().y0) / 2,
                 r'Elasticity, $\varepsilon$ (single-forcing pair) [-]', rotation=90, va='center', ha='left')
        axes_b[0].text(-0.37, 1.06, '(b)', transform=axes_b[0].transAxes, fontsize=PFS, fontweight='bold',
                       va='bottom')
        handles = [plt.Rectangle((0, 0), 1, 1, facecolor=c, alpha=0.85, edgecolor='black', linewidth=0.5)
                   for c in COLORS]
        fig.legend(handles, LABELS, loc='lower center', bbox_to_anchor=(0.545, 0.0), ncol=len(LABELS),
                   frameon=False, handlelength=1.2, handletextpad=0.4, columnspacing=1.2)
        for ext in ('png', 'pdf'):
            fig.savefig(FIG_DIR / f'figure6_elasticity_boxplots.{ext}', dpi=300)
        plt.close(fig)
        print('Saved output/figures/figure6_elasticity_boxplots.png/.pdf')


if __name__ == '__main__':
    main()
