from __future__ import annotations

from pathlib import Path
from typing import Iterable

from primitives import Rect

LAYER_MAP = {
    'pad': (1, 0),
    'trace': (2, 0),
    'marker': (10, 0),
}


def export_layout(rects: Iterable[Rect], out_dir: str | Path, stem: str = 'best_design') -> Path:
    """Export the current layout to GDS when possible, otherwise SVG."""
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rect_list = list(rects)

    try:
        import gdstk  # type: ignore

        library = gdstk.Library(unit=1e-6, precision=1e-9)
        cell = library.new_cell('TOP')
        for rect in rect_list:
            if rect.kind == 'keepout':
                continue
            layer, datatype = LAYER_MAP.get(rect.kind, (99, 0))
            cell.add(gdstk.rectangle((rect.x, rect.y), (rect.x2, rect.y2), layer=layer, datatype=datatype))
        out_path = out_dir / f'{stem}.gds'
        library.write_gds(str(out_path))
        return out_path
    except Exception:
        min_x = min(rect.x for rect in rect_list)
        min_y = min(rect.y for rect in rect_list)
        max_x = max(rect.x2 for rect in rect_list)
        max_y = max(rect.y2 for rect in rect_list)
        width = max_x - min_x + 40
        height = max_y - min_y + 40
        colors = {'pad': '#4C78A8', 'trace': '#F58518', 'marker': '#72B7B2'}
        lines = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="{min_x-20} {-max_y-20} {width} {height}">',
            '<rect width="100%" height="100%" fill="white"/>',
        ]
        for rect in rect_list:
            if rect.kind == 'keepout':
                continue
            y = -rect.y2
            lines.append(
                f'<rect x="{rect.x}" y="{y}" width="{rect.w}" height="{rect.h}" fill="{colors.get(rect.kind, "#777")}" fill-opacity="0.45" stroke="black" stroke-width="1"/>'
            )
        lines.append('</svg>')
        out_path = out_dir / f'{stem}.svg'
        out_path.write_text('\n'.join(lines), encoding='utf-8')
        return out_path
