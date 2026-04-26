from __future__ import annotations

from geometry import bounding_area, total_area
from layout_params import LayoutParams
from primitives import Rect
from theory import (
    anharmonicity_proxy_ghz,
    bounded_window_score,
    cpw_characteristic_impedance,
    ec_proxy_ghz,
    effective_permittivity,
    near_target_score,
    normalized_coupling_index,
    quarter_wave_resonator_frequency_ghz,
    saturating_high_score,
    shunt_capacitance_index,
    transmon_frequency_proxy_ghz,
)


READOUT_RESONATOR_TARGET_GHZ = 6.5
READOUT_RESONATOR_TOL_GHZ = 0.9
READOUT_DETUNING_WINDOW_GHZ = (0.7, 2.5)
READOUT_DETUNING_EDGE_GHZ = 0.5


def compute_surrogate_metrics(rects: list[Rect], params: LayoutParams, checks: dict[str, float | bool]) -> dict[str, float]:
    """Compute theory-informed surrogate metrics.

    These outputs are intentionally framed as design-trend indicators, not calibrated device
    predictions.  The goal is to compare candidate layouts in a reproducible and physically
    sensible way while exposing a few ideas that matter in superconducting qubit chips:

    - transmon shunt-capacitance trends
    - resonator-frequency trends from λ/4 geometry
    - coupler-spacing trends
    - circuit-QED style detuning between a qubit-like mode and a readout resonator
    """
    active = [r for r in rects if r.kind != 'keepout']
    total_active_area = total_area(active)
    bbox_area = bounding_area(active)
    compactness = total_active_area / bbox_area if bbox_area else 0.0

    epsilon_eff = effective_permittivity(params.substrate_epsilon_r)
    z0_ohm = cpw_characteristic_impedance(params.cpw_width, params.cpw_gap, epsilon_eff)
    f_res_ghz = quarter_wave_resonator_frequency_ghz(params.resonator_length, epsilon_eff)

    shunt_index = shunt_capacitance_index(params.pad_width, params.pad_height, params.pad_gap)
    ec_proxy = ec_proxy_ghz(shunt_index)
    f_qubit_proxy = transmon_frequency_proxy_ghz(ec_proxy)
    anharmonicity_proxy = anharmonicity_proxy_ghz(ec_proxy)

    qubit_resonator_coupling = normalized_coupling_index(
        params.coupling_finger_length,
        params.cpw_width,
        params.coupler_gap,
    )
    feedline_coupling = normalized_coupling_index(
        params.resonator_length * 0.60,
        params.cpw_width,
        params.feedline_gap,
        reference_gap_um=24.0,
    )
    crosstalk_risk = min(1.0, 0.38 * feedline_coupling)

    detuning_ghz = f_res_ghz - f_qubit_proxy

    impedance_target_score = near_target_score(z0_ohm, target=50.0, tolerance=8.0)
    resonator_target_score = near_target_score(f_res_ghz, target=READOUT_RESONATOR_TARGET_GHZ, tolerance=READOUT_RESONATOR_TOL_GHZ)
    coupling_window_score = near_target_score(qubit_resonator_coupling, target=1.0, tolerance=0.35)
    shunt_cap_score = saturating_high_score(shunt_index, knee=900.0)
    crosstalk_score = max(0.0, 1.0 - crosstalk_risk)
    area_efficiency_score = max(0.0, min(1.0, 1.5 * compactness))

    # A light circuit-QED-inspired score: prefer a readout resonator above the qubit-like mode
    # with a moderate positive detuning instead of near-resonance or extreme separation.
    readout_detuning_score = bounded_window_score(
        detuning_ghz,
        low=READOUT_DETUNING_WINDOW_GHZ[0],
        high=READOUT_DETUNING_WINDOW_GHZ[1],
        edge_tolerance=READOUT_DETUNING_EDGE_GHZ,
    ) if detuning_ghz > 0.0 else 0.0

    # We reward qubit-like frequencies that stay in a broadly transmon-like range rather than
    # very low or very high proxy values.
    transmon_frequency_score = bounded_window_score(
        f_qubit_proxy,
        low=4.0,
        high=6.5,
        edge_tolerance=0.8,
    )

    return {
        'total_area_um2': round(total_active_area, 4),
        'bounding_box_area_um2': round(bbox_area, 4),
        'compactness_score': round(compactness, 4),
        'epsilon_eff': round(epsilon_eff, 4),
        'cpw_impedance_ohm': round(z0_ohm, 4),
        'quarterwave_freq_ghz': round(f_res_ghz, 4),
        'shunt_cap_index': round(shunt_index, 4),
        'ec_proxy_ghz': round(ec_proxy, 4),
        'transmon_freq_proxy_ghz': round(f_qubit_proxy, 4),
        'anharmonicity_proxy_ghz': round(anharmonicity_proxy, 4),
        'qubit_resonator_detuning_ghz': round(detuning_ghz, 4),
        'qubit_resonator_coupling_index': round(qubit_resonator_coupling, 4),
        'feedline_coupling_index': round(feedline_coupling, 4),
        'crosstalk_risk_proxy': round(crosstalk_risk, 4),
        'impedance_target_score': round(impedance_target_score, 4),
        'resonator_target_score': round(resonator_target_score, 4),
        'coupling_window_score': round(coupling_window_score, 4),
        'transmon_frequency_score': round(transmon_frequency_score, 4),
        'readout_detuning_score': round(readout_detuning_score, 4),
        'shunt_cap_score': round(shunt_cap_score, 4),
        'crosstalk_score': round(crosstalk_score, 4),
        'area_efficiency_score': round(area_efficiency_score, 4),
    }
