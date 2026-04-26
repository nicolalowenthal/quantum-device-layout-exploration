from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
import sys
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from run_sweep import run


class QuickSweepTest(unittest.TestCase):
    def test_quick_sweep_outputs_and_trends(self) -> None:
        tmpdir = Path(tempfile.mkdtemp(prefix="qrepo_test_"))
        try:
            run(ROOT / "config" / "sweep_quick.yaml", output_dir=tmpdir / "results")
            tables = tmpdir / "results" / "tables"
            summary = pd.read_csv(tables / "summary.csv").iloc[0]
            checks = pd.read_csv(tables / "sanity_checks.csv")

            self.assertGreater(int(summary["candidate_count"]), 0)
            self.assertGreater(int(summary["valid_count"]), 0)
            self.assertGreater(int(summary["invalid_count"]), 0)
            self.assertTrue(45.0 <= float(summary["best_impedance_ohm"]) <= 55.0)
            self.assertTrue(4.0 <= float(summary["best_transmon_freq_proxy_ghz"]) <= 6.5)
            self.assertTrue(5.5 <= float(summary["best_resonator_freq_ghz"]) <= 7.5)
            self.assertTrue((checks["passed"] == True).all())
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
