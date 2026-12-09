"""Generate clean EIS comparison plots from the Zahner dummy-cell .ism files."""

from pathlib import Path
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, NullFormatter
from zahner_analysis.file_import.ism_import import IsmImport


BASE_DIR = Path(__file__).resolve().parent
DIRECT_DIR = BASE_DIR / "Dummy_Direct"
MUX_DIR = BASE_DIR / "Dummy_Multiplexer"
OUT_DIR = BASE_DIR / "plots"


def load_ism(path: Path) -> dict:
    """Load frequency, magnitude, phase (deg), and complex impedance from an .ism file."""
    ism = IsmImport(str(path))
    freq = np.asarray(ism.getFrequencyArray(), dtype=float)
    z_mag = np.asarray(ism.getImpedanceArray(), dtype=float)
    phase_rad = np.asarray(ism.getPhaseArray(), dtype=float)
    order = np.argsort(freq)
    freq = freq[order]
    z_mag = z_mag[order]
    phase_rad = phase_rad[order]
    z_complex = z_mag * np.exp(1j * phase_rad)
    return {
        "freq": freq,
        "z_mag": z_mag,
        "phase_deg": np.degrees(phase_rad),
        "z_complex": z_complex,
    }


def style_bode_axes(ax_mag, ax_phi, fmin=0.08, fmax=1.3e5):
    """Apply consistent log-frequency formatting to Bode magnitude and phase axes."""
    ax_mag.set_xscale("log")
    ax_mag.set_yscale("log")
    ax_mag.set_xlim(fmin, fmax)
    ax_mag.grid(True, which="major", linestyle="-", alpha=0.35)
    ax_mag.grid(True, which="minor", linestyle=":", alpha=0.2)
    ax_mag.set_ylabel("|Z| / Ω", fontsize=11, fontweight="bold")
    ax_mag.tick_params(labelbottom=False)

    ax_phi.set_xscale("log")
    ax_phi.set_xlim(fmin, fmax)
    ax_phi.set_ylim(-92, 15)
    ax_phi.set_yticks(np.arange(-90, 16, 15))
    ax_phi.grid(True, which="major", linestyle="-", alpha=0.35)
    ax_phi.grid(True, which="minor", linestyle=":", alpha=0.2)
    ax_phi.set_xlabel("Frequency / Hz", fontsize=11, fontweight="bold")
    ax_phi.set_ylabel("Phase φ / °", fontsize=11, fontweight="bold")
    ax_phi.xaxis.set_major_locator(LogLocator(base=10.0))
    ax_phi.xaxis.set_minor_formatter(NullFormatter())


def plot_soll_bode(mux_z12, mux_z1, z2_expected):
    """Plot 1: Expected (Soll) Bode response of the dummy cell (Z12, Z1, Z2)."""
    fig, (ax_mag, ax_phi) = plt.subplots(
        2, 1, figsize=(8.5, 6.8), sharex=True, gridspec_kw={"height_ratios": [1.1, 1.0]}
    )

    series = [
        ("Z12 (Full Cell: WE–CE, ser00)", mux_z12["freq"], mux_z12["z_mag"], mux_z12["phase_deg"], "#4A5568", "o", "-"),
        ("Z1 (Half-Cell 1, ser01)", mux_z1["freq"], mux_z1["z_mag"], mux_z1["phase_deg"], "#D62728", "s", "-"),
        ("Z2 (Expected = Z12 − Z1)", z2_expected["freq"], z2_expected["z_mag"], z2_expected["phase_deg"], "#1F77B4", "^", "-"),
    ]

    for label, f, z, ph, color, marker, ls in series:
        ax_mag.plot(f, z, color=color, marker=marker, markersize=3.8, linewidth=1.8, linestyle=ls, label=label)
        ax_phi.plot(f, ph, color=color, marker=marker, markersize=3.8, linewidth=1.8, linestyle=ls, label=label)

    style_bode_axes(ax_mag, ax_phi)
    ax_mag.set_ylim(0.8, 2500)
    ax_mag.legend(loc="lower left", frameon=True, framealpha=0.92, fontsize=9.5)

    # Key reference annotations
    ax_mag.annotate(
        f"Z12 DC ≈ {mux_z12['z_mag'][0]:.0f} Ω\nHF ≈ {mux_z12['z_mag'][-1]:.1f} Ω",
        xy=(0.1, mux_z12["z_mag"][0]),
        xytext=(0.22, 1650),
        fontsize=8.5,
        color="#2D3748",
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CBD5E0", alpha=0.9),
    )
    ax_mag.annotate(
        f"Z2 DC ≈ {z2_expected['z_mag'][0]:.0f} Ω",
        xy=(0.1, z2_expected["z_mag"][0]),
        xytext=(0.22, 620),
        fontsize=8.5,
        color="#1F77B4",
        arrowprops=dict(arrowstyle="->", color="#1F77B4", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#BEE3F8", alpha=0.9),
    )
    ax_mag.annotate(
        f"Z1 DC ≈ {mux_z1['z_mag'][0]:.0f} Ω",
        xy=(0.1, mux_z1["z_mag"][0]),
        xytext=(0.22, 140),
        fontsize=8.5,
        color="#D62728",
        arrowprops=dict(arrowstyle="->", color="#D62728", lw=0.9),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#FED7D7", alpha=0.9),
    )

    fig.suptitle("Dummy Cell — Expected Reference Response (Soll-Verlauf)", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_DIR / "01_dummy_cell_soll_bode.png", dpi=200)
    plt.close(fig)


def plot_direct_vs_mux(dir_z12, mux_z12, dir_z1, mux_z1):
    """Plot 2: Direct Zahner vs. Multiplexer comparison on valid measurements (Z12, Z1)."""
    fig, axes = plt.subplots(
        3, 1, figsize=(8.5, 8.2), sharex=True, gridspec_kw={"height_ratios": [1.1, 1.0, 0.85]}
    )
    ax_mag, ax_phi, ax_err = axes

    # Magnitude & Phase
    ax_mag.plot(dir_z12["freq"], dir_z12["z_mag"], "o-", color="#2D3748", ms=4, lw=1.6, label="Z12 Direct (00.ism)")
    ax_mag.plot(mux_z12["freq"], mux_z12["z_mag"], "x--", color="#ED8936", ms=5, lw=1.6, label="Z12 Multiplexer (ser00.ism)")
    ax_mag.plot(dir_z1["freq"], dir_z1["z_mag"], "s-", color="#C53030", ms=4, lw=1.6, label="Z1 Direct (01.ism)")
    ax_mag.plot(mux_z1["freq"], mux_z1["z_mag"], "+--", color="#38A169", ms=5.5, lw=1.6, label="Z1 Multiplexer (ser01.ism)")

    ax_phi.plot(dir_z12["freq"], dir_z12["phase_deg"], "o-", color="#2D3748", ms=4, lw=1.6)
    ax_phi.plot(mux_z12["freq"], mux_z12["phase_deg"], "x--", color="#ED8936", ms=5, lw=1.6)
    ax_phi.plot(dir_z1["freq"], dir_z1["phase_deg"], "s-", color="#C53030", ms=4, lw=1.6)
    ax_phi.plot(mux_z1["freq"], mux_z1["phase_deg"], "+--", color="#38A169", ms=5.5, lw=1.6)

    style_bode_axes(ax_mag, ax_phi, fmin=0.8, fmax=1.3e5)
    ax_phi.set_xlabel("")
    ax_phi.tick_params(labelbottom=False)
    ax_mag.set_ylim(5, 2200)
    ax_mag.legend(loc="lower left", ncol=2, frameon=True, framealpha=0.92, fontsize=9)

    # Relative deviation on overlapping 1 Hz - 100 kHz range
    mask12 = mux_z12["freq"] >= 1.0 - 1e-6
    mask1 = mux_z1["freq"] >= 1.0 - 1e-6
    rel_z12 = (mux_z12["z_mag"][mask12] - dir_z12["z_mag"]) / dir_z12["z_mag"] * 100.0
    rel_z1 = (mux_z1["z_mag"][mask1] - dir_z1["z_mag"]) / dir_z1["z_mag"] * 100.0

    ax_err.axhline(0, color="#718096", lw=1.0, ls="--")
    ax_err.plot(dir_z12["freq"], rel_z12, "o-", color="#ED8936", ms=3.5, lw=1.5,
                label=f"Z12 (max |Δ| = {np.max(np.abs(rel_z12)):.2f}%)")
    ax_err.plot(dir_z1["freq"], rel_z1, "s-", color="#38A169", ms=3.5, lw=1.5,
                label=f"Z1 (max |Δ| = {np.max(np.abs(rel_z1)):.2f}%)")
    ax_err.set_xscale("log")
    ax_err.set_xlim(0.8, 1.3e5)
    ax_err.set_ylim(-1.2, 1.2)
    ax_err.grid(True, which="major", linestyle="-", alpha=0.35)
    ax_err.grid(True, which="minor", linestyle=":", alpha=0.2)
    ax_err.set_xlabel("Frequency / Hz", fontsize=11, fontweight="bold")
    ax_err.set_ylabel("Δ|Z| / |Z| (%)", fontsize=11, fontweight="bold")
    ax_err.legend(loc="upper left", frameon=True, framealpha=0.92, fontsize=9)
    ax_err.xaxis.set_major_locator(LogLocator(base=10.0))
    ax_err.xaxis.set_minor_formatter(NullFormatter())

    fig.suptitle("Valid Measurements: Direct Zahner vs. Multiplexer (Kanal 32)", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_DIR / "02_direct_vs_multiplexer_comparison.png", dpi=200)
    plt.close(fig)


def plot_wrong_measurements(z2_expected, mux_z2_bad, dir_z2_bad):
    """Plot 3: What wrong measurements look like (Z2 anomalies in ser02 and 03)."""
    fig, (ax_mag, ax_phi) = plt.subplots(
        2, 1, figsize=(8.8, 7.0), sharex=True, gridspec_kw={"height_ratios": [1.15, 1.0]}
    )

    # Highlight anomaly frequency band (0.5 Hz - 25 Hz)
    for ax in (ax_mag, ax_phi):
        ax.axvspan(0.5, 25.0, color="#FED7D7", alpha=0.35, zorder=0)

    ax_mag.plot(z2_expected["freq"], z2_expected["z_mag"], "^-", color="#1F77B4", ms=4, lw=2.0,
                label="Expected Z2 (Z12 − Z1)")
    ax_mag.plot(mux_z2_bad["freq"], mux_z2_bad["z_mag"], "o-", color="#D62728", ms=4, lw=1.8,
                label="Wrong #1: Multiplexer ser02 (step/plateau ~643 Ω at 0.5–25 Hz)")
    ax_mag.plot(dir_z2_bad["freq"], dir_z2_bad["z_mag"], "s-", color="#9467BD", ms=4, lw=1.8,
                label="Wrong #2: Direct 03 (~5× |Z| scale + plateau ~3.2 kΩ)")

    ax_phi.plot(z2_expected["freq"], z2_expected["phase_deg"], "^-", color="#1F77B4", ms=4, lw=2.0)
    ax_phi.plot(mux_z2_bad["freq"], mux_z2_bad["phase_deg"], "o-", color="#D62728", ms=4, lw=1.8)
    ax_phi.plot(dir_z2_bad["freq"], dir_z2_bad["phase_deg"], "s-", color="#9467BD", ms=4, lw=1.8)

    style_bode_axes(ax_mag, ax_phi)
    ax_mag.set_ylim(0.8, 6000)
    ax_mag.legend(loc="lower left", frameon=True, framealpha=0.94, fontsize=9)

    # Explanatory callouts
    ax_mag.annotate(
        "Abrupt drop & ~643 Ω\nshelf (0.5–25 Hz)",
        xy=(1.5, 642),
        xytext=(0.12, 160),
        fontsize=8.5,
        color="#9B2C2C",
        arrowprops=dict(arrowstyle="->", color="#D62728", lw=1.0),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#FEB2B2", alpha=0.95),
    )
    ax_mag.annotate(
        "~5× higher |Z| across\n30 Hz–30 kHz + plateau",
        xy=(31.6, 2623),
        xytext=(120, 2200),
        fontsize=8.5,
        color="#553C9A",
        arrowprops=dict(arrowstyle="->", color="#9467BD", lw=1.0),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#D6BCFA", alpha=0.95),
    )
    ax_phi.annotate(
        "Phase matches up to ~20 kHz,\nbut diverges to +4°/+10° at 100 kHz",
        xy=(1e5, 10.4),
        xytext=(1200, -10),
        fontsize=8.5,
        color="#4A5568",
        arrowprops=dict(arrowstyle="->", color="#4A5568", lw=1.0),
        bbox=dict(boxstyle="round,pad=0.25", fc="white", ec="#CBD5E0", alpha=0.95),
    )

    fig.suptitle("Faulty Measurements on Z2: What Wrong EIS Curves Look Like", fontsize=13, fontweight="bold", y=0.98)
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(OUT_DIR / "03_wrong_measurements_z2.png", dpi=200)
    plt.close(fig)


def plot_nyquist_overview(mux_z12, mux_z1, z2_expected, mux_z2_bad, dir_z2_bad):
    """Plot 4: Nyquist plots showing expected dummy cell vs. faulty Z2 arcs."""
    fig, (ax_ok, ax_bad) = plt.subplots(1, 2, figsize=(11.2, 4.9))

    # Left: Expected dummy cell
    for label, d, color, marker in [
        ("Z12 (Full Cell, ser00)", mux_z12, "#4A5568", "o"),
        ("Z1 (Half-Cell 1, ser01)", mux_z1, "#D62728", "s"),
        ("Z2 (Expected = Z12 − Z1)", z2_expected, "#1F77B4", "^"),
    ]:
        ax_ok.plot(d["z_complex"].real, -d["z_complex"].imag, marker=marker, ms=3.5, lw=1.7, color=color, label=label)

    ax_ok.set_title("Expected Dummy Cell (Nyquist)", fontsize=11.5, fontweight="bold")
    ax_ok.set_xlabel("Re(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_ok.set_ylabel("−Im(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_ok.set_xlim(-30, 1400)
    ax_ok.set_ylim(-50, 700)
    ax_ok.set_aspect("equal", adjustable="box")
    ax_ok.grid(True, linestyle="-", alpha=0.35)
    ax_ok.legend(loc="upper left", fontsize=8.8, frameon=True, framealpha=0.92)

    # Right: Wrong Z2 vs Expected Z2
    ax_bad.plot(z2_expected["z_complex"].real, -z2_expected["z_complex"].imag, "^-", ms=3.5, lw=1.8,
                color="#1F77B4", label="Expected Z2 (Z12 − Z1)")
    ax_bad.plot(mux_z2_bad["z_complex"].real, -mux_z2_bad["z_complex"].imag, "o-", ms=3.5, lw=1.7,
                color="#D62728", label="Wrong #1: Mux ser02 (clipped arc)")
    ax_bad.plot(dir_z2_bad["z_complex"].real, -dir_z2_bad["z_complex"].imag, "s-", ms=3.5, lw=1.7,
                color="#9467BD", label="Wrong #2: Direct 03 (~5× scaled)")

    ax_bad.set_title("Wrong Z2 Measurements vs. Expected (Nyquist)", fontsize=11.5, fontweight="bold")
    ax_bad.set_xlabel("Re(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_bad.set_ylabel("−Im(Z) / Ω", fontsize=10.5, fontweight="bold")
    ax_bad.set_xlim(-80, 3600)
    ax_bad.set_ylim(-100, 2250)
    ax_bad.set_aspect("equal", adjustable="box")
    ax_bad.grid(True, linestyle="-", alpha=0.35)
    ax_bad.legend(loc="upper left", fontsize=8.8, frameon=True, framealpha=0.92)

    fig.suptitle("Nyquist Overview: Healthy Dummy Cell vs. Faulty Z2 Spectra", fontsize=13, fontweight="bold", y=0.99)
    fig.tight_layout(rect=[0, 0, 1, 0.94])
    fig.savefig(OUT_DIR / "04_nyquist_overview.png", dpi=200)
    plt.close(fig)


def main():
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    dir_z12 = load_ism(DIRECT_DIR / "dummy_ref_32 00.ism")
    dir_z1 = load_ism(DIRECT_DIR / "dummy_ref_32 01.ism")
    dir_z2_bad = load_ism(DIRECT_DIR / "dummy_ref_32 03.ism")

    mux_z12 = load_ism(MUX_DIR / "Kanal_32_251104183654_ser00.ism")
    mux_z1 = load_ism(MUX_DIR / "Kanal_32_251104183654_ser01.ism")
    mux_z2_bad = load_ism(MUX_DIR / "Kanal_32_251104183654_ser02.ism")

    z2_complex_exp = mux_z12["z_complex"] - mux_z1["z_complex"]
    z2_expected = {
        "freq": mux_z12["freq"],
        "z_mag": np.abs(z2_complex_exp),
        "phase_deg": np.degrees(np.angle(z2_complex_exp)),
        "z_complex": z2_complex_exp,
    }

    plot_soll_bode(mux_z12, mux_z1, z2_expected)
    plot_direct_vs_mux(dir_z12, mux_z12, dir_z1, mux_z1)
    plot_wrong_measurements(z2_expected, mux_z2_bad, dir_z2_bad)
    plot_nyquist_overview(mux_z12, mux_z1, z2_expected, mux_z2_bad, dir_z2_bad)
    print(f"Saved 4 plots to {OUT_DIR}")


if __name__ == "__main__":
    main()
