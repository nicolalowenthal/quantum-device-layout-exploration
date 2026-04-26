from __future__ import annotations

import unittest
from pathlib import Path
import sys
import yaml

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from layout_params import LayoutParams
from scaling import build_scaling_records
from unit_cell import generate_unit_cell


class ScalingTest(unittest.TestCase):
    def test_spacing_reduces_crowding(self) -> None:
        cfg = yaml.safe_load((ROOT / 'config' / 'base_case.yaml').read_text())
        params = LayoutParams.from_mapping(cfg)
        rects = generate_unit_cell(params)
        records = build_scaling_records(rects)
        tiled = [r for r in records if r.cells > 1]

        spacings = [r.tile_spacing_um for r in tiled]
        min_sp = [r.min_intercell_spacing_um for r in tiled]
        crowd = [r.crowding_index for r in tiled]

        self.assertEqual(spacings, sorted(spacings))
        self.assertTrue(all(a < b for a, b in zip(min_sp, min_sp[1:])))
        self.assertTrue(all(a > b for a, b in zip(crowd, crowd[1:])))


if __name__ == '__main__':
    unittest.main()
