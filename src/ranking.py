from __future__ import annotations

COMPONENT_WEIGHTS = {
    'valid_score': 0.20,
    'rule_margin_score': 0.15,
    'robustness_score': 0.16,
    'impedance_target_score': 0.12,
    'resonator_target_score': 0.10,
    'transmon_frequency_score': 0.08,
    'readout_detuning_score': 0.08,
    'coupling_window_score': 0.05,
    'shunt_cap_score': 0.03,
    'crosstalk_score': 0.02,
    'area_efficiency_score': 0.01,
}


def rank_candidate(row: dict[str, float | bool]) -> dict[str, float]:
    """Return weighted component contributions and total score.

    The weighting intentionally rewards three layers at once:
    - geometric validity and robustness,
    - microwave/readout compatibility,
    - light transmon / circuit-QED plausibility proxies.
    """
    values = {
        'valid_score': 1.0 if bool(row['valid']) else 0.0,
        'rule_margin_score': float(row['rule_margin_score']),
        'robustness_score': float(row['robustness_score']),
        'impedance_target_score': float(row['impedance_target_score']),
        'resonator_target_score': float(row['resonator_target_score']),
        'transmon_frequency_score': float(row['transmon_frequency_score']),
        'readout_detuning_score': float(row['readout_detuning_score']),
        'coupling_window_score': float(row['coupling_window_score']),
        'shunt_cap_score': float(row['shunt_cap_score']),
        'crosstalk_score': float(row['crosstalk_score']),
        'area_efficiency_score': float(row['area_efficiency_score']),
    }
    weighted = {f'weighted_{key}': round(values[key] * weight, 4) for key, weight in COMPONENT_WEIGHTS.items()}
    weighted['total_score'] = round(sum(weighted.values()), 4)
    return weighted
