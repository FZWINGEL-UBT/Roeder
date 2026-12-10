"""Compare newly measured Zahner .ism files against the expected dummy-cell reference."""

from __future__ import annotations

import argparse
from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter
from zahner_analysis.file_import.ism_import import IsmImport


BASE_DIR = Path(__file__).resolve().parent
REF_Z12_PATH = BASE_DIR / "Dummy_Multiplexer" / "Kanal_32_251104183654_ser00.ism"
REF_Z1_PATH = BASE_DIR / "Dummy_Multiplexer" / "Kanal_32_251104183654_ser01.ism"


def load_ism(path: Path) -> dict:
    """Load sorted frequency, magnitude, phase (deg), and complex impedance from an .ism file."""
    ism = IsmImport(str(path))
    freq = np.asarray(ism.getFrequencyArray(), dtype=float)
    z_mag = np.asarray(ism.getImpedanceArray(), dtype=float)
    phase_rad = np.asarray(ism.getPhaseArray(), dtype=float)
    order = np.argsort(freq)
    freq = freq[order]
    z_mag = z_mag[order]
    phase_rad = phase_rad[order]
    return {
        "freq": freq,
        "z_mag": z_mag,
        "phase_deg": np.degrees(phase_rad),
        "z_complex": z_mag * np.exp(1j * phase_rad),
    }


def build_references() -> dict[str, dict]:
    """Build expected Z12, Z1, and Z2 (= Z12 - Z1) reference spectra."""
    z12 = load_ism(REF_Z12_PATH)
    z1 = load_ism(REF_Z1_PATH)
    z2_c = z12["z_complex"] - z1["z_complex"]
    z2 = {
        "freq": z12["freq"],
        "z_mag": np.abs(z2_c),
        "phase_deg": np.degrees(np.angle(z2_c)),
        "z_complex": z2_c,
    }
    return {"Z12": z12, "Z1": z1, "Z2": z2}


def evaluate_against_reference(meas: dict, ref: dict) -> dict:
    """Interpolate reference onto overlapping measured frequencies and compute deviations."""
    f_min = max(meas["freq"].min(), ref["freq"].min())
    f_max = min(meas["freq"].max(), ref["freq"].max())
    mask = (meas["freq"] >= f_min * (1 - 1e-9)) & (meas["freq"] <= f_max * (1 + 1e-9))
    f_eval = meas["freq"][mask]
    if len(f_eval) == 0:
        raise ValueError("No overlapping frequency points between measurement and reference.")

    log_f_ref = np.log10(ref["freq"])
    log_f_eval = np.log10(f_eval)

    ref_mag_interp = 10.0 ** np.interp(log_f_eval, log_f_ref, np.log10(ref["z_mag"]))
    ref_ph_interp = np.interp(log_f_eval, log_f_ref, ref["phase_deg"])

    meas_mag = meas["z_mag"][mask]
    meas_ph = meas["phase_deg"][mask]

    rel_mag_pct = (meas_mag - ref_mag_interp) / ref_mag_interp * 100.0
    diff_ph_deg = meas_ph - ref_ph_interp

    idx_worst_mag = int(np.argmax(np.abs(rel_mag_pct)))
    idx_worst_ph = int(np.argmax(np.abs(diff_ph_deg)))

    return {
        "freq": f_eval,
        "ref_mag": ref_mag_interp,
        "ref_phase_deg": ref_ph_interp,
        "meas_mag": meas_mag,
        "meas_phase_deg": meas_ph,
        "rel_mag_pct": rel_mag_pct,
        "diff_ph_deg": diff_ph_deg,
        "max_abs_mag_pct": float(np.max(np.abs(rel_mag_pct))),
        "mean_abs_mag_pct": float(np.mean(np.abs(rel_mag_pct))),
        "worst_mag_freq": float(f_eval[idx_worst_mag]),
        "max_abs_ph_deg": float(np.max(np.abs(diff_ph_deg))),
        "mean_abs_ph_deg": float(np.mean(np.abs(diff_ph_deg))),
        "worst_ph_freq": float(f_eval[idx_worst_ph]),
    }


def select_target(meas: dict, refs: dict[str, dict], target: str) -> tuple[str, dict]:
    """Select requested reference or auto-match the closest of Z12, Z1, Z2."""
    if target != "auto":
        return target, evaluate_against_reference(meas, refs[target])

    best_name = None
    best_eval = None
    best_score = float("inf")
    for name, ref in refs.items():
        ev = evaluate_against_reference(meas, ref)
        score = ev["mean_abs_mag_pct"] + ev["mean_abs_ph_deg"]
        if score < best_score:
            best_score = score
            best_name = name
            best_eval = ev
    return best_name, best_eval


def plot_comparison(
    meas_path: Path,
    meas: dict,
    target_name: str,
    ref: dict,
    ev: dict,
    out_path: Path,
    max_mag_pct: float,
    max_phase_deg: float,
) -> bool:
    """Create a 2x2 Bode + Nyquist + Error comparison plot and return PASS/FAIL."""
    passed = (ev["max_abs_mag_pct"] <= max_mag_pct) and (ev["max_abs_ph_deg"] <= max_phase_deg)
    status_text = "PASS" if passed else "FAIL"
    status_color = "#2F855A" if passed else "#C53030"

    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2))
    ax_mag, ax_nyq = axes[0, 0], axes[0, 1]
    ax_phi, ax_err = axes[1, 0], axes[1, 1]

    # Top-left: Bode |Z|
    ax_mag.plot(ref["freq"], ref["z_mag"], "^-", color="#1F77B4", ms=3.5, lw=1.8, label=f"Expected {target_name}")
    ax_mag.plot(meas["freq"], meas["z_mag"], "o-", color="#D62728", ms=3.5, lw=1.6, label=f"Measured ({meas_path.name})")
    ax_mag.set_xscale("log")
    ax_mag.set_yscale("log")
    ax_mag.grid(True, which="major", alpha=0.35)
    ax_mag.grid(True, which="minor", ls=":", alpha=0.2)
    ax_mag.set_ylabel("|Z| / Ω", fontsize=10.5, fontweight="bold")
    ax_mag.set_title("Bode Magnitude", fontsize=11, fontweight="bold")
    ax_mag.legend(loc="lower left", fontsize=8.5, frameon=True)
    ax_mag.xaxis.set_major_locator(LogLocator(base=10.0))
    ax_mag.xaxis.set_minor_formatter(NullFormatter())

    # Bottom-left: Bode Phase
    ax_phi.plot(ref["freq"], ref["phase_deg"], "^-", color="#1F77B4", ms=3.5, lw=1.8, label=f"Expected {target_name}")
    ax_phi.plot(meas["freq"], meas["phase_deg"], "o-", color="#D62728", ms=3.5, lw=1.6, label="Measured")
    ax_phi.set_xscale("log")
    ax_phi.set_ylim(-92, 15)
    ax_phi.set_yticks(np.arange(-90, 16, 15))
    ax_phi.grid(True, which="major", alpha=0.35)
    ax_phi.grid(True, which="minor", ls=":", alpha=0.2)
    ax_phi.set_xlabel("Frequency / Hz", fontsize=10.5, fontweight="bold")
    ax_phi.set_ylabel("Phase φ / °", fontsize=10.5, fontweight="bold")
    ax_phi.set_title("Bode Phase", fontsize=11, fontweight="bold")
    ax_phi.xaxis.set_major_locator(LogLocator(base=10.0))
    ax_phi.xaxis.set_minor_formatter(NullFormatter())

    # Top-right: Nyquist
    ax_nyq.plot(ref["z_complex"].real, -ref["z_complex"].imag, "^-", color="#1F77B4", ms=3.5, lw=1.8, label=f"Expected {target_name}")
    ax_nyq.plot(meas["z_complex"].real, -meas["z_complex"].imag, "o-", color="#D62728", ms=3.5, lw=1.6, label="Measured")
    ax_nyq.set_xlabel("Re(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_nyq.set_ylabel("−Im(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_nyq.set_title("Nyquist Plot", fontsize=11, fontweight="bold")
    ax_nyq.set_aspect("equal", adjustable="datalim")
    ax_nyq.grid(True, alpha=0.35)
    ax_nyq.legend(loc="upper left", fontsize=8.5, frameon=True)

    # Bottom-right: Relative |Z| error (%) & Phase error (deg)
    ax_err.axhspan(-max_mag_pct, max_mag_pct, color="#C6F6D5", alpha=0.4, label=f"±{max_mag_pct:.1f}% limit")
    ax_err.axhline(0, color="#718096", lw=1.0, ls="--")
    ax_err.plot(ev["freq"], ev["rel_mag_pct"], "o-", color="#D62728", ms=3.5, lw=1.6, label="Δ|Z| / |Z_ref| (%)")
    ax_err.set_xscale("log")
    ax_err.grid(True, which="major", alpha=0.35)
    ax_err.grid(True, which="minor", ls=":", alpha=0.2)
    ax_err.set_xlabel("Frequency / Hz", fontsize=10.5, fontweight="bold")
    ax_err.set_ylabel("Δ|Z| / |Z_ref| (%)", fontsize=10.5, fontweight="bold")
    ax_err.set_title("Deviation vs. Reference", fontsize=11, fontweight="bold")
    ax_err.legend(loc="upper left", fontsize=8.5, frameon=True)
    ax_err.xaxis.set_major_locator(LogLocator(base=10.0))
    ax_err.xaxis.set_minor_formatter(NullFormatter())

    summary = (
        f"Status: {status_text} ({target_name})\n"
        f"Max |ΔZ|: {ev['max_abs_mag_pct']:.2f}% @ {ev['worst_mag_freq']:.3g} Hz (limit {max_mag_pct:.1f}%)\n"
        f"Max |Δφ|: {ev['max_abs_ph_deg']:.2f}° @ {ev['worst_ph_freq']:.3g} Hz (limit {max_phase_deg:.1f}°)"
    )
    ax_err.text(
        0.03,
        0.05,
        summary,
        transform=ax_err.transAxes,
        fontsize=8.5,
        va="bottom",
        bbox=dict(boxstyle="round,pad=0.35", fc="white", ec=status_color, lw=1.4, alpha=0.95),
    )

    fig.suptitle(
        f"Dummy Cell Check [{status_text}] — {meas_path.name} vs. {target_name}",
        fontsize=13,
        fontweight="bold",
        color=status_color,
        y=0.98,
    )
    fig.tight_layout(rect=[0, 0, 1, 0.95])
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_path, dpi=200)
    plt.close(fig)
    return passed


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Compare .ism measurements against expected dummy-cell curves.")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--file", type=Path, help="Single .ism file to evaluate.")
    group.add_argument("--dir", type=Path, help="Directory of .ism files to evaluate.")
    parser.add_argument(
        "--target",
        choices=["auto", "Z12", "Z1", "Z2"],
        default="auto",
        help="Reference curve to compare against (default: auto).",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=BASE_DIR / "plots" / "comparisons",
        help="Output directory for comparison PNG plots.",
    )
    parser.add_argument("--max-mag-pct", type=float, default=5.0, help="Pass/fail limit for |ΔZ|/|Z| in %%.")
    parser.add_argument("--max-phase-deg", type=float, default=3.0, help="Pass/fail limit for |Δφ| in degrees.")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    refs = build_references()

    files = [args.file] if args.file else sorted(args.dir.glob("*.ism"))
    if not files:
        print("No .ism files found.")
        return 1

    all_passed = True
    for ism_path in files:
        meas = load_ism(ism_path)
        target_name, ev = select_target(meas, refs, args.target)
        out_png = args.out_dir / f"{ism_path.stem}_vs_{target_name}.png"
        passed = plot_comparison(
            ism_path, meas, target_name, refs[target_name], ev, out_png, args.max_mag_pct, args.max_phase_deg
        )
        all_passed = all_passed and passed
        tag = "PASS" if passed else "FAIL"
        print(
            f"[{tag}] {ism_path.name} vs {target_name} | "
            f"max |dZ|={ev['max_abs_mag_pct']:.2f}% (@ {ev['worst_mag_freq']:.3g} Hz), "
            f"max |dphi|={ev['max_abs_ph_deg']:.2f} deg (@ {ev['worst_ph_freq']:.3g} Hz) -> {out_png}"
        )
    return 0 if all_passed else 2


if __name__ == "__main__":
    raise SystemExit(main())
