from __future__ import annotations

import random

from layout_params import LayoutParams
from rulecheck import run_rule_checks
from unit_cell import generate_unit_cell

PERTURB_SCALE_UM = {
    'pad_width': 6.0,
    'pad_height': 6.0,
    'pad_gap': 4.0,
    'resonator_length': 140.0,
    'cpw_width': 1.8,
    'cpw_gap': 1.8,
    'coupler_gap': 3.0,
    'feedline_gap': 3.0,
}


def _perturb_value(value: float, sigma_um: float, rng: random.Random, fabrication_sigma: float) -> float:
    return max(value + rng.gauss(0.0, fabrication_sigma * sigma_um), 1.0)


def assess_robustness(params: LayoutParams, seed: int) -> dict[str, float]:
    """Estimate how sensitive a candidate is to fabrication-like perturbations."""
    rng = random.Random(seed)
    valid_count = 0
    margin_sum = 0.0

    for _ in range(params.robustness_trials):
        trial_mapping = params.to_dict()
        for field_name, sigma_um in PERTURB_SCALE_UM.items():
            trial_mapping[field_name] = _perturb_value(float(trial_mapping[field_name]), sigma_um, rng, params.fabrication_bias_sigma)
        trial = LayoutParams.from_mapping(trial_mapping)
        checks = run_rule_checks(generate_unit_cell(trial), trial)
        valid_count += int(bool(checks['valid']))
        margin_sum += float(checks['rule_margin_score'])

    valid_ratio = valid_count / params.robustness_trials
    mean_margin = margin_sum / params.robustness_trials
    robustness_score = 0.70 * valid_ratio + 0.30 * mean_margin
    return {
        'robustness_valid_ratio': round(valid_ratio, 4),
        'robustness_mean_margin': round(mean_margin, 4),
        'robustness_score': round(robustness_score, 4),
    }
