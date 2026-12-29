import glob
import os

import numpy as np
import pytest

from hysteresis.core import History, analyse, count_reversals, direction_metrics, dissipated_energy, read_uwpeer

RAW = os.path.join(os.path.dirname(__file__), "..", "data", "raw")


def test_energy_of_rectangular_loop():
    # rectangle 20 mm wide (-10..10) and 200 kN high (-100..100): area 4000 kN*mm
    d = np.array([-10, 10, 10, -10, -10.0]); f = np.array([100, 100, -100, -100, 100.0])
    assert dissipated_energy(d, f) == pytest.approx(4000.0)


def test_elastic_loading_dissipates_nothing():
    d = np.concatenate([np.linspace(0, 10, 50), np.linspace(10, -10, 100), np.linspace(-10, 0, 50)])
    assert dissipated_energy(d, 5.0 * d) == pytest.approx(0.0, abs=1e-9)


def test_ductility_of_known_backbone():
    # bilinear to 100 kN at 10 mm, plateau to 40 mm, then linear loss to 60 kN at 60 mm
    d = np.array([0, 5, 10, 20, 30, 40, 50, 60.0]); f = np.array([0, 50, 100, 100, 100, 100, 80, 60.0])
    r = direction_metrics(d, f, +1)
    assert r.peak_force_kn == pytest.approx(100)
    assert r.yield_disp_mm == pytest.approx(10.0)      # 0.75*Fmax at 7.5 mm -> 7.5/0.75
    assert r.ultimate_disp_mm == pytest.approx(50.0)   # 0.8*Fmax reached at 50 mm
    assert r.ductility == pytest.approx(5.0)
    assert r.reached_20pct_loss


def test_reversal_count():
    d = np.concatenate([np.linspace(0, 10, 20), np.linspace(10, -10, 40), np.linspace(-10, 12, 40), np.linspace(12, 0, 20)])
    assert count_reversals(d) == 3


@pytest.mark.skipif(not glob.glob(os.path.join(RAW, "**", "*.txt"), recursive=True), reason="real data not present")
def test_real_file_parses_and_dissipates_positive_energy():
    f = sorted(glob.glob(os.path.join(RAW, "**", "*.txt"), recursive=True))[0]
    h = read_uwpeer(f)
    r = analyse(h)
    assert r["points"] > 50 and r["energy_kn_m"] > 0
