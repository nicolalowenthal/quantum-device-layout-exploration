from __future__ import annotations

from pathlib import Path

import pandas as pd


def _is_strictly_decreasing(values: list[float]) -> bool:
    return all(a > b for a, b in zip(values, values[1:]))


def _is_strictly_increasing(values: list[float]) -> bool:
    return all(a < b for a, b in zip(values, values[1:]))


def build_sanity_checks(df: pd.DataFrame, figures_dir: Path) -> pd.DataFrame:
    checks: list[dict[str, str | bool | float]] = []

    freq_means = df.groupby('resonator_length', as_index=False)['quarterwave_freq_ghz'].mean().sort_values('resonator_length')
    checks.append({
        'check': 'frequency decreases with resonator length',
        'passed': _is_strictly_decreasing(freq_means['quarterwave_freq_ghz'].tolist()),
        'details': ', '.join(f"{x:.0f}→{y:.3f}" for x, y in zip(freq_means['resonator_length'], freq_means['quarterwave_freq_ghz'])),
    })

    coupling_means = df.groupby('coupler_gap', as_index=False)['qubit_resonator_coupling_index'].mean().sort_values('coupler_gap')
    checks.append({
        'check': 'coupling decreases with coupler gap',
        'passed': _is_strictly_decreasing(coupling_means['qubit_resonator_coupling_index'].tolist()),
        'details': ', '.join(f"{x:.0f}→{y:.3f}" for x, y in zip(coupling_means['coupler_gap'], coupling_means['qubit_resonator_coupling_index'])),
    })

    shunt_means = df.assign(pad_area=df['pad_width'] * df['pad_height']).groupby('pad_area', as_index=False).agg(
        shunt_cap_index=('shunt_cap_index', 'mean'),
        ec_proxy_ghz=('ec_proxy_ghz', 'mean'),
    ).sort_values('pad_area')
    checks.append({
        'check': 'shunt capacitance increases with pad area',
        'passed': _is_strictly_increasing(shunt_means['shunt_cap_index'].tolist()),
        'details': ', '.join(f"{x:.0f}→{y:.1f}" for x, y in zip(shunt_means['pad_area'], shunt_means['shunt_cap_index'])),
    })
    checks.append({
        'check': 'charging energy proxy decreases with pad area',
        'passed': _is_strictly_decreasing(shunt_means['ec_proxy_ghz'].tolist()),
        'details': ', '.join(f"{x:.0f}→{y:.3f}" for x, y in zip(shunt_means['pad_area'], shunt_means['ec_proxy_ghz'])),
    })

    for cpw_gap, subset in sorted(df.groupby('cpw_gap')):
        grouped = subset.groupby('cpw_width', as_index=False)['cpw_impedance_ohm'].mean().sort_values('cpw_width')
        checks.append({
            'check': f'impedance decreases with width at gap {cpw_gap:.0f} µm',
            'passed': _is_strictly_decreasing(grouped['cpw_impedance_ohm'].tolist()),
            'details': ', '.join(f"{x:.0f}→{y:.2f}" for x, y in zip(grouped['cpw_width'], grouped['cpw_impedance_ohm'])),
        })

    best = df.iloc[0]
    checks.append({
        'check': 'best candidate is geometrically valid',
        'passed': bool(best['valid']),
        'details': f"candidate #{int(best['candidate_id'])}, score={best['total_score']:.4f}",
    })
    checks.append({
        'check': 'best impedance is near 50 ohm',
        'passed': 45.0 <= float(best['cpw_impedance_ohm']) <= 55.0,
        'details': f"Z0={best['cpw_impedance_ohm']:.2f} Ω",
    })
    checks.append({
        'check': 'best resonator frequency is in target readout band',
        'passed': 5.5 <= float(best['quarterwave_freq_ghz']) <= 7.5,
        'details': f"f_r={best['quarterwave_freq_ghz']:.3f} GHz",
    })
    checks.append({
        'check': 'best transmon proxy frequency is in plausible range',
        'passed': 4.0 <= float(best['transmon_freq_proxy_ghz']) <= 6.5,
        'details': f"f_q*={best['transmon_freq_proxy_ghz']:.3f} GHz",
    })
    checks.append({
        'check': 'best candidate has positive qubit-resonator detuning',
        'passed': float(best['qubit_resonator_detuning_ghz']) > 0.0,
        'details': f"Δ={best['qubit_resonator_detuning_ghz']:.3f} GHz",
    })

    expected_figures = [
        'layout_examples.png',
        'frequency_vs_length.png',
        'impedance_vs_geometry.png',
        'coupling_vs_gap.png',
        'shunt_and_ec_vs_geometry.png',
        'cqed_design_map.png',
        'robustness_histogram.png',
        'score_breakdown_top10.png',
        'scaling_overview.png',
        'scaling_metrics.png',
    ]
    for figure_name in expected_figures:
        figure_path = figures_dir / figure_name
        checks.append({
            'check': f'figure exists: {figure_name}',
            'passed': figure_path.exists() and figure_path.stat().st_size > 10_000,
            'details': str(figure_path.stat().st_size if figure_path.exists() else 0),
        })

    return pd.DataFrame(checks)
