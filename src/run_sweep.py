from __future__ import annotations

import argparse
import itertools
import shutil
from pathlib import Path
from typing import Iterator

import pandas as pd
import yaml

CURRENT_DIR = Path(__file__).resolve().parent

from export_gds import export_layout
from layout_params import LayoutParams
from metrics import compute_surrogate_metrics
from plots import (
    plot_coupling_vs_gap,
    plot_cqed_design_map,
    plot_frequency_vs_length,
    plot_impedance_vs_geometry,
    plot_layout_examples,
    plot_robustness_histogram,
    plot_score_breakdown,
    plot_shunt_and_ec,
    plot_scaling_metrics,
    plot_scaling_overview,
)
from scaling import build_scaling_records, tile_layout
from ranking import rank_candidate
from robustness import assess_robustness
from rulecheck import run_rule_checks
from unit_cell import generate_unit_cell
from validate_results import build_sanity_checks


def _parameter_grid(raw_config: dict) -> Iterator[LayoutParams]:
    varying = {key: value for key, value in raw_config.items() if isinstance(value, list)}
    fixed = {key: value for key, value in raw_config.items() if not isinstance(value, list)}
    keys = list(varying.keys())
    for values in itertools.product(*(varying[key] for key in keys)):
        merged = dict(fixed)
        merged.update(dict(zip(keys, values)))
        yield LayoutParams.from_mapping(merged)


def _reset_output_dir(path: Path) -> None:
    if path.exists():
        shutil.rmtree(path)
    path.mkdir(parents=True, exist_ok=True)


def _select_representative_candidates(df: pd.DataFrame, designs: dict[int, dict]) -> list[dict]:
    valid = df[df['valid']].copy()
    invalid = df[~df['valid']].copy()

    selections: list[tuple[str, pd.Series]] = []

    def _pick(label: str, frame: pd.DataFrame, sort_cols: list[str], ascending: list[bool]) -> None:
        if frame.empty:
            return
        ordered = frame.sort_values(sort_cols, ascending=ascending)
        for _, row in ordered.iterrows():
            candidate_id = int(row['candidate_id'])
            if all(int(prev_row['candidate_id']) != candidate_id for _, prev_row in selections):
                selections.append((label, row))
                return

    _pick('Best overall', valid, ['rank'], [True])
    _pick('Most robust', valid, ['robustness_score', 'rank'], [False, True])
    _pick('Strongest coupling', valid, ['qubit_resonator_coupling_index', 'rank'], [False, True])
    _pick('Most transmon-like', valid, ['shunt_cap_index', 'rank'], [False, True])
    _pick('Best readout detuning', valid, ['readout_detuning_score', 'rank'], [False, True])
    _pick('Invalid example', invalid.assign(penalty=invalid['overlap_count'] + (invalid['min_spacing_found_um'] < invalid['min_spacing']).astype(int)), ['penalty', 'rank'], [True, True])

    representatives: list[dict] = []
    seen: set[int] = set()
    for label, row in selections:
        candidate_id = int(row['candidate_id'])
        if candidate_id in seen:
            continue
        candidate = designs[candidate_id].copy()
        candidate['rank'] = int(row['rank'])
        candidate['category'] = label
        representatives.append(candidate)
        seen.add(candidate_id)

    return representatives


def run(config_path: Path, output_dir: Path | None = None) -> None:
    repo_root = CURRENT_DIR.parent
    with config_path.open('r', encoding='utf-8') as handle:
        raw_config = yaml.safe_load(handle)

    records: list[dict] = []
    designs: dict[int, dict] = {}
    for candidate_id, params in enumerate(_parameter_grid(raw_config), start=1):
        rects = generate_unit_cell(params)
        checks = run_rule_checks(rects, params)
        metrics = compute_surrogate_metrics(rects, params, checks)
        robustness = assess_robustness(params, seed=candidate_id)

        record = {'candidate_id': candidate_id, **params.to_dict(), **checks, **metrics, **robustness}
        record.update(rank_candidate(record))
        records.append(record)
        designs[candidate_id] = {'candidate_id': candidate_id, 'rects': rects, **record}

    df = pd.DataFrame(records).sort_values(
        ['total_score', 'valid', 'rule_margin_score', 'robustness_score'],
        ascending=[False, False, False, False],
    ).reset_index(drop=True)
    df.insert(0, 'rank', range(1, len(df) + 1))

    results_root = output_dir if output_dir is not None else (repo_root / 'results')
    results_tables = results_root / 'tables'
    results_figures = results_root / 'figures'
    results_gds = results_root / 'gds'
    for path in (results_tables, results_figures, results_gds):
        _reset_output_dir(path)

    df.to_csv(results_tables / 'design_results.csv', index=False)
    df.head(10).to_csv(results_tables / 'top_designs.csv', index=False)

    summary = {
        'candidate_count': int(len(df)),
        'valid_count': int(df['valid'].sum()),
        'invalid_count': int((~df['valid']).sum()),
        'best_total_score': float(df.iloc[0]['total_score']),
        'best_resonator_freq_ghz': float(df.iloc[0]['quarterwave_freq_ghz']),
        'best_transmon_freq_proxy_ghz': float(df.iloc[0]['transmon_freq_proxy_ghz']),
        'best_detuning_ghz': float(df.iloc[0]['qubit_resonator_detuning_ghz']),
        'best_impedance_ohm': float(df.iloc[0]['cpw_impedance_ohm']),
        'best_candidate_id': int(df.iloc[0]['candidate_id']),
        'mean_robustness': float(df['robustness_score'].mean()),
        'mean_valid_ratio_under_perturbation': float(df['robustness_valid_ratio'].mean()),
    }
    pd.DataFrame([summary]).to_csv(results_tables / 'summary.csv', index=False)

    representative_candidates = _select_representative_candidates(df, designs)
    pd.DataFrame([{k: v for k, v in c.items() if k != 'rects'} for c in representative_candidates]).to_csv(results_tables / 'representative_designs.csv', index=False)

    plot_layout_examples(representative_candidates, results_figures / 'layout_examples.png')
    plot_frequency_vs_length(df, results_figures / 'frequency_vs_length.png')
    plot_impedance_vs_geometry(df, results_figures / 'impedance_vs_geometry.png')
    plot_coupling_vs_gap(df, results_figures / 'coupling_vs_gap.png')
    plot_shunt_and_ec(df, results_figures / 'shunt_and_ec_vs_geometry.png')
    plot_cqed_design_map(df, results_figures / 'cqed_design_map.png')
    plot_robustness_histogram(df, results_figures / 'robustness_histogram.png')
    plot_score_breakdown(df, results_figures / 'score_breakdown_top10.png')

    best_rects = designs[int(df.iloc[0]['candidate_id'])]['rects']
    scaling_records = build_scaling_records(best_rects)
    scaling_df = pd.DataFrame([r.__dict__ for r in scaling_records])
    scaling_df.to_csv(results_tables / 'scaling_summary.csv', index=False)
    tile_rects = tile_layout(best_rects, 2, 2, spacing_um=220.0)
    plot_scaling_overview(best_rects, tile_rects, scaling_df, results_figures / 'scaling_overview.png')
    plot_scaling_metrics(scaling_df, results_figures / 'scaling_metrics.png')

    sanity_checks = build_sanity_checks(df, results_figures)
    sanity_checks.to_csv(results_tables / 'sanity_checks.csv', index=False)

    best_id = int(df.iloc[0]['candidate_id'])
    export_layout(designs[best_id]['rects'], results_gds, stem='best_design')

    print(f'Generated {len(df)} candidates')
    print(f'Valid candidates: {int(df["valid"].sum())}')
    print(f'Invalid candidates: {int((~df["valid"]).sum())}')
    print(
        'Best candidate: '
        f'#{best_id}  score={df.iloc[0]["total_score"]:.4f}  '
        f'f_r={df.iloc[0]["quarterwave_freq_ghz"]:.3f} GHz  ' +
        f'f_q*={df.iloc[0]["transmon_freq_proxy_ghz"]:.3f} GHz  '
        f'Z0={df.iloc[0]["cpw_impedance_ohm"]:.2f} ohm'
    )


def main() -> None:
    parser = argparse.ArgumentParser(description='Run the quantum-device-inspired layout sweep.')
    parser.add_argument('--config', default='config/sweep_quick.yaml', help='Path to the YAML config file')
    parser.add_argument('--output-dir', default='results', help='Directory where results will be written')
    args = parser.parse_args()

    config_path = Path(args.config)
    if not config_path.is_absolute():
        config_path = CURRENT_DIR.parent / config_path
    output_dir = Path(args.output_dir)
    if not output_dir.is_absolute():
        output_dir = CURRENT_DIR.parent / output_dir
    run(config_path, output_dir=output_dir)


if __name__ == '__main__':
    main()
