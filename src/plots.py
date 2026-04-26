from __future__ import annotations

from pathlib import Path
from typing import Iterable

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import pandas as pd
from matplotlib.patches import Patch, Rectangle
from mpl_toolkits.axes_grid1.inset_locator import inset_axes

from primitives import Rect
from ranking import COMPONENT_WEIGHTS

COLOR_MAP = {
    'pad': '#4C78A8',
    'trace': '#F58518',
    'marker': '#72B7B2',
    'keepout': '#A9A9A9',
}

plt.rcParams.update({
    'font.size': 10,
    'axes.titlesize': 12,
    'axes.labelsize': 10,
    'legend.fontsize': 9,
})


def _save(fig: plt.Figure, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(path, dpi=150)
    plt.close(fig)


def _draw_layout(ax: plt.Axes, rects: Iterable[Rect], *, full_keepout: bool = True) -> None:
    keepout = next((rect for rect in rects if rect.kind == 'keepout'), None)
    if keepout is not None and full_keepout:
        ax.add_patch(
            Rectangle((keepout.x, keepout.y), keepout.w, keepout.h, fill=False, ls='--', lw=1.0, ec=COLOR_MAP['keepout'])
        )
    for rect in rects:
        if rect.kind == 'keepout':
            continue
        alpha = 0.30 if rect.kind == 'marker' else 0.55
        ax.add_patch(
            Rectangle((rect.x, rect.y), rect.w, rect.h, alpha=alpha, ec='black', lw=1.0, fc=COLOR_MAP.get(rect.kind, '#999999'))
        )
    ax.relim()
    ax.autoscale_view()
    ax.margins(x=0.03, y=0.08)
    ax.grid(True, alpha=0.18)
    ax.set_xlabel('x [µm]')
    ax.set_ylabel('y [µm]')


def _find_by_name(rects: Iterable[Rect], name: str) -> Rect:
    for rect in rects:
        if rect.name == name or rect.name.startswith(name):
            return rect
    raise KeyError(name)


def _coupler_zoom(rects: list[Rect]) -> tuple[float, float, float, float]:
    pad = _find_by_name(rects, 'right_pad_body')
    finger = _find_by_name(rects, 'coupler_stem')
    resonator = _find_by_name(rects, 'resonator_run_1')
    x0 = min(pad.x, finger.x, resonator.x) - 30.0
    x1 = max(pad.x2, finger.x2, resonator.x + 260.0) + 30.0
    y0 = pad.y2 - 40.0
    y1 = resonator.y2 + 45.0
    return x0, x1, y0, y1


def _parameter_box(candidate: dict) -> str:
    return (
        f"pad={candidate['pad_width']:.0f}×{candidate['pad_height']:.0f} µm  |  pad gap={candidate['pad_gap']:.0f} µm\n"
        f"res L={candidate['resonator_length']:.0f} µm  |  cpw={candidate['cpw_width']:.0f}/{candidate['cpw_gap']:.0f} µm  |  coupler gap={candidate['coupler_gap']:.0f} µm"
    )


def plot_layout_examples(candidates: list[dict], out_path: str | Path) -> None:
    """Plot representative candidates chosen for diversity, not just top score.

    Each panel shows the full unit cell plus a zoom on the coupler / resonator region,
    where the most meaningful geometric differences appear.
    """
    out_path = Path(out_path)
    n = min(6, len(candidates))
    ncols = 3
    nrows = 2 if n > 3 else 1
    fig, axes = plt.subplots(nrows, ncols, figsize=(5.2 * ncols, 5.8 * nrows))
    axes = list(axes.flat) if hasattr(axes, 'flat') else [axes]
    fig.subplots_adjust(top=0.86, bottom=0.10, hspace=0.72, wspace=0.22)

    legend_handles = [
        Patch(facecolor=COLOR_MAP['pad'], edgecolor='black', alpha=0.55, label='Transmon pads'),
        Patch(facecolor=COLOR_MAP['trace'], edgecolor='black', alpha=0.55, label='Resonator / feedline / coupler'),
        Patch(facecolor=COLOR_MAP['marker'], edgecolor='black', alpha=0.30, label='Marker only'),
    ]

    for ax in axes[n:]:
        ax.axis('off')

    for ax, candidate in zip(axes, candidates[:n]):
        rects: list[Rect] = candidate['rects']
        _draw_layout(ax, rects)
        keepout = next((rect for rect in rects if rect.kind == 'keepout'), None)
        if keepout is not None:
            ax.set_xlim(keepout.x, keepout.x2)
            ax.set_ylim(keepout.y, keepout.y2)

        category = candidate.get('category', f"#{candidate['rank']}")
        status = 'valid' if candidate['valid'] else 'invalid'
        ax.set_title(
            f"{category}\n"
            f"score={candidate['total_score']:.3f}  |  {status}\n"
            f"f_r={candidate['quarterwave_freq_ghz']:.2f} GHz  |  f_q*={candidate['transmon_freq_proxy_ghz']:.2f} GHz"
        )
        ax.text(
            0.5,
            -0.23,
            _parameter_box(candidate),
            transform=ax.transAxes,
            ha='center',
            va='top',
            fontsize=8.5,
            bbox=dict(boxstyle='round,pad=0.28', facecolor='white', alpha=0.92, edgecolor='#cccccc'),
        )

        x0, x1, y0, y1 = _coupler_zoom(rects)
        inset = inset_axes(ax, width='42%', height='43%', loc='lower right', borderpad=1.0)
        _draw_layout(inset, rects, full_keepout=False)
        inset.set_xlim(x0, x1)
        inset.set_ylim(y0, y1)
        inset.set_xticks([])
        inset.set_yticks([])
        inset.set_xlabel('')
        inset.set_ylabel('')
        inset.set_title('coupler zoom', fontsize=8)

    fig.legend(handles=legend_handles, loc='upper center', ncol=3, frameon=False, bbox_to_anchor=(0.5, 0.985))
    fig.suptitle('Representative layouts chosen to show different design trade-offs', fontsize=13, y=1.02)
    _save(fig, out_path)


def plot_frequency_vs_length(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    grouped = df.groupby('resonator_length', as_index=False)['quarterwave_freq_ghz'].mean().sort_values('resonator_length')
    ax.plot(grouped['resonator_length'], grouped['quarterwave_freq_ghz'], marker='o', lw=2.5)
    ax.axhspan(5.5, 7.5, alpha=0.10, label='Typical readout band')
    ax.set_xlabel('Resonator length [µm]')
    ax.set_ylabel('Quarter-wave resonator frequency [GHz]')
    ax.set_title('Resonator frequency drops as the effective length grows')
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    _save(fig, Path(out_path))


def plot_impedance_vs_geometry(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 4.5))
    for cpw_gap, subset in sorted(df.groupby('cpw_gap')):
        grouped = subset.groupby('cpw_width', as_index=False)['cpw_impedance_ohm'].mean().sort_values('cpw_width')
        ax.plot(grouped['cpw_width'], grouped['cpw_impedance_ohm'], marker='o', lw=2, label=f'gap = {cpw_gap:.0f} µm')
    ax.axhspan(45.0, 55.0, alpha=0.10, label='50 Ω ± 5 Ω')
    ax.set_xlabel('CPW width [µm]')
    ax.set_ylabel('Characteristic impedance [Ω]')
    ax.set_title('CPW geometry controls impedance')
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, ncol=2)
    _save(fig, Path(out_path))


def plot_coupling_vs_gap(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    grouped = df.groupby('coupler_gap', as_index=False)['qubit_resonator_coupling_index'].mean().sort_values('coupler_gap')
    ax.plot(grouped['coupler_gap'], grouped['qubit_resonator_coupling_index'], marker='o', lw=2.5)
    ax.set_xlabel('Coupler gap [µm]')
    ax.set_ylabel('Qubit–resonator coupling index')
    ax.set_title('Smaller coupler gaps increase coupling')
    ax.grid(True, alpha=0.25)
    _save(fig, Path(out_path))


def plot_shunt_and_ec(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax1 = plt.subplots(figsize=(6.8, 4.6))
    grouped = df.assign(pad_area=df['pad_width'] * df['pad_height']).groupby('pad_area', as_index=False).agg(
        shunt_cap_index=('shunt_cap_index', 'mean'),
        ec_proxy_ghz=('ec_proxy_ghz', 'mean'),
    ).sort_values('pad_area')
    ax1.plot(grouped['pad_area'], grouped['shunt_cap_index'], marker='o', lw=2.5, label='Shunt-capacitance index')
    ax1.set_xlabel('Pad area [µm²]')
    ax1.set_ylabel('Shunt-capacitance index')
    ax1.grid(True, alpha=0.25)
    ax1.set_title('Larger pads increase shunt capacitance and lower E_C')

    ax2 = ax1.twinx()
    ax2.plot(grouped['pad_area'], grouped['ec_proxy_ghz'], marker='s', lw=2.0, ls='--', label='Charging-energy proxy')
    ax2.set_ylabel('Charging-energy proxy [GHz]')

    lines = ax1.get_lines() + ax2.get_lines()
    labels = [line.get_label() for line in lines]
    ax1.legend(lines, labels, frameon=False, loc='upper right')
    _save(fig, Path(out_path))


def plot_cqed_design_map(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(6.8, 5.2))
    valid = df[df['valid']].copy()
    scatter = ax.scatter(
        valid['transmon_freq_proxy_ghz'],
        valid['quarterwave_freq_ghz'],
        c=valid['readout_detuning_score'],
        s=36,
        alpha=0.75,
    )
    x_min = valid['transmon_freq_proxy_ghz'].min() - 0.3
    x_max = valid['transmon_freq_proxy_ghz'].max() + 0.3
    line_x = [x_min, x_max]
    ax.plot(line_x, line_x, ls='--', lw=1.2, color='black', label=r'$f_r = f_q^*$')
    ax.fill_between(line_x, [x + 0.7 for x in line_x], [x + 2.5 for x in line_x], alpha=0.10, label='Readout detuning window')
    ax.set_xlim(x_min, x_max)
    ax.set_xlabel('Transmon frequency proxy $f_q^*$ [GHz]')
    ax.set_ylabel('Resonator frequency $f_r$ [GHz]')
    ax.set_title('Light circuit-QED view: qubit-like mode vs readout resonator')
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False, loc='lower right')
    cbar = fig.colorbar(scatter, ax=ax)
    cbar.set_label('Readout detuning score')
    _save(fig, Path(out_path))


def plot_score_breakdown(df: pd.DataFrame, out_path: str | Path) -> None:
    top = df.head(10).copy().iloc[::-1]
    cols = [
        'total_score',
        'rule_margin_score',
        'robustness_score',
        'impedance_target_score',
        'resonator_target_score',
        'readout_detuning_score',
    ]
    labels = [
        'total',
        'rule margin',
        'robustness',
        'Z0 target',
        'f_r target',
        'detuning',
    ]
    fig, ax = plt.subplots(figsize=(8.2, 5.0))
    y = range(len(top))
    offsets = [-0.30, -0.18, -0.06, 0.06, 0.18, 0.30]
    for col, label, off in zip(cols, labels, offsets):
        ax.barh([yy + off for yy in y], top[col], height=0.10, label=label)
    ax.set_yticks(list(y))
    ax.set_yticklabels(top['candidate_id'].astype(str))
    ax.set_xlabel('Score / metric value')
    ax.set_ylabel('Candidate ID')
    ax.set_title('Top-10 score profile')
    ax.grid(True, axis='x', alpha=0.25)
    ax.legend(frameon=False, ncol=2, loc='lower right')
    _save(fig, Path(out_path))


def plot_robustness_histogram(df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax = plt.subplots(figsize=(6.6, 4.4))
    ax.hist(df['robustness_score'], bins=18, alpha=0.85, edgecolor='white')
    ax.axvline(df['robustness_score'].mean(), color='black', ls='--', lw=1.2, label=f"mean = {df['robustness_score'].mean():.3f}")
    ax.set_xlabel('Robustness score')
    ax.set_ylabel('Count')
    ax.set_title('Robustness under fabrication-like perturbations')
    ax.grid(True, alpha=0.25)
    ax.legend(frameon=False)
    _save(fig, Path(out_path))



def plot_scaling_overview(single_rects: list[Rect], tiled_rects: list[Rect], scaling_df: pd.DataFrame, out_path: str | Path) -> None:
    fig, axes = plt.subplots(1, 2, figsize=(12.8, 5.0))
    _draw_layout(axes[0], single_rects)
    axes[0].set_title('Single-cell abstraction')
    _draw_layout(axes[1], tiled_rects)
    axes[1].set_title('2×2 tiled abstraction')
    fig.suptitle('Scaling view: single-cell abstraction vs routed 2×2 tile', fontsize=13)
    _save(fig, Path(out_path))


def plot_scaling_metrics(scaling_df: pd.DataFrame, out_path: str | Path) -> None:
    fig, ax1 = plt.subplots(figsize=(7.4, 4.9))
    tiled = scaling_df[scaling_df['cells'] > 1].copy()
    x = tiled['tile_spacing_um']
    ax1.plot(x, tiled['routing_pressure_index'], marker='o', lw=2.2, label='routing pressure')
    ax1.plot(x, tiled['active_density'], marker='^', lw=2.0, label='active density')
    ax1.set_xlabel('Inter-cell spacing [µm]')
    ax1.set_ylabel('Routing pressure / density')
    ax1.grid(True, alpha=0.25)
    ax2 = ax1.twinx()
    ax2.plot(x, tiled['crowding_index'], marker='s', lw=2.0, color='tab:red', label='crowding index')
    ax2.plot(x, tiled['min_intercell_spacing_um'], marker='d', lw=1.8, color='tab:green', label='min inter-cell spacing')
    ax2.set_ylabel('Crowding / spacing [µm]')
    lines = ax1.get_lines() + ax2.get_lines()
    labels = [line.get_label() for line in lines]
    ax1.legend(lines, labels, frameon=False, loc='upper right', ncol=2)
    ax1.set_title('Scaling trade-off: spacing, crowding, routing pressure')
    _save(fig, Path(out_path))
