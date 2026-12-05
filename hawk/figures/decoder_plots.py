"""Plots of the decoded detector file: dose rates, cumulative dose and the spectrum."""

import numpy as np
from matplotlib.patches import Patch

from hawk.analysis.corrections import runs
from hawk.figures.comparison import HALF_ROW
from hawk.figures.dos_plots import LOWEST_LINEAL_ENERGY, edges, plot_spectra
from hawk.figures.style import (
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    FILL,
    TEMPERATURE_COLOR,
    frame,
    panel,
    save,
    time_axis,
    tint,
)

BURST_BAND = {"facecolor": tint(TEMPERATURE_COLOR, 0.35), "linewidth": 0}
POISSON_BAND = {"alpha": 0.3, "linewidth": 0, "label": "Poisson counting, 1 sigma"}
WRITTEN, OF_THE_SPECTRA, HIGH_LET, HIGH_LET_ERROR, WITHOUT_THE_BURSTS, ERROR_WITHOUT_THE_BURSTS = range(6)
LINE, WIDE_LINE, DASHED_LINE, DOTTED_LINE, DASH_DOTTED_LINE = (
    {"linewidth": 1.2},
    {"linewidth": 2.6},
    {"linewidth": 1.2, "linestyle": "--"},
    {"linewidth": 1.2, "linestyle": ":"},
    {"linewidth": 1.2, "linestyle": "-."},
)


def shade_bursts(axes, time, burst):
    """Shade each run of burst rows (counts jumps that are not radiation) on the axes."""
    for rows in runs(burst):
        axes.axvspan(time[rows[0]] - HALF_ROW, time[rows[-1]] + HALF_ROW, **BURST_BAND)


def plot_rates(axes, time, rows, burst):
    """Draw the dose rate and the dose equivalent rate on a log scale, with the burst band in the legend."""
    dose_equivalent_rate = [row.dose_equivalent_rate for row in rows]
    axes.plot(
        time, dose_equivalent_rate, color=DOSE_EQUIVALENT_COLOR, label="dose equivalent rate [µSv/h]", **WIDE_LINE
    )
    axes.plot(time, [row.dose_rate for row in rows], color=DOSE_COLOR, label="dose rate [µGy/h]", **LINE)
    axes.set(ylabel="rate [µGy/h] or [µSv/h], log scale", yscale="log")
    axes.yaxis.set_major_formatter("{x:g}")
    band = [Patch(label="burst: a jump of the counts that is not radiation", **BURST_BAND)] * bool(burst.any())
    handles = axes.get_legend_handles_labels()[0] + band
    panel(axes, "a", "Dose rate and dose equivalent rate over time, as the detector wrote them", handles)


def plot_cumulative_doses(axes, time, cumulative, border):
    """Draw four cumulative doses and the Poisson band of the high-LET one."""
    last = cumulative[-1]
    high_let, error = cumulative[:, HIGH_LET], cumulative[:, HIGH_LET_ERROR]
    end_value = f"{last[HIGH_LET]:.3f} ± {last[HIGH_LET_ERROR]:.3f} µGy"
    without_the_bursts = f"{last[WITHOUT_THE_BURSTS]:.3f} ± {last[ERROR_WITHOUT_THE_BURSTS]:.3f} µGy"
    for column, line, label in (
        (WRITTEN, LINE, "all lineal energies, as the detector wrote it"),
        (OF_THE_SPECTRA, DASHED_LINE, "all lineal energies, from the spectra"),
        (HIGH_LET, DOTTED_LINE, f"high-LET only: above {border:g} keV/µm, from the spectra: {end_value}"),
        (WITHOUT_THE_BURSTS, DASH_DOTTED_LINE, f"high-LET only, without the bursts: {without_the_bursts}"),
    ):
        axes.plot(time, cumulative[:, column], color=DOSE_COLOR, label=label, **line)
    axes.fill_between(time, high_let - error, high_let + error, color=DOSE_COLOR, **POISSON_BAND)
    axes.set_ylim(bottom=0)
    axes.set_ylabel("cumulative dose [µGy]")
    panel(axes, "b", "Cumulative dose over time", ncols=1)


def plot_spectra_with_the_high_let_part(axes, accumulated, merged, join, border):
    """Draw the spectrum of the whole file and shade the high-LET part."""
    highest = edges(merged)[-1]
    axes.axvspan(border, highest, facecolor=FILL, zorder=0, label=f"high-LET: above {border:g} keV/µm")
    plot_spectra(axes, accumulated, merged, join, panelled=False)
    axes.set(xscale="log", xlim=(LOWEST_LINEAL_ENERGY, highest), xlabel="lineal energy y [keV/µm], log scale")
    axes.xaxis.set_major_formatter("{x:g}")
    panel(axes, "c", f"Spectrum of all {accumulated.minutes} minutes, with the high-LET part", ncols=1)


def plot_rates_dose_and_spectrum(
    rows, cumulative, burst, accumulated, merged, join, border, written_over_the_spectra, cutoff, name, path
):
    """Make and save the figure: rates, cumulative dose and spectrum side by side."""
    # Time column as datetime64 for the shared time axis.
    time = np.array([row.time for row in rows], dtype="datetime64[s]")
    below, above = written_over_the_spectra
    sentence = (
        "The dose rate and the dose equivalent rate as the detector wrote them, the dose that adds up from them, and "
        f"the spectrum of the whole file. The detector wrote {below:.2f} times the dose of the spectra below "
        f"{cutoff:g} keV/µm, and {above:.2f} times above."
    )
    title = f"{name}, {rows[0].time:%d %b %Y}: dose rates, cumulative dose and spectrum from our decoder"
    figure = frame(14, 8, title, sentence, name)
    # Left column holds the two time plots, the right column holds the spectrum.
    left, right = figure.add_gridspec(1, 2)
    times = left.subgridspec(2, 1)
    rates = figure.add_subplot(times[0])
    doses = figure.add_subplot(times[1], sharex=rates)
    spectra = figure.add_subplot(right)
    for axes in (rates, doses):
        shade_bursts(axes, time, burst)
    plot_rates(rates, time, rows, burst)
    plot_cumulative_doses(doses, time, cumulative, border)
    plot_spectra_with_the_high_let_part(spectra, accumulated, merged, join, border)
    for axes in (rates, doses):
        time_axis(axes, "time [detector clock]")
    save(figure, path)
