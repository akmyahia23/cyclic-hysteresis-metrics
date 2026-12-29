"""Command line: python -m hysteresis data/raw --out results [--plots 6]"""
import argparse
import glob
import os

import pandas as pd

from .core import analyse, envelope, read_uwpeer


def main(argv=None):
    ap = argparse.ArgumentParser(description="Compute ductility and energy dissipation from cyclic test histories.")
    ap.add_argument("folder", help="folder searched recursively for UW-PEER .txt force-displacement files")
    ap.add_argument("--out", default="results")
    ap.add_argument("--plots", type=int, default=6, help="number of example hysteresis plots to save")
    a = ap.parse_args(argv)

    files = sorted(glob.glob(os.path.join(a.folder, "**", "*.txt"), recursive=True))
    rows, failed, hist = [], [], {}
    for f in files:
        try:
            h = read_uwpeer(f)
            r = analyse(h); r["file"] = os.path.relpath(f, a.folder).replace("\\", "/"); r["section"] = os.path.basename(os.path.dirname(f))
            rows.append(r); hist[r["file"]] = h
        except Exception as e:  # keep going; report what could not be read
            failed.append((f, str(e)))
    df = pd.DataFrame(rows)
    os.makedirs(a.out, exist_ok=True)
    df.to_csv(os.path.join(a.out, "hysteresis_metrics.csv"), index=False)

    print(f"files found: {len(files)}   analysed: {len(df)}   failed: {len(failed)}")
    for f, e in failed:
        print("  failed:", f, "-", e)
    ok = df.dropna(subset=["ductility_mean"])
    full = ok[ok["both_directions_reached_20pct_loss"]]
    print(f"tests with ductility computed: {len(ok)}; of these, {len(full)} were loaded to 20% strength loss in both directions")
    if len(full):
        print("displacement ductility, tests loaded to 20% strength loss:")
        print(full.groupby("section")["ductility_mean"].describe()[["count", "mean", "50%", "min", "max"]].round(2).to_string())
    print("cumulative dissipated energy (kN*m), all tests:")
    print(df.groupby("section")["energy_kn_m"].describe()[["count", "mean", "50%", "min", "max"]].round(1).to_string())

    if a.plots:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
        pick = (full if len(full) >= a.plots else ok).head(a.plots)
        for _, r in pick.iterrows():
            h = hist[r["file"]]
            fig, ax = plt.subplots(figsize=(6, 4.2))
            ax.plot(h.disp, h.force, lw=0.7, color="0.35", label="measured history")
            for s, c in ((1, "tab:red"), (-1, "tab:blue")):
                ed, ef = envelope(h.disp, h.force, s)
                ax.plot(s * ed, s * ef, color=c, lw=1.6, label="envelope" if s == 1 else None)
            ax.axhline(0, color="k", lw=0.5); ax.axvline(0, color="k", lw=0.5)
            ax.set_xlabel("Top displacement (mm)"); ax.set_ylabel("Lateral force (kN)")
            ax.set_title(f"{h.name}\nductility {r['ductility_mean']:.1f}, energy {r['energy_kn_m']:.1f} kN·m", fontsize=9)
            ax.legend(fontsize=8); fig.tight_layout()
            fig.savefig(os.path.join(a.out, os.path.splitext(os.path.basename(r["file"]))[0] + ".png"), dpi=130); plt.close(fig)
        print(f"saved {len(pick)} plots to {a.out}")


if __name__ == "__main__":
    main()
