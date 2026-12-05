import matplotlib.dates as mdates
import numpy as np
from matplotlib.figure import Figure
from matplotlib.patches import Patch

from hawk.analysis.corrections import runs
from hawk.figures.comparison import HALF_ROW, WHITE_BOX, tint
from hawk.figures.dos_plots import LOWEST_LINEAL_ENERGY, edges, plot_spectra
from hawk.figures.plots import DOSE_COLOR, DOSE_EQUIVALENT_COLOR

HIGH_LET_COLOR = "#b0449c"
BURST_BAND = {"facecolor": tint("#f2a600", 0.35), "linewidth": 0}
WRITTEN, OF_THE_SPECTRA, HIGH_LET, HIGH_LET_ERROR, WITHOUT_THE_BURSTS, ERROR_WITHOUT_THE_BURSTS = range(6)
LINE, WIDE_LINE, DASHED_LINE = {"linewidth": 1.2}, {"linewidth": 2.6}, {"linewidth": 1.2, "linestyle": "--"}
ROOM_FOR_THE_LEGEND, ROOM_FOR_THE_LEGEND_ON_A_LOG_AXIS = 1.4, 8
ROOM_FOR_THE_LEGEND_WITH_ITS_TITLE = 1.6


def shade_bursts(axes, time, burst):
    for rows in runs(burst):
        axes.axvspan(time[rows[0]] - HALF_ROW, time[rows[-1]] + HALF_ROW, **BURST_BAND)


def plot_rates(axes, time, rows, burst):
    dose_equivalent_rate = [row.dose_equivalent_rate for row in rows]
    axes.plot(
        time, dose_equivalent_rate, color=DOSE_EQUIVALENT_COLOR, label="dose equivalent rate [µSv/h]", **WIDE_LINE
    )
    axes.plot(time, [row.dose_rate for row in rows], color=DOSE_COLOR, label="dose rate [µGy/h]", **LINE)
    axes.set(
        title="Dose rate and dose equivalent rate over time, as the detector wrote them",
        ylabel="rate [µGy/h] or [µSv/h], log scale",
        yscale="log",
    )
    axes.set_ylim(top=ROOM_FOR_THE_LEGEND_ON_A_LOG_AXIS * max(dose_equivalent_rate))
    band = [Patch(label="burst: a jump of the counts that is not radiation", **BURST_BAND)] * bool(burst.any())
    axes.legend(handles=axes.get_legend_handles_labels()[0] + band, loc="upper left", **WHITE_BOX)


def plot_cumulative_doses(axes, time, cumulative, border, written_over_the_spectra, cutoff):
    last = cumulative[-1]
    high_let = f"{last[HIGH_LET]:.3f} ± {last[HIGH_LET_ERROR]:.3f} µGy"
    without_the_bursts = f"{last[WITHOUT_THE_BURSTS]:.3f} ± {last[ERROR_WITHOUT_THE_BURSTS]:.3f} µGy"
    for column, color, line, label in (
        (WRITTEN, DOSE_COLOR, LINE, "all lineal energies, as the detector wrote it"),
        (OF_THE_SPECTRA, DOSE_COLOR, DASHED_LINE, "all lineal energies, from the spectra"),
        (HIGH_LET, HIGH_LET_COLOR, LINE, f"high-LET only: above {border:g} keV/µm, from the spectra: {high_let}"),
        (WITHOUT_THE_BURSTS, HIGH_LET_COLOR, DASHED_LINE, f"high-LET only, without the bursts: {without_the_bursts}"),
    ):
        axes.plot(time, cumulative[:, column], color=color, label=label, **line)
    axes.set_ylim(0, ROOM_FOR_THE_LEGEND_WITH_ITS_TITLE * cumulative.max())
    axes.set(title="Cumulative dose over time", ylabel="cumulative dose [µGy]")
    below, above = written_over_the_spectra
    axes.legend(
        loc="upper left",
        title=f"the detector wrote {below:.2f} times the dose of the spectra below {cutoff:g} keV/µm, "
        f"and {above:.2f} times above",
        title_fontsize="small",
        alignment="left",
        **WHITE_BOX,
    )


def plot_spectra_with_the_high_let_part(axes, accumulated, merged, join, border):
    highest = edges(merged)[-1]
    axes.axvspan(
        border, highest, facecolor=tint(HIGH_LET_COLOR, 0.12), zorder=0, label=f"high-LET: above {border:g} keV/µm"
    )
    plot_spectra(axes, accumulated, merged, join)
    axes.legend(loc="lower left", **WHITE_BOX)
    axes.set(xscale="log", xlim=(LOWEST_LINEAL_ENERGY, highest), xlabel="lineal energy y [keV/µm], log scale")
    axes.xaxis.set_major_formatter("{x:g}")


def plot_rates_dose_and_spectrum(
    rows, cumulative, burst, accumulated, merged, join, border, written_over_the_spectra, cutoff, name, path
):
    time = np.array([row.time for row in rows], dtype="datetime64[s]")
    figure = Figure(figsize=(14, 8), layout="constrained")
    left, right = figure.add_gridspec(1, 2)
    times = left.subgridspec(2, 1)
    rates = figure.add_subplot(times[0])
    doses = figure.add_subplot(times[1], sharex=rates)
    spectra = figure.add_subplot(right)
    for axes in (rates, doses):
        shade_bursts(axes, time, burst)
    plot_rates(rates, time, rows, burst)
    plot_cumulative_doses(doses, time, cumulative, border, written_over_the_spectra, cutoff)
    plot_spectra_with_the_high_let_part(spectra, accumulated, merged, join, border)
    for axes in (rates, doses, spectra):
        axes.grid()
    rates.tick_params(labelbottom=False)
    locator = mdates.AutoDateLocator()
    doses.xaxis.set_major_locator(locator)
    doses.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    doses.set_xlabel("time [detector clock]")
    figure.suptitle(f"{name}, {rows[0].time:%d %b %Y}", x=0.01, ha="left")
    figure.savefig(path)
