from __future__ import annotations

from geometry import bounding_box
from layout_params import LayoutParams
from primitives import Rect


def _xmon_pad(name_prefix: str, x0: float, y0: float, pad_w: float, pad_h: float, arm_w: float, arm_len: float, *, net: str) -> list[Rect]:
    """Build a simple Xmon-like island from a body, arms, and widened tips.

    The geometry is still an axis-aligned abstraction, but it reads more like a planar
    superconducting qubit island than a single large rectangle.
    """
    cx = x0 + 0.5 * pad_w
    cy = y0 + 0.5 * pad_h
    body_w = max(0.34 * pad_w, arm_w * 2.3)
    body_h = max(0.34 * pad_h, arm_w * 2.3)
    tip_w = max(1.45 * arm_w, 0.18 * pad_w)
    tip_h = max(1.45 * arm_w, 0.18 * pad_h)

    body = Rect(f"{name_prefix}_body", 'pad', cx - body_w / 2.0, cy - body_h / 2.0, body_w, body_h, net=net)
    north_arm = Rect(f"{name_prefix}_north_arm", 'pad', cx - arm_w / 2.0, cy + body_h / 2.0, arm_w, arm_len, net=net)
    south_arm = Rect(f"{name_prefix}_south_arm", 'pad', cx - arm_w / 2.0, cy - body_h / 2.0 - arm_len, arm_w, arm_len, net=net)
    east_arm = Rect(f"{name_prefix}_east_arm", 'pad', cx + body_w / 2.0, cy - arm_w / 2.0, arm_len, arm_w, net=net)
    west_arm = Rect(f"{name_prefix}_west_arm", 'pad', cx - body_w / 2.0 - arm_len, cy - arm_w / 2.0, arm_len, arm_w, net=net)

    north_tip = Rect(f"{name_prefix}_north_tip", 'pad', cx - tip_w / 2.0, north_arm.y2 - 0.35 * tip_h, tip_w, tip_h, net=net)
    south_tip = Rect(f"{name_prefix}_south_tip", 'pad', cx - tip_w / 2.0, south_arm.y - 0.65 * tip_h, tip_w, tip_h, net=net)
    east_tip = Rect(f"{name_prefix}_east_tip", 'pad', east_arm.x2 - 0.35 * tip_w, cy - tip_h / 2.0, tip_w, tip_h, net=net)
    west_tip = Rect(f"{name_prefix}_west_tip", 'pad', west_arm.x - 0.65 * tip_w, cy - tip_h / 2.0, tip_w, tip_h, net=net)

    return [body, north_arm, south_arm, east_arm, west_arm, north_tip, south_tip, east_tip, west_tip]


def _meander_resonator(params: LayoutParams, start_x: float, base_y: float) -> list[Rect]:
    """Build a longer multi-section meander resonator using only rectangles."""
    seg = params.cpw_width
    turn_h = max(44.0, 3.2 * seg)
    runs = [0.22, 0.18, 0.20, 0.16, 0.24]
    run_lengths = [max(90.0, frac * params.resonator_length) for frac in runs]
    total = sum(run_lengths)
    scale = params.resonator_length / total
    run_lengths = [rl * scale for rl in run_lengths]

    pieces: list[Rect] = []
    x = start_x
    y = base_y
    direction = 1.0
    for idx, rl in enumerate(run_lengths, start=1):
        rx = x if direction > 0 else x - rl + seg
        pieces.append(Rect(f'resonator_run_{idx}', 'trace', rx, y, rl, seg, net='resonator'))
        x = rx + rl - seg if direction > 0 else rx
        if idx != len(run_lengths):
            pieces.append(Rect(f'resonator_turn_{idx}', 'trace', x, y - turn_h, seg, turn_h + seg, net='resonator'))
            y -= turn_h
            direction *= -1.0
    return pieces


def _claw_coupler(params: LayoutParams, anchor_x: float, pad_top: float, resonator_y: float) -> list[Rect]:
    """Build a simple claw-like coupler.

    Two tines partly wrap the resonator edge; the geometry is still schematic but more
    recognisable than a single coupling bar.
    """
    stem_h = max(26.0, resonator_y - (pad_top + params.coupler_gap) - 22.0)
    stem = Rect('coupler_stem', 'trace', anchor_x, pad_top + params.coupler_gap, params.cpw_width, stem_h, net='resonator')
    claw_y = stem.y2 - params.cpw_width
    tine_len = max(26.0, 2.0 * params.cpw_width)
    wrap_gap = max(8.0, 0.75 * params.coupler_gap)
    left_tine = Rect('coupler_tine_left', 'trace', anchor_x - tine_len, claw_y, tine_len, params.cpw_width, net='resonator')
    right_tine = Rect('coupler_tine_right', 'trace', anchor_x + params.cpw_width + wrap_gap, claw_y, tine_len, params.cpw_width, net='resonator')
    left_drop = Rect('coupler_left_drop', 'trace', left_tine.x, claw_y - 1.5 * params.cpw_width, params.cpw_width, 1.5 * params.cpw_width, net='resonator')
    right_drop = Rect('coupler_right_drop', 'trace', right_tine.x2 - params.cpw_width, claw_y - 1.5 * params.cpw_width, params.cpw_width, 1.5 * params.cpw_width, net='resonator')
    return [stem, left_tine, right_tine, left_drop, right_drop]


def generate_unit_cell(params: LayoutParams) -> list[Rect]:
    """Generate a planar superconducting-circuit-inspired unit cell in µm.

    This is intentionally a *structured layout abstraction*: it borrows visual ideas from
    Xmon/claw/readout layouts, but it is not meant to be realistic chip CAD.
    """
    arm_w = max(params.min_width, 0.20 * min(params.pad_width, params.pad_height))
    arm_len = 0.34 * max(params.pad_width, params.pad_height)
    left_x = arm_len + 35.0
    base_y = arm_len + 45.0
    right_x = left_x + params.pad_width + params.pad_gap

    left_pad = _xmon_pad('left_pad', left_x, base_y, params.pad_width, params.pad_height, arm_w, arm_len, net='transmon')
    right_pad = _xmon_pad('right_pad', right_x, base_y, params.pad_width, params.pad_height, arm_w, arm_len, net='transmon')

    jj_w = max(2.0, 0.18 * params.pad_gap)
    jj_h = max(2.0, 0.10 * params.pad_height)
    jj = Rect('junction_placeholder', 'marker', left_x + params.pad_width + 0.5 * (params.pad_gap - jj_w), base_y + 0.5 * (params.pad_height - jj_h), jj_w, jj_h, checked=False)

    pad_top = max(r.y2 for r in right_pad)
    resonator_base_y = pad_top + params.coupler_gap + params.coupling_finger_length + 60.0
    resonator_start_x = right_x + 0.12 * params.pad_width
    resonator = _meander_resonator(params, resonator_start_x, resonator_base_y)

    claw_anchor_x = right_x + params.pad_width + arm_len - 0.45 * params.cpw_width
    claw = _claw_coupler(params, claw_anchor_x, pad_top, resonator_base_y)

    # Feedline above the resonator with explicit port markers.
    feed_y = resonator_base_y + params.feedline_gap + 2.8 * params.cpw_width
    feed_x = resonator_start_x + 0.08 * params.resonator_length
    feed_len = 0.62 * params.resonator_length
    feed_main = Rect('feedline_main', 'trace', feed_x, feed_y, feed_len, params.cpw_width, net='feedline')
    feed_port_l = Rect('feedline_port_left', 'marker', feed_x - 18.0, feed_y - 0.5 * params.cpw_width, 18.0, 2.0 * params.cpw_width, checked=False)
    feed_port_r = Rect('feedline_port_right', 'marker', feed_x + feed_len, feed_y - 0.5 * params.cpw_width, 18.0, 2.0 * params.cpw_width, checked=False)

    active = [*left_pad, *right_pad, *resonator, *claw, feed_main]
    min_x, min_y, max_x, max_y = bounding_box(active)
    keepout_margin = max(4.0 * params.min_spacing, 7.0 * params.cpw_gap)
    keepout = Rect('keepout', 'keepout', min_x - keepout_margin, min_y - keepout_margin, (max_x - min_x) + 2 * keepout_margin, (max_y - min_y) + 2 * keepout_margin, checked=False)

    return [*left_pad, *right_pad, jj, *resonator, *claw, feed_main, feed_port_l, feed_port_r, keepout]
