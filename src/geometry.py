from __future__ import annotations

from itertools import combinations
from math import inf
from typing import Iterable, Iterator, Sequence

from primitives import Rect


def overlap_area(a: Rect, b: Rect) -> float:
    """Return overlap area in µm² for two rectangles."""
    dx = min(a.x2, b.x2) - max(a.x, b.x)
    dy = min(a.y2, b.y2) - max(a.y, b.y)
    if dx <= 0.0 or dy <= 0.0:
        return 0.0
    return dx * dy


def rect_distance(a: Rect, b: Rect) -> float:
    """Return minimum edge-to-edge distance in µm.

    If rectangles overlap, the returned distance is zero.
    """
    dx = max(a.x - b.x2, b.x - a.x2, 0.0)
    dy = max(a.y - b.y2, b.y - a.y2, 0.0)
    if dx == 0.0:
        return dy
    if dy == 0.0:
        return dx
    return (dx * dx + dy * dy) ** 0.5


def bounding_box(rects: Iterable[Rect]) -> tuple[float, float, float, float]:
    rect_list = list(rects)
    if not rect_list:
        raise ValueError('bounding_box() requires at least one rectangle')
    return (
        min(r.x for r in rect_list),
        min(r.y for r in rect_list),
        max(r.x2 for r in rect_list),
        max(r.y2 for r in rect_list),
    )


def bounding_area(rects: Iterable[Rect]) -> float:
    min_x, min_y, max_x, max_y = bounding_box(rects)
    return (max_x - min_x) * (max_y - min_y)


def total_area(rects: Iterable[Rect]) -> float:
    return sum(r.area for r in rects)


def unique_pairs(rects: Sequence[Rect]) -> Iterator[tuple[Rect, Rect]]:
    yield from combinations(rects, 2)


def share_net(a: Rect, b: Rect) -> bool:
    return a.net is not None and a.net == b.net


def min_pairwise_distance(rects: Sequence[Rect], *, ignore_same_net: bool = True) -> float:
    best = inf
    for a, b in unique_pairs(rects):
        if ignore_same_net and share_net(a, b):
            continue
        best = min(best, rect_distance(a, b))
    return 0.0 if best is inf else best
