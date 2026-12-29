"""Seismic performance metrics from a cyclic lateral force-displacement history.

Input format is that of the UW-PEER Structural Performance Database: a text file whose first
line is the test name, second line the number of points, followed by tab-separated pairs of
top displacement (mm) and lateral force (kN).

Metrics
-------
peak force            largest |F| in each loading direction
envelope (backbone)   for each direction, the force at each new maximum displacement
yield displacement    secant through the envelope point at 0.75*Fmax, extended to Fmax
                      (Park 1989)
ultimate displacement first envelope point after the peak where force has dropped to
                      0.80*Fmax; if the test stopped before that, the largest displacement
                      reached (and the result is marked as not having reached 20% loss)
ductility             ultimate / yield displacement
dissipated energy     closed integral of F d(delta) over the whole history (trapezoidal)
"""
from __future__ import annotations

from dataclasses import asdict, dataclass

import numpy as np


@dataclass
class History:
    name: str
    disp: np.ndarray   # mm
    force: np.ndarray  # kN


def read_uwpeer(path: str) -> History:
    with open(path, encoding="latin-1") as fh:
        lines = [l.strip() for l in fh.read().splitlines()]
    name = lines[0].strip()
    d, f = [], []
    for l in lines[2:]:
        parts = l.replace(",", " ").split()
        if len(parts) >= 2:
            try:
                d.append(float(parts[0])); f.append(float(parts[1]))
            except ValueError:
                continue
    if len(d) < 10:
        raise ValueError(f"{path}: fewer than 10 data points")
    return History(name, np.asarray(d), np.asarray(f))


def dissipated_energy(disp: np.ndarray, force: np.ndarray) -> float:
    """Energy in kN*mm (= J)."""
    return float(np.sum(0.5 * (force[1:] + force[:-1]) * np.diff(disp)))


def envelope(disp: np.ndarray, force: np.ndarray, sign: int):
    """Backbone in one direction: points where displacement reaches a new maximum."""
    d, f = disp * sign, force * sign
    env_d, env_f, dmax = [0.0], [0.0], 0.0
    for di, fi in zip(d, f):
        if di > dmax and fi > 0:
            dmax = di; env_d.append(di); env_f.append(fi)
    return np.asarray(env_d), np.asarray(env_f)


@dataclass
class DirectionResult:
    peak_force_kn: float
    disp_at_peak_mm: float
    yield_disp_mm: float
    ultimate_disp_mm: float
    reached_20pct_loss: bool
    ductility: float


def direction_metrics(disp, force, sign) -> DirectionResult | None:
    ed, ef = envelope(disp, force, sign)
    if len(ed) < 4:
        return None
    ip = int(np.argmax(ef)); fmax = float(ef[ip])
    # yield: first crossing of 0.75 Fmax on the rising branch, secant extended to Fmax
    target = 0.75 * fmax
    j = int(np.argmax(ef[: ip + 1] >= target))
    if j == 0:
        return None
    d75 = ed[j - 1] + (target - ef[j - 1]) * (ed[j] - ed[j - 1]) / (ef[j] - ef[j - 1])
    dy = d75 / 0.75
    # ultimate: first post-peak drop to 0.8 Fmax
    post_d, post_f = ed[ip:], ef[ip:]
    below = np.where(post_f <= 0.8 * fmax)[0]
    if len(below):
        k = below[0]
        du = post_d[k - 1] + (0.8 * fmax - post_f[k - 1]) * (post_d[k] - post_d[k - 1]) / (post_f[k] - post_f[k - 1])
        reached = True
    else:
        du, reached = float(ed[-1]), False
    return DirectionResult(fmax, float(ed[ip]), float(dy), float(du), reached, float(du / dy))


def count_reversals(disp: np.ndarray, tol_fraction: float = 0.02) -> int:
    """Number of displacement reversals, ignoring ripples below tol_fraction of the range."""
    tol = tol_fraction * (disp.max() - disp.min())
    n, last, direction = 0, disp[0], 0
    for x in disp[1:]:
        if direction >= 0 and x < last - tol:
            if direction == 1: n += 1
            direction = -1; last = x
        elif direction <= 0 and x > last + tol:
            if direction == -1: n += 1
            direction = 1; last = x
        elif (direction == 1 and x > last) or (direction == -1 and x < last):
            last = x
    return n


def analyse(h: History) -> dict:
    pos = direction_metrics(h.disp, h.force, +1)
    neg = direction_metrics(h.disp, h.force, -1)
    out = {"test": h.name, "points": int(len(h.disp)), "reversals": count_reversals(h.disp),
           "max_disp_mm": float(np.abs(h.disp).max()),
           "energy_kn_m": dissipated_energy(h.disp, h.force) / 1000.0}
    for tag, r in (("pos", pos), ("neg", neg)):
        for k, v in (asdict(r) if r else dict.fromkeys(DirectionResult.__dataclass_fields__, None)).items():
            out[f"{tag}_{k}"] = v
    duct = [r.ductility for r in (pos, neg) if r]
    out["ductility_mean"] = float(np.mean(duct)) if duct else None
    out["both_directions_reached_20pct_loss"] = bool(pos and neg and pos.reached_20pct_loss and neg.reached_20pct_loss)
    return out
