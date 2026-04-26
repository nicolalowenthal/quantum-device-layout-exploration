from __future__ import annotations

from geometry import overlap_area, rect_distance, share_net, unique_pairs
from layout_params import LayoutParams
from primitives import Rect


def run_rule_checks(rects: list[Rect], params: LayoutParams) -> dict[str, float | bool]:
    """Run geometry checks on electrically active shapes.

    The checks are intentionally simple but strict enough to make the design-space sweep
    meaningful.  Shapes with ``checked=False`` are ignored.
    """
    active = [r for r in rects if r.checked and r.kind in {'pad', 'trace'}]
    keepout = next((r for r in rects if r.kind == 'keepout'), None)

    min_feature = min(min(r.w, r.h) for r in active)
    min_width_ok = min_feature >= params.min_width

    min_spacing_found = float('inf')
    overlap_count = 0
    touching_same_net = 0
    for a, b in unique_pairs(active):
        if share_net(a, b):
            if overlap_area(a, b) > 0.0 or rect_distance(a, b) == 0.0:
                touching_same_net += 1
            continue
        overlap = overlap_area(a, b)
        if overlap > 0.0:
            overlap_count += 1
            min_spacing_found = 0.0
            continue
        min_spacing_found = min(min_spacing_found, rect_distance(a, b))

    if min_spacing_found == float('inf'):
        min_spacing_found = 0.0

    min_spacing_ok = min_spacing_found >= params.min_spacing

    keepout_ok = True
    if keepout is not None:
        for r in active:
            if r.x < keepout.x or r.y < keepout.y or r.x2 > keepout.x2 or r.y2 > keepout.y2:
                keepout_ok = False
                break

    width_margin = (min_feature - params.min_width) / params.min_width
    spacing_margin = (min_spacing_found - params.min_spacing) / params.min_spacing
    rule_margin = min(width_margin, spacing_margin)
    rule_margin_score = max(0.0, min(1.0, 0.5 + 0.5 * rule_margin))
    crowding_score = max(0.0, min(1.0, min_spacing_found / (3.0 * params.min_spacing)))

    return {
        'valid': bool(min_width_ok and min_spacing_ok and keepout_ok and overlap_count == 0),
        'min_width_ok': min_width_ok,
        'min_spacing_ok': min_spacing_ok,
        'overlap_ok': overlap_count == 0,
        'keepout_ok': keepout_ok,
        'min_width_found_um': round(min_feature, 4),
        'min_spacing_found_um': round(min_spacing_found, 4),
        'overlap_count': overlap_count,
        'touching_same_net_count': touching_same_net,
        'rule_margin_score': round(rule_margin_score, 4),
        'crowding_score': round(crowding_score, 4),
    }
