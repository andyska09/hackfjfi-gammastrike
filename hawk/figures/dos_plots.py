from types import SimpleNamespace

import matplotlib.dates as mdates
import numpy as np
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch

from hawk.analysis.corrections import VOLTAGE_BAND, runs
from hawk.figures.comparison import FAULTS, VOLTAGE_COLOR, WHITE_BOX, shade
from hawk.figures.plots import DOSE_COLOR, DOSE_EQUIVALENT_COLOR, INK, QUIET_INK

HI_GAIN_COLOR, LO_GAIN_COLOR = "#ee7fac", "#008a17"
LOWEST_LINEAL_ENERGY = 0.1
BINS_PER_DECADE = 20
DOSES = (
    (0, 2, DOSE_COLOR, "cumulative dose [µGy]"),
    (1, 3, DOSE_EQUIVALENT_COLOR, "cumulative dose equivalent [µSv]"),
)
THIN_LINE = {"linewidth": 1.1, "marker": "o", "markersize": 3.5}
WIDE_PALE_LINE = {"linewidth": 3.5, "alpha": 0.3, "marker": "o", "markersize": 7}


def voltage_faults(records, setpoint, time):
    found = runs([abs(abs(row.high_voltage) - abs(setpoint)) > VOLTAGE_BAND for row in records])
    return SimpleNamespace(
        fault=["voltage"] * len(found),
        first=[time[indices[0]] for indices in found],
        last=[time[indices[-1]] for indices in found],
    )


def plot_cumulative_dose(axes, time, cumulative):
    for as_written, corrected, color, label in DOSES:
        axes.plot(time, cumulative[:, as_written], color=color, **WIDE_PALE_LINE)
        axes.plot(time, cumulative[:, corrected], color=color, label=label, **THIN_LINE)
    handles = axes.get_legend_handles_labels()[0] + [
        Line2D([], [], color=QUIET_INK, label="with the dead time factor", **THIN_LINE),
        Line2D([], [], color=QUIET_INK, label="as written by the detector", **WIDE_PALE_LINE),
        Patch(label=f"voltage fault: more than {VOLTAGE_BAND} V off the setpoint", **FAULTS["voltage"][1]),
    ]
    axes.set_ylim(bottom=0)
    axes.set(title="Cumulative dose and dose equivalent over time", ylabel="cumulative dose [µGy] or [µSv]")
    axes.legend(handles=handles, loc="upper left", **WHITE_BOX)


def plot_high_voltage(axes, time, records, setpoint):
    band = {"color": VOLTAGE_COLOR, "linewidth": 0.8, "linestyle": "--"}
    for edge in (setpoint - VOLTAGE_BAND, setpoint + VOLTAGE_BAND):
        axes.axhline(edge, **band)
    axes.plot(time, [row.high_voltage for row in records], color=VOLTAGE_COLOR, **THIN_LINE)
    axes.set(title="High voltage of the detector over time", ylabel="high voltage [V]")
    axes.legend(handles=[Line2D([], [], label=f"setpoint {setpoint:g} V ± {VOLTAGE_BAND} V", **band)], loc="best")


def edges(spectrum):
    return np.append(spectrum.lower_edge, spectrum.lower_edge[-1] + spectrum.width[-1])


def plot_spectra(axes, accumulated, merged, join, parts=()):
    hi_gain = accumulated.hi_gain
    for spectrum, color, label in (
        (hi_gain, HI_GAIN_COLOR, "hi-gain MCA, 0.1 keV/µm channels"),
        (accumulated.lo_gain, LO_GAIN_COLOR, f"lo-gain MCA, {accumulated.lo_gain.width[0]:g} keV/µm channels"),
        (merged, INK, "merged spectrum"),
    ):
        axes.stairs(spectrum.counts / spectrum.width, edges(spectrum), baseline=None, color=color, label=label)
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
    axes.text(join, 1.0, f" join at {join:g} keV/µm", transform=axes.get_xaxis_transform(), va="top", fontsize=8)
    axes.annotate(
        f"last hi-gain channel, an overflow: {hi_gain.counts[-1]:,} events",
        (edges(hi_gain)[-1], hi_gain.counts[-1] / hi_gain.width[-1]),
        xytext=(6, 0),
        textcoords="offset points",
        va="center",
        color=QUIET_INK,
        fontsize=8,
    )
    axes.set(
        title=f"Spectrum of all {accumulated.minutes} minutes, merged from the two MCAs",
        ylabel="counts per keV/µm, log scale",
        yscale="log",
    )
    axes.legend(loc="lower left")


def dose_distribution_on_log_bins(merged, per_decade=BINS_PER_DECADE):
    centre = merged.lower_edge + merged.width / 2
    dose = centre * merged.counts
    lowest = max(merged.lower_edge[0], LOWEST_LINEAL_ENERGY)
    decades = np.log10(edges(merged)[-1] / lowest)
    log_edges = np.logspace(np.log10(lowest), np.log10(edges(merged)[-1]), num=round(per_decade * decades) + 1)
    below = np.interp(log_edges, edges(merged), np.concatenate([[0], np.cumsum(dose)]))
    share = np.diff(below) / dose.sum() / np.diff(np.log(log_edges))
    return log_edges, share


def plot_dose_distribution(axes, merged):
    log_edges, share = dose_distribution_on_log_bins(merged)
    axes.stairs(share, log_edges, baseline=None, color=INK)
    axes.set_ylim(bottom=0)
    axes.set(
        title="Dose distribution y·d(y): equal areas are equal shares of the dose",
        xlabel="lineal energy y [keV/µm], log scale",
        ylabel="y·d(y)",
    )


def plot_dose_and_spectrum(records, cumulative, setpoint, accumulated, merged, parts, join, name, path):
    time = np.array([row.time for row in records], dtype="datetime64[s]")
    faults = voltage_faults(records, setpoint, time)
    figure = Figure(figsize=(14, 8), layout="constrained")
    left, right = figure.add_gridspec(1, 2)
    times = left.subgridspec(2, 1, height_ratios=(3, 2))
    lineal = right.subgridspec(2, 1)
    dose = figure.add_subplot(times[0])
    voltage = figure.add_subplot(times[1], sharex=dose)
    spectra = figure.add_subplot(lineal[0])
    distribution = figure.add_subplot(lineal[1], sharex=spectra)
    for axes in (dose, voltage):
        shade(axes, faults, ("voltage",))
    plot_cumulative_dose(dose, time, cumulative)
    plot_high_voltage(voltage, time, records, setpoint)
    plot_spectra(spectra, accumulated, merged, join, parts if all(part.minutes for part in parts) else ())
    plot_dose_distribution(distribution, merged)
    for axes in (dose, voltage, spectra, distribution):
        axes.grid()
    for axes in (dose, spectra):
        axes.tick_params(labelbottom=False)
    locator = mdates.AutoDateLocator()
    voltage.xaxis.set_major_locator(locator)
    voltage.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    voltage.set_xlabel("time [detector clock]")
    distribution.set_xscale("log")
    distribution.set_xlim(LOWEST_LINEAL_ENERGY, edges(merged)[-1])
    distribution.xaxis.set_major_formatter("{x:g}")
    figure.suptitle(f"{name}, {records[0].time:%d %b %Y}", x=0.01, ha="left")
    figure.savefig(path)
