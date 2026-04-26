from __future__ import annotations

from dataclasses import dataclass
from math import inf

from geometry import bounding_box, overlap_area, rect_distance, total_area
from primitives import Rect


@dataclass(frozen=True)
class ScalingRecord:
    tile_label: str
    cells: int
    tile_spacing_um: float
    width_um: float
    height_um: float
    area_um2: float
    active_density: float
    min_intercell_spacing_um: float
    row_bus_length_um: float
    column_bus_length_um: float
    routing_pressure_index: float
    crowding_index: float


def _copy_rect(rect: Rect, dx: float, dy: float, suffix: str) -> Rect:
    return Rect(f"{rect.name}_{suffix}", rect.kind, rect.x + dx, rect.y + dy, rect.w, rect.h, net=rect.net, checked=rect.checked)


def _cell_pitch(rects: list[Rect], spacing_um: float) -> tuple[float, float, float, float, float, float]:
    active = [r for r in rects if r.kind != 'keepout']
    min_x, min_y, max_x, max_y = bounding_box(active)
    cell_w = max_x - min_x
    cell_h = max_y - min_y
    return min_x, min_y, cell_w, cell_h, cell_w + spacing_um, cell_h + spacing_um


def _feedline_span(rects: list[Rect]) -> tuple[float, float, float]:
    feed = next(r for r in rects if r.name.startswith('feedline_main'))
    return feed.x, feed.x2, feed.centre_y


def tile_layout(rects: list[Rect], rows: int, cols: int, spacing_um: float) -> list[Rect]:
    """Build a small tiled layout with simple row buses and connector stubs.

    This is still an abstraction, but it turns the scaling view into a layout problem with
    actual routing pressure and crowding instead of only duplicated cells.
    """
    active = [r for r in rects if r.kind != 'keepout']
    min_x, min_y, cell_w, cell_h, pitch_x, pitch_y = _cell_pitch(rects, spacing_um)
    feed_x0, feed_x1, feed_y = _feedline_span(rects)

    tiled: list[Rect] = []
    row_bus_y = feed_y + 48.0
    bus_w = next(r for r in rects if r.name.startswith('feedline_main')).h

    for i in range(rows):
        row_offset_y = i * pitch_y - min_y
        # Shared row bus for the row.
        row_bus_x = - min_x + feed_x0 - 30.0
        row_bus_len = cols * pitch_x - spacing_um + (feed_x1 - feed_x0) + 60.0
        tiled.append(Rect(f'row_bus_r{i}', 'trace', row_bus_x, row_bus_y + row_offset_y, row_bus_len, bus_w, net='feedline'))

        for j in range(cols):
            col_offset_x = j * pitch_x - min_x
            suf = f'r{i}c{j}'
            for rect in active:
                tiled.append(_copy_rect(rect, col_offset_x, row_offset_y, suf))

            # Connector from local feedline to row bus.
            local_feed_y = feed_y + row_offset_y
            bridge_x = feed_x0 + 0.18 * (feed_x1 - feed_x0) + col_offset_x
            bridge_y = min(local_feed_y, row_bus_y + row_offset_y)
            bridge_h = abs((row_bus_y + row_offset_y) - local_feed_y) + bus_w
            tiled.append(Rect(f'row_bridge_{suf}', 'trace', bridge_x, bridge_y, bus_w, bridge_h, net='feedline'))

    # Lightweight column buses to mimic extra routing pressure in a tiled architecture.
    for j in range(cols):
        col_bus_x = (-min_x) + j * pitch_x + 0.5 * cell_w
        col_bus_y = row_bus_y - 26.0
        col_bus_h = rows * pitch_y - spacing_um + 52.0
        tiled.append(Rect(f'column_bus_c{j}', 'trace', col_bus_x, col_bus_y, bus_w, col_bus_h, net='control'))

    return tiled


def _tile_suffix(name: str) -> str | None:
    if '_r' in name and 'c' in name:
        return name.split('_')[-1]
    return None


def _min_intercell_spacing(rects: list[Rect]) -> float:
    checked = [r for r in rects if r.checked and r.kind in {'pad', 'trace'}]
    best = inf
    for i, a in enumerate(checked):
        sa = _tile_suffix(a.name)
        if sa is None:
            continue
        for b in checked[i + 1:]:
            sb = _tile_suffix(b.name)
            if sb is None or sa == sb:
                continue
            if a.net is not None and a.net == b.net and overlap_area(a, b) > 0.0:
                continue
            best = min(best, rect_distance(a, b))
    return 0.0 if best is inf else best


def build_scaling_records(rects: list[Rect]) -> list[ScalingRecord]:
    records: list[ScalingRecord] = []
    active = [r for r in rects if r.kind in {'pad', 'trace'}]
    min_x, min_y, max_x, max_y = bounding_box(active)
    width = max_x - min_x
    height = max_y - min_y
    area = width * height
    density = total_area(active) / area if area else 0.0
    records.append(ScalingRecord('single cell', 1, 0.0, width, height, area, density, 0.0, 0.0, 0.0, 0.0, 0.0))

    for spacing in (120.0, 220.0, 340.0):
        tiled = tile_layout(rects, 2, 2, spacing)
        tiled_active = [r for r in tiled if r.kind in {'pad', 'trace'}]
        min_x, min_y, max_x, max_y = bounding_box(tiled_active)
        width = max_x - min_x
        height = max_y - min_y
        area = width * height
        density = total_area(tiled_active) / area if area else 0.0
        row_bus_length = sum(r.w for r in tiled if r.name.startswith('row_bus_'))
        column_bus_length = sum(r.h for r in tiled if r.name.startswith('column_bus_'))
        route_pressure = (row_bus_length + column_bus_length) / max(area, 1.0) * 1000.0
        min_spacing = _min_intercell_spacing(tiled)
        crowding = min(1.0, (1.0 - min(min_spacing / 80.0, 1.0)) + 0.55 * density)
        records.append(
            ScalingRecord(
                f'2x2 tile ({int(spacing)} µm spacing)',
                4,
                spacing,
                width,
                height,
                area,
                density,
                min_spacing,
                row_bus_length,
                column_bus_length,
                route_pressure,
                crowding,
            )
        )
    return records
