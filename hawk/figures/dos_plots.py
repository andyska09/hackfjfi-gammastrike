"""Figure of the cumulative dose, the high voltage and the spectra of one detector file."""

from types import SimpleNamespace

import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from hawk.analysis.corrections import VOLTAGE_BAND, runs
from hawk.figures.comparison import shade
from hawk.figures.style import (
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    FAULTS,
    HALO,
    INK,
    QUIET_INK,
    RAW_COLOR,
    SMALL_SIZE,
    VOLTAGE_COLOR,
    frame,
    panel,
    save,
    time_axis,
)

LOWEST_LINEAL_ENERGY = 0.1
BINS_PER_DECADE = 20
DOSES = (
    (0, 2, DOSE_COLOR, "cumulative dose [µGy]"),
    (1, 3, DOSE_EQUIVALENT_COLOR, "cumulative dose equivalent [µSv]"),
)
THIN_LINE = {"linewidth": 1.1, "marker": "o", "markersize": 3.5}
WIDE_PALE_LINE = {"linewidth": 3.5, "alpha": 0.3, "marker": "o", "markersize": 7}


def voltage_faults(records, setpoint, time):
    """Find the runs of minutes where the high voltage is too far from the setpoint."""
    # A minute is faulty when its voltage is outside the band around the setpoint.
    found = runs([abs(abs(row.high_voltage) - abs(setpoint)) > VOLTAGE_BAND for row in records])
    return SimpleNamespace(
        fault=["voltage"] * len(found),
        first=[time[indices[0]] for indices in found],
        last=[time[indices[-1]] for indices in found],
    )


def plot_cumulative_dose(axes, time, cumulative, has_voltage_fault):
    """Draw the cumulative dose and dose equivalent, as written and with the dead time factor."""
    # Wide pale line: as written by the detector. Thin line: corrected.
    for as_written, corrected, color, label in DOSES:
        axes.plot(time, cumulative[:, as_written], color=color, **WIDE_PALE_LINE)
        axes.plot(time, cumulative[:, corrected], color=color, label=label, **THIN_LINE)
    handles = axes.get_legend_handles_labels()[0] + [
        Line2D([], [], color=QUIET_INK, label="with the dead time factor", **THIN_LINE),
        Line2D([], [], color=QUIET_INK, label="as written by the detector", **WIDE_PALE_LINE),
    ]
    if has_voltage_fault:
        handles.append(
            Patch(label=f"voltage fault: more than {VOLTAGE_BAND} V off the setpoint", **FAULTS["voltage"][1])
        )
    axes.set_ylim(bottom=0)
    axes.set_ylabel("cumulative dose [µGy] or [µSv]")
    panel(axes, "a", "Cumulative dose and dose equivalent over time", handles, ncols=2)


def plot_high_voltage(axes, time, records, setpoint):
    """Draw the high voltage over time with the allowed band around the setpoint."""
    band = {"color": VOLTAGE_COLOR, "linewidth": 0.8, "linestyle": "--"}
    for edge in (setpoint - VOLTAGE_BAND, setpoint + VOLTAGE_BAND):
        axes.axhline(edge, **band)
    axes.plot(time, [row.high_voltage for row in records], color=VOLTAGE_COLOR, **THIN_LINE)
    axes.set_ylabel("high voltage [V]")
    handles = [Line2D([], [], label=f"setpoint {setpoint:g} V ± {VOLTAGE_BAND} V", **band)]
    panel(axes, "b", "High voltage of the detector over time", handles)


def edges(spectrum):
    """Return the bin edges of a spectrum: all lower edges plus the upper edge of the last bin."""
    return np.append(spectrum.lower_edge, spectrum.lower_edge[-1] + spectrum.width[-1])


def plot_spectra(axes, accumulated, merged, join, parts=(), panelled=True):
    """Draw the hi-gain, lo-gain and merged spectra, and mark the join between the two MCAs."""
    hi_gain = accumulated.hi_gain
    # Three curves: the two raw MCA spectra and the merged one.
    for spectrum, color, line, label in (
        (hi_gain, RAW_COLOR, {"linewidth": 2.4}, "hi-gain MCA, 0.1 keV/µm channels"),
        (
            accumulated.lo_gain,
            RAW_COLOR,
            {"linewidth": 1.2, "linestyle": "--"},
            f"lo-gain MCA, {accumulated.lo_gain.width[0]:g} keV/µm channels",
        ),
        (merged, INK, {"linewidth": 0.9}, "merged spectrum"),
    ):
        axes.stairs(spectrum.counts / spectrum.width, edges(spectrum), baseline=None, color=color, label=label, **line)
    # Optional merged spectra from before and after the high voltage fault.
    for part, style, when in zip(parts, ("--", ":"), ("before", "after")):
        label = f"merged, {part.minutes} minutes {when} the HV fault"
        axes.stairs(
            part.merged.counts / part.merged.width,
            edges(part.merged),
            baseline=None,
            color=INK,
            linestyle=style,
            linewidth=0.8,
            label=label,
        )
    axes.axvline(join, color=QUIET_INK, linewidth=0.8, linestyle=":")
    axes.text(
        join,
        0.98,
        f"join at {join:g} keV/µm ",
        transform=axes.get_xaxis_transform(),
        ha="right",
        va="top",
        fontsize=SMALL_SIZE,
        bbox=HALO,
    )
    axes.annotate(
        f"last hi-gain channel, an overflow: {hi_gain.counts[-1]:,} events",
        (edges(hi_gain)[-1], hi_gain.counts[-1] / hi_gain.width[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        color=QUIET_INK,
        fontsize=SMALL_SIZE,
        bbox=HALO,
    )
    axes.set(ylabel="counts per keV/µm, log scale", yscale="log")
    if panelled:
        panel(axes, "c", f"Spectrum of all {accumulated.minutes} minutes, merged from the two MCAs", ncols=1)


def dose_distribution_on_log_bins(merged, per_decade=BINS_PER_DECADE):
    """Turn a merged spectrum into the dose share y*d(y) on log-spaced lineal energy bins."""
    # Dose per bin = lineal energy of the bin centre times its counts.
    centre = merged.lower_edge + merged.width / 2
    dose = centre * merged.counts
    lowest = max(merged.lower_edge[0], LOWEST_LINEAL_ENERGY)
    decades = np.log10(edges(merged)[-1] / lowest)
    log_edges = np.logspace(np.log10(lowest), np.log10(edges(merged)[-1]), num=round(per_decade * decades) + 1)
    # Cumulative dose at each log edge, then the share per log-width of each new bin.
    below = np.interp(log_edges, edges(merged), np.concatenate([[0], np.cumsum(dose)]))
    share = np.diff(below) / dose.sum() / np.diff(np.log(log_edges))
    return log_edges, share


def plot_dose_distribution(axes, merged):
    """Draw the dose distribution y*d(y) of the merged spectrum."""
    log_edges, share = dose_distribution_on_log_bins(merged)
    axes.stairs(share, log_edges, baseline=None, color=INK)
    axes.set_ylim(bottom=0)
    axes.set(xlabel="lineal energy y [keV/µm], log scale", ylabel="y·d(y) [1]")
    panel(axes, "d", "Dose distribution y·d(y): equal areas are equal shares of the dose")


def plot_dose_and_spectrum(records, cumulative, setpoint, accumulated, merged, parts, join, name, path):
    """Build and save the whole figure: dose and voltage over time, spectrum and dose distribution."""
    time = np.array([row.time for row in records], dtype="datetime64[s]")
    faults = voltage_faults(records, setpoint, time)
    sentence = (
        "The dose and the dose equivalent add up over the measurement, and the high voltage of the detector shows "
        "when it left its setpoint. On the right, the spectrum of the whole file from the two MCAs, and the share "
        "of the dose that each lineal energy carries."
    )
    title = f"{name}, {records[0].time:%d %b %Y}: cumulative dose and spectrum from the manufacturer's programs"
    figure = frame(14, 8, title, sentence, name)
    left, right = figure.add_gridspec(1, 2)
    times = left.subgridspec(2, 1, height_ratios=(3, 2))
    lineal = right.subgridspec(2, 1)
    dose = figure.add_subplot(times[0])
    voltage = figure.add_subplot(times[1], sharex=dose)
    spectra = figure.add_subplot(lineal[0])
    distribution = figure.add_subplot(lineal[1], sharex=spectra)
    for axes in (dose, voltage):
        shade(axes, faults, ("voltage",))
    plot_cumulative_dose(dose, time, cumulative, bool(faults.first))
    plot_high_voltage(voltage, time, records, setpoint)
    plot_spectra(spectra, accumulated, merged, join, parts if all(part.minutes for part in parts) else ())
    plot_dose_distribution(distribution, merged)
    for axes in (dose, voltage):
        time_axis(axes, "time [detector clock]")
    spectra.set_xlabel("lineal energy y [keV/µm], log scale")
    distribution.set_xscale("log")
    distribution.set_xlim(LOWEST_LINEAL_ENERGY, edges(merged)[-1])
    distribution.xaxis.set_major_formatter("{x:g}")
    save(figure, path)
