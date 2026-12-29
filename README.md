# cyclic-hysteresis-metrics

Computes the quantities used to judge the seismic performance of a structural member from its measured cyclic
force-displacement history: peak force, backbone envelope, yield and ultimate displacement, displacement ductility and
cumulative dissipated energy.

Part of a research programme on qualifying recycled-aggregate concrete for structural use in U.S. seismic regions. Related repositories: `rac-test-database`, `rac-strength-reliability`, `cyclic-hysteresis-metrics`, `seismic-demand-lookup`, `us-seismic-exposure`.

## Why

Deciding whether a member made with recycled-aggregate concrete performs as well as a conventional one requires the same
metrics computed the same way for every test. Published papers define yield and ultimate displacement differently, so
their reported ductilities cannot be compared directly. This package applies one stated definition to raw histories.

## Definitions

- **Envelope:** in each loading direction, the force at each new maximum displacement.
- **Yield displacement:** the secant through the envelope at 0.75·Fmax, extended to Fmax (Park, 1989).
- **Ultimate displacement:** the first point after the peak where the envelope has dropped to 0.80·Fmax. If the test
  stopped before a 20% loss, the largest displacement reached is used and the result is marked accordingly.
- **Ductility:** ultimate over yield displacement, averaged over the two directions.
- **Dissipated energy:** the closed integral of force over displacement for the whole history.

## Run

```
pip install -r requirements.txt
python -m hysteresis data/raw --out results --plots 4
python -m pytest
```

## Result on real test data

60 column tests from the UW-PEER Structural Performance Database (40 rectangular, 20 spiral-reinforced circular).
All 60 files parsed. Ductility is reported only for the 30 tests that were loaded to a 20% loss of strength in both
directions, because for the others the computed value is a lower bound.

| Section | Tests to 20% loss | Mean ductility | Median | Min | Max |
|---|---|---|---|---|---|
| Rectangular | 23 | 4.03 | 3.53 | 1.89 | 7.31 |
| Circular | 7 | 2.50 | 2.05 | 1.43 | 4.47 |

| Section | Tests | Mean energy (kN·m) | Median | Min | Max |
|---|---|---|---|---|---|
| Rectangular | 40 | 80.8 | 69.9 | 0.2 | 289.3 |
| Circular | 20 | 83.4 | 67.1 | 17.3 | 209.7 |

Per-test values are in `results/hysteresis_metrics.csv`, with example plots alongside.

## What this does and does not show

- These are **conventional-concrete** columns. No open database of cyclic tests on recycled-aggregate concrete members
  was found, which is the gap this research programme addresses. The tool is ready to be applied to such histories as they
  are digitised from the literature.
- The 60 tests are the first 40 and 20 files in the database listings, not a designed sample, so the statistics describe
  those tests only. Energy is not normalised by specimen size.
- The envelope uses new displacement maxima, so it does not capture strength loss on repeated cycles at one amplitude.

## Data

Berry, M., Parrish, M., Eberhard, M. (2004). *PEER Structural Performance Database User's Manual*. University of
Washington / Pacific Earthquake Engineering Research Center. Files downloaded from
<https://depts.washington.edu/columdat/> and stored unmodified in `data/raw/`. Each file's first line names the original
test and reference.

## Scope and limits

This is research software. It is not a design tool, and nothing it reports is a substitute for the judgment of the licensed engineer responsible for a structure.

