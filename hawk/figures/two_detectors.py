import argparse
from pathlib import Path
from typing import NamedTuple

import matplotlib.dates as mdates
import numpy as np
from matplotlib.figure import Figure

from hawk.analysis.spectrum import Spectrum
from hawk.figures.comparison import WHITE_BOX
from hawk.figures.decoder_plots import ROOM_FOR_THE_LEGEND
from hawk.figures.dos_plots import LOWEST_LINEAL_ENERGY, edges

COLORS = ("#6a4ce2", "#008a17")
DOSE_RATE, DOSE_EQUIVALENT_RATE, BURST = 0, 1, 8
HIGH_LET_DOSE_AND_ITS_ERROR, WITHOUT_THE_BURSTS_AND_ITS_ERROR = (4, 5), (6, 7)
LARGEST_ROW_SHIFT = 10
LINE, DASHED_LINE = {"linewidth": 1.1}, {"linewidth": 1.1, "linestyle": "--"}
DOTS = {"linestyle": "none", "marker": "o", "markersize": 2.5}


class Detector(NamedTuple):
    name: str
    time: np.ndarray
    values: np.ndarray
    spectrum: Spectrum


def read_detector(folder, name):
    cells = [line.split(", ") for line in (folder / f"{name}_dose.dat").read_text(encoding="utf-8").splitlines()[1:]]
    time = np.array([cell[0] for cell in cells], dtype="datetime64[s]")
    values = np.array([cell[1:] for cell in cells], dtype=float)
    spectrum = Spectrum(*np.loadtxt(folder / f"{name}_spectrum.dat", delimiter=",", skiprows=1).T)
    return Detector(name, time, values, spectrum)


def paired_rows(first, second, row_shift):
    rows = np.arange(max(0, -row_shift), min(len(second.time), len(first.time) - row_shift))
    return rows + row_shift, rows


def agreement(first, second, row_shift):
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    dose_rates = (first.values[rows_of_the_first, DOSE_RATE], second.values[rows_of_the_second, DOSE_RATE])
    return np.corrcoef(np.log10(dose_rates))[0, 1]


def on_the_clock_of(first, second):
    shifts = range(-LARGEST_ROW_SHIFT, LARGEST_ROW_SHIFT + 1)
    row_shift = max(shifts, key=lambda shift: agreement(first, second, shift))
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    clock_shift = np.median(second.time[rows_of_the_second] - first.time[rows_of_the_first])
    return first._replace(time=first.time + clock_shift), clock_shift, row_shift, agreement(first, second, row_shift)


def high_let_gap(first, second, row_shift):
    detectors, rows = (first, second), paired_rows(first, second, row_shift)
    no_burst = np.all([detector.values[pair, BURST] == 0 for detector, pair in zip(detectors, rows)], axis=0)
    dose, error = HIGH_LET_DOSE_AND_ITS_ERROR
    doses = np.array([np.diff(d.values[:, dose], prepend=0)[pair[no_burst]].sum() for d, pair in zip(detectors, rows)])
    squares = [np.diff(d.values[:, error] ** 2, prepend=0)[pair[no_burst]].sum() for d, pair in zip(detectors, rows)]
    errors = np.sqrt(squares)
    gap = doses[1] - doses[0]
    return doses, errors, 100 * gap / doses[0], gap / np.hypot(*errors)


def plot_over_time(axes, detectors, column, title, ylabel, line, **scale):
    for detector, color in zip(detectors, COLORS):
        axes.plot(detector.time, detector.values[:, column], color=color, label=detector.name, **line)
    axes.set(title=title, ylabel=ylabel, **scale)


def plot_quality_factor(axes, detectors):
    for detector, color in zip(detectors, COLORS):
        quality_factor = detector.values[:, DOSE_EQUIVALENT_RATE] / detector.values[:, DOSE_RATE]
        axes.plot(detector.time, quality_factor, color=color, **DOTS)
    axes.set(title="Quality factor Q of each minute: dose equivalent / dose", ylabel="Q, log scale", yscale="log")
    axes.yaxis.set_major_formatter("{x:g}")


def plot_cumulative_high_let_dose(axes, detectors):
    for detector, color in zip(detectors, COLORS):
        for (dose, error), line, name in (
            (HIGH_LET_DOSE_AND_ITS_ERROR, LINE, detector.name),
            (WITHOUT_THE_BURSTS_AND_ITS_ERROR, DASHED_LINE, f"{detector.name} without its bursts"),
        ):
            last = f"{detector.values[-1, dose]:.3f} ± {detector.values[-1, error]:.3f} µGy at the end"
            axes.plot(detector.time, detector.values[:, dose], color=color, label=f"{name}: {last}", **line)
    axes.set_ylim(0, ROOM_FOR_THE_LEGEND * axes.get_ylim()[1])
    axes.set(title="Cumulative high-LET dose over time, with its counting error", ylabel="cumulative dose [µGy]")
    axes.legend(loc="upper left", **WHITE_BOX)


def plot_spectra(axes, detectors):
    for detector, color in zip(detectors, COLORS):
        spectrum = detector.spectrum
        counts_per_width = spectrum.counts / spectrum.width
        axes.stairs(counts_per_width, edges(spectrum), baseline=None, color=color, label=detector.name)
    highest = max(edges(detector.spectrum)[-1] for detector in detectors)
    axes.set(
        title="Merged spectrum of the whole flight",
        xlabel="lineal energy y [keV/µm], log scale",
        ylabel="counts per keV/µm, log scale",
        xscale="log",
        yscale="log",
        xlim=(LOWEST_LINEAL_ENERGY, highest),
    )
    axes.xaxis.set_major_formatter("{x:g}")
    axes.legend(loc="upper right", **WHITE_BOX)


def compare(folder, first_name, second_name):
    second = read_detector(folder, second_name)
    first, clock_shift, row_shift, correlation = on_the_clock_of(read_detector(folder, first_name), second)
    detectors = (first, second)
    figure = Figure(figsize=(14, 9), layout="constrained")
    left, right = figure.add_gridspec(1, 2)
    over_time = left.subgridspec(3, 1)
    other = right.subgridspec(2, 1, height_ratios=(3, 2))
    dose_rate = figure.add_subplot(over_time[0])
    dose_equivalent_rate = figure.add_subplot(over_time[1], sharex=dose_rate)
    quality_factor = figure.add_subplot(over_time[2], sharex=dose_rate)
    spectra = figure.add_subplot(other[0])
    high_let = figure.add_subplot(other[1])
    plot_over_time(
        dose_rate, detectors, DOSE_RATE, "Dose rate over time", "dose rate [µGy/h], log scale", LINE, yscale="log"
    )
    plot_over_time(
        dose_equivalent_rate,
        detectors,
        DOSE_EQUIVALENT_RATE,
        "Dose equivalent rate over time",
        "dose equivalent rate [µSv/h], log scale",
        LINE,
        yscale="log",
    )
    dose_rate.legend(loc="upper left", **WHITE_BOX)
    plot_quality_factor(quality_factor, detectors)
    plot_spectra(spectra, detectors)
    plot_cumulative_high_let_dose(high_let, detectors)
    for axes in (dose_rate, dose_equivalent_rate, quality_factor, spectra, high_let):
        axes.grid()
    for axes in (dose_rate, dose_equivalent_rate):
        axes.tick_params(labelbottom=False)
    for axes in (quality_factor, high_let):
        locator = mdates.AutoDateLocator()
        axes.xaxis.set_major_locator(locator)
        axes.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
        axes.set_xlabel(f"time [clock of {second.name}]")
    doses, errors, percent, sigmas = high_let_gap(first, second, row_shift)
    high_let.text(
        0.98,
        0.04,
        "paired minutes without bursts:\n"
        f"{doses[0]:.3f} ± {errors[0]:.3f} against {doses[1]:.3f} ± {errors[1]:.3f} µGy,\n"
        f"a gap of {percent:.0f} % = {sigmas:.1f} times its counting error",
        transform=high_let.transAxes,
        ha="right",
        va="bottom",
        bbox={"facecolor": "white", "edgecolor": "none", "alpha": 0.9},
    )
    seconds = clock_shift / np.timedelta64(1, "s")
    figure.suptitle(
        f"Two detectors on one flight: {first.name} and {second.name}\n"
        f"The clock of {first.name} is moved by {seconds:,.0f} s. "
        f"After that, the logarithms of the two dose rates correlate with r = {correlation:.2f}.",
        x=0.01,
        ha="left",
    )
    figure.savefig(folder / "comparison.png")


def main():
    parser = argparse.ArgumentParser(
        description="Compare two detectors on one flight, from the results of hawk.analysis.decoder. Move the clock of the "
        "first detector to the clock of the second one, and draw both in one figure, comparison.png."
    )
    parser.add_argument("folder", type=Path, help="the folder with the results, for example results/5_decoder")
    parser.add_argument("first", help="the name of the first binary file without its extension, for example E0001011")
    parser.add_argument("second", help="the name of the second one, for example D2103241. Its clock stays")
    args = parser.parse_args()
    compare(args.folder, args.first, args.second)


if __name__ == "__main__":
    main()
