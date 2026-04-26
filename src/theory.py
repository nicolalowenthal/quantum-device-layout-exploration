from __future__ import annotations

from math import exp, pi, sqrt

from scipy.special import ellipk

C0 = 299_792_458.0
DEFAULT_EJ_GHZ = 14.0


def effective_permittivity(epsilon_r: float = 11.45) -> float:
    """Approximate CPW effective permittivity.

    For a simple first-pass planar estimate we use the common air/substrate average.
    """
    if epsilon_r <= 0.0:
        raise ValueError('epsilon_r must be positive')
    return 0.5 * (1.0 + epsilon_r)


def cpw_characteristic_impedance(width_um: float, gap_um: float, epsilon_eff: float) -> float:
    """Approximate zero-thickness CPW characteristic impedance in ohms.

    Uses the standard conformal-mapping expression:
        Z0 = 30π / sqrt(ε_eff) * K(k') / K(k)
    with k = w / (w + 2s).
    """
    if width_um <= 0.0 or gap_um <= 0.0 or epsilon_eff <= 0.0:
        raise ValueError('width_um, gap_um, and epsilon_eff must be positive')
    k = width_um / (width_um + 2.0 * gap_um)
    k = min(max(k, 1e-6), 1.0 - 1e-6)
    kp = sqrt(1.0 - k * k)
    return (30.0 * pi / sqrt(epsilon_eff)) * (ellipk(kp * kp) / ellipk(k * k))


def quarter_wave_resonator_frequency_ghz(length_um: float, epsilon_eff: float) -> float:
    """Fundamental λ/4 resonator frequency in GHz."""
    if length_um <= 0.0 or epsilon_eff <= 0.0:
        raise ValueError('length_um and epsilon_eff must be positive')
    return C0 / (4.0 * length_um * 1e-6 * sqrt(epsilon_eff)) / 1e9


def shunt_capacitance_index(pad_width_um: float, pad_height_um: float, pad_gap_um: float) -> float:
    """Relative shunt-capacitance index.

    This is a geometry-only proxy: larger pads and smaller gaps produce a larger effective
    capacitance, which is directionally consistent with transmon design intuition.
    """
    if min(pad_width_um, pad_height_um, pad_gap_um) <= 0.0:
        raise ValueError('pad dimensions and pad gap must be positive')
    pad_area = pad_width_um * pad_height_um
    fringe_term = 0.35 * (pad_width_um + pad_height_um)
    return (pad_area + fringe_term) / (pad_gap_um + 8.0)


def ec_proxy_ghz(shunt_index: float, reference_index: float = 1400.0) -> float:
    """Simple charging-energy proxy in GHz.

    It scales inversely with the shunt-capacitance index, consistent with E_C ∝ 1/C.
    It is explicitly a design-trend proxy, not a calibrated device prediction.
    """
    if shunt_index <= 0.0 or reference_index <= 0.0:
        raise ValueError('shunt_index and reference_index must be positive')
    return 0.32 * reference_index / shunt_index


def transmon_frequency_proxy_ghz(ec_proxy_ghz_value: float, ej_ghz: float = DEFAULT_EJ_GHZ) -> float:
    """Transmon-like f01 proxy in GHz.

    Uses the common first-order approximation
        f01 ≈ sqrt(8 E_J E_C) - E_C
    with a fixed E_J and the geometry-driven E_C proxy.  The result is used only as a
    *directional* estimate to reason about qubit/resonator detuning in a circuit-QED style
    workflow.
    """
    if ec_proxy_ghz_value <= 0.0 or ej_ghz <= 0.0:
        raise ValueError('ec_proxy_ghz_value and ej_ghz must be positive')
    return sqrt(8.0 * ej_ghz * ec_proxy_ghz_value) - ec_proxy_ghz_value


def anharmonicity_proxy_ghz(ec_proxy_ghz_value: float) -> float:
    """Very light transmon anharmonicity proxy.

    In the transmon limit the anharmonicity magnitude is approximately E_C.  We return the
    positive magnitude here because it is easier to interpret in plots and tables.
    """
    if ec_proxy_ghz_value <= 0.0:
        raise ValueError('ec_proxy_ghz_value must be positive')
    return ec_proxy_ghz_value


def normalized_coupling_index(finger_length_um: float, trace_width_um: float, gap_um: float, *, reference_gap_um: float = 16.0) -> float:
    """Directional geometric coupling proxy.

    The index increases with overlap/trace scale and decreases with separation. The gap
    dependence is exponential to avoid unrealistically flat behaviour.
    """
    if min(finger_length_um, trace_width_um, gap_um, reference_gap_um) <= 0.0:
        raise ValueError('all coupling-index arguments must be positive')
    raw = (finger_length_um / 80.0) * (trace_width_um / 14.0) * exp(-(gap_um - reference_gap_um) / 10.0)
    return max(0.0, raw)


def near_target_score(value: float, target: float, tolerance: float) -> float:
    if tolerance <= 0.0:
        raise ValueError('tolerance must be positive')
    deviation = abs(value - target) / tolerance
    return max(0.0, exp(-0.5 * deviation * deviation))


def bounded_window_score(value: float, low: float, high: float, edge_tolerance: float) -> float:
    """High score inside a preferred window and smoothly decreasing score outside it."""
    if not low < high:
        raise ValueError('low must be smaller than high')
    if edge_tolerance <= 0.0:
        raise ValueError('edge_tolerance must be positive')
    if low <= value <= high:
        return 1.0
    if value < low:
        return near_target_score(value, low, edge_tolerance)
    return near_target_score(value, high, edge_tolerance)


def saturating_high_score(value: float, knee: float) -> float:
    if knee <= 0.0:
        raise ValueError('knee must be positive')
    return max(0.0, min(1.0, 1.0 - exp(-value / knee)))
