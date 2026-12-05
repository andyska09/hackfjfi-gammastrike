"""Figure that compares two detectors flown together, after moving them to one clock."""

import argparse
from pathlib import Path
from typing import NamedTuple

import numpy as np
from matplotlib.patches import Patch

from hawk.analysis.spectrum import Spectrum
from hawk.figures.decoder_plots import POISSON_BAND
from hawk.figures.dos_plots import LOWEST_LINEAL_ENERGY, edges
from hawk.figures.style import (
    DISAGREEMENT_COLOR,
    FIRST_DETECTOR_COLOR,
    SECOND_DETECTOR_COLOR,
    frame,
    panel,
    save,
    time_axis,
)

DOSE_RATE, DOSE_EQUIVALENT_RATE, BURST = 0, 1, 8
HIGH_LET_DOSE_AND_ITS_ERROR, WITHOUT_THE_BURSTS_AND_ITS_ERROR = (4, 5), (6, 7)
LARGEST_ROW_SHIFT = 10
DISAGREEMENT_FACTOR = 3
DISAGREEMENT_HEADER = (
    "# time [clock of the second detector], dose_rate_first [uGy/h], dose_rate_second [uGy/h], ratio / median ratio"
)
LOOKS = ({"color": FIRST_DETECTOR_COLOR, "linewidth": 1.6}, {"color": SECOND_DETECTOR_COLOR, "linewidth": 0.7})
DOTS = (
    {"color": FIRST_DETECTOR_COLOR, "linestyle": "none", "marker": "o", "markersize": 2.5},
    {"color": SECOND_DETECTOR_COLOR, "linestyle": "none", "marker": "x", "markersize": 3},
)


class Detector(NamedTuple):
    """One detector: its name, minute times, dose table and merged spectrum."""

    name: str
    time: np.ndarray
    values: np.ndarray
    spectrum: Spectrum


def read_detector(folder, name):
    """Read the dose and spectrum files that the decoder wrote for one detector."""
    # Skip the header line, then split each line into cells.
    cells = [line.split(", ") for line in (folder / f"{name}_dose.dat").read_text(encoding="utf-8").splitlines()[1:]]
    time = np.array([cell[0] for cell in cells], dtype="datetime64[s]")
    values = np.array([cell[1:] for cell in cells], dtype=float)
    spectrum = Spectrum(*np.loadtxt(folder / f"{name}_spectrum.dat", delimiter=",", skiprows=1).T)
    return Detector(name, time, values, spectrum)


def paired_rows(first, second, row_shift):
    """Return the row numbers of the two detectors that belong together for a given row shift."""
    rows = np.arange(max(0, -row_shift), min(len(second.time), len(first.time) - row_shift))
    return rows + row_shift, rows


def agreement(first, second, row_shift):
    """Return the correlation of the log dose rates of the two detectors for a row shift."""
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    dose_rates = (first.values[rows_of_the_first, DOSE_RATE], second.values[rows_of_the_second, DOSE_RATE])
    return np.corrcoef(np.log10(dose_rates))[0, 1]


def on_the_clock_of(first, second):
    """Find the row shift that fits best and move the first detector to the clock of the second."""
    # Try every row shift and keep the one with the best correlation.
    shifts = range(-LARGEST_ROW_SHIFT, LARGEST_ROW_SHIFT + 1)
    row_shift = max(shifts, key=lambda shift: agreement(first, second, shift))
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    # The clock offset is the median time difference of the paired minutes.
    clock_shift = np.median(second.time[rows_of_the_second] - first.time[rows_of_the_first])
    return first._replace(time=first.time + clock_shift), clock_shift, row_shift, agreement(first, second, row_shift)


def disagreement(first, second, row_shift):
    """Return the rows where the dose rate ratio is more than DISAGREEMENT_FACTOR from its median."""
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    ratio = first.values[rows_of_the_first, DOSE_RATE] / second.values[rows_of_the_second, DOSE_RATE]
    # Off means the ratio is more than DISAGREEMENT_FACTOR times from the median ratio.
    off = np.abs(np.log10(ratio / np.median(ratio))) > np.log10(DISAGREEMENT_FACTOR)
    return rows_of_the_first[off], rows_of_the_second[off]


def disagreement_lines(first, second, row_shift):
    """Return one text line for each disagreeing minute, for disagreement.dat."""
    rows_of_the_first, rows_of_the_second = paired_rows(first, second, row_shift)
    ratio = first.values[rows_of_the_first, DOSE_RATE] / second.values[rows_of_the_second, DOSE_RATE]
    median = np.median(ratio)
    off_first, off_second = disagreement(first, second, row_shift)
    return [
        f"{second.time[b]}, {first.values[a, DOSE_RATE]:.5f}, {second.values[b, DOSE_RATE]:.5f}, "
        f"{first.values[a, DOSE_RATE] / second.values[b, DOSE_RATE] / median:.2f}"
        for a, b in zip(off_first, off_second)
    ]


def high_let_dose_without(detector, rows):
    """Return the final high-LET dose and its error after removing the given rows."""
    dose_column, error_column = HIGH_LET_DOSE_AND_ITS_ERROR
    dose, variance = detector.values[:, dose_column], detector.values[:, error_column] ** 2
    # Doses add up, so a removed minute is the step of the cumulative value; errors add as variances.
    dose_left_out, variance_left_out = np.diff(dose, prepend=0)[rows].sum(), np.diff(variance, prepend=0)[rows].sum()
    return dose[-1] - dose_left_out, np.sqrt(variance[-1] - variance_left_out)


def high_let_comparison(first, second, rows_of_the_first, rows_of_the_second, minutes):
    """Return a text line with the high-LET dose difference and ratio of the two detectors."""
    dose_first, error_first = high_let_dose_without(first, rows_of_the_first)
    dose_second, error_second = high_let_dose_without(second, rows_of_the_second)
    return (
        f"# high-LET dose, {minutes}: {first.name} - {second.name} = {dose_first - dose_second:.3f} +- "
        f"{np.hypot(error_first, error_second):.3f} uGy (Poisson counting, 1 sigma), "
        f"ratio {first.name} / {second.name} = {dose_first / dose_second:.2f}"
    )


def high_let_gap(first, second, row_shift):
    """Return the high-LET doses of the paired minutes without bursts, their errors, and the gap between them."""
    detectors, rows = (first, second), paired_rows(first, second, row_shift)
    # Keep only the minutes without a burst in both detectors.
    no_burst = np.all([detector.values[pair, BURST] == 0 for detector, pair in zip(detectors, rows)], axis=0)
    dose, error = HIGH_LET_DOSE_AND_ITS_ERROR
    doses = np.array([np.diff(d.values[:, dose], prepend=0)[pair[no_burst]].sum() for d, pair in zip(detectors, rows)])
    squares = [np.diff(d.values[:, error] ** 2, prepend=0)[pair[no_burst]].sum() for d, pair in zip(detectors, rows)]
    errors = np.sqrt(squares)
    gap = doses[1] - doses[0]
    return doses, errors, 100 * gap / doses[0], gap / np.hypot(*errors)


def shade_disagreement(axes, first, rows):
    """Shade a one-minute band at each disagreeing minute."""
    for row in rows:
        axes.axvspan(
            first.time[row] - np.timedelta64(30, "s"),
            first.time[row] + np.timedelta64(30, "s"),
            color=DISAGREEMENT_COLOR,
            alpha=0.4,
            linewidth=0,
        )


def plot_over_time(axes, detectors, column, ylabel, **scale):
    """Draw one column of both detectors over time."""
    for detector, look in zip(detectors, LOOKS):
        axes.plot(detector.time, detector.values[:, column], label=detector.name, **look)
    axes.set(ylabel=ylabel, **scale)
    axes.yaxis.set_major_formatter("{x:g}")


def plot_quality_factor(axes, detectors):
    """Draw the quality factor Q = dose equivalent / dose of each minute."""
    for detector, dots in zip(detectors, DOTS):
        quality_factor = detector.values[:, DOSE_EQUIVALENT_RATE] / detector.values[:, DOSE_RATE]
        axes.plot(detector.time, quality_factor, label=detector.name, **dots)
    axes.set(ylabel="Q [1], log scale", yscale="log")
    axes.yaxis.set_major_formatter("{x:g}")


def plot_cumulative_high_let_dose(axes, detectors):
    """Draw the cumulative high-LET dose with its counting error band, with and without bursts."""
    for detector, look in zip(detectors, LOOKS):
        for (dose, error), line, name in (
            (HIGH_LET_DOSE_AND_ITS_ERROR, look, detector.name),
            (WITHOUT_THE_BURSTS_AND_ITS_ERROR, {**look, "linestyle": "--"}, f"{detector.name} without its bursts"),
        ):
            last = f"{detector.values[-1, dose]:.3f} ± {detector.values[-1, error]:.3f} µGy at the end"
            axes.plot(detector.time, detector.values[:, dose], label=f"{name}: {last}", **line)
        dose, error = (detector.values[:, column] for column in HIGH_LET_DOSE_AND_ITS_ERROR)
        axes.fill_between(detector.time, dose - error, dose + error, color=look["color"], **POISSON_BAND)
    axes.set_ylim(bottom=0)
    axes.set(ylabel="cumulative dose [µGy]")


def plot_spectra(axes, detectors):
    """Draw the merged spectra of both detectors on log axes."""
    for detector, look in zip(detectors, LOOKS):
        spectrum = detector.spectrum
        counts_per_width = spectrum.counts / spectrum.width
        axes.stairs(counts_per_width, edges(spectrum), baseline=None, label=detector.name, **look)
    highest = max(edges(detector.spectrum)[-1] for detector in detectors)
    axes.set(
        xlabel="lineal energy y [keV/µm], log scale",
        ylabel="counts per keV/µm, log scale",
        xscale="log",
        yscale="log",
        xlim=(LOWEST_LINEAL_ENERGY, highest),
    )
    axes.xaxis.set_major_formatter("{x:g}")


def compare(folder, first_name, second_name):
    """Compare two detectors, write disagreement.dat and save comparison.png in the folder."""
    second = read_detector(folder, second_name)
    first, clock_shift, row_shift, correlation = on_the_clock_of(read_detector(folder, first_name), second)
    off_first, off_second = disagreement(first, second, row_shift)
    lines = [
        high_let_comparison(first, second, [], [], "whole files"),
        high_let_comparison(first, second, off_first, off_second, f"without the {len(off_first)} disagreeing minutes"),
        DISAGREEMENT_HEADER,
        *disagreement_lines(first, second, row_shift),
    ]
    (folder / "disagreement.dat").write_text("\n".join(lines) + "\n", encoding="utf-8")
    detectors = (first, second)
    seconds = clock_shift / np.timedelta64(1, "s")
    doses, errors, percent, sigmas = high_let_gap(first, second, row_shift)
    figure = frame(
        14,
        9,
        f"Two detectors on one flight: {first.name} and {second.name}",
        f"The clock of {first.name} is moved by {seconds:,.0f} s. "
        f"After that, the logarithms of the two dose rates correlate with r = {correlation:.2f}. "
        f"The yellow bands mark {len(off_first)} minutes where the two disagree more than {DISAGREEMENT_FACTOR} "
        "times (listed in disagreement.dat). The high-LET dose of the paired minutes without bursts is "
        f"{doses[0]:.3f} ± {errors[0]:.3f} against {doses[1]:.3f} ± {errors[1]:.3f} µGy, "
        f"a gap of {percent:.0f} % = {sigmas:.1f} times its counting error.",
        f"{first.name}_dose.dat, {second.name}_dose.dat, {first.name}_spectrum.dat, {second.name}_spectrum.dat",
    )
    # Left column: three plots over time. Right column: spectrum and high-LET dose.
    left, right = figure.add_gridspec(1, 2)
    over_time = left.subgridspec(3, 1)
    other = right.subgridspec(2, 1, height_ratios=(3, 2))
    dose_rate = figure.add_subplot(over_time[0])
    dose_equivalent_rate = figure.add_subplot(over_time[1], sharex=dose_rate)
    quality_factor = figure.add_subplot(over_time[2], sharex=dose_rate)
    spectra = figure.add_subplot(other[0])
    high_let = figure.add_subplot(other[1])
    plot_over_time(dose_rate, detectors, DOSE_RATE, "dose rate [µGy/h], log scale", yscale="log")
    plot_over_time(
        dose_equivalent_rate, detectors, DOSE_EQUIVALENT_RATE, "dose equivalent rate [µSv/h], log scale", yscale="log"
    )
    for axes in (dose_rate, dose_equivalent_rate, quality_factor):
        shade_disagreement(axes, first, off_first)
    plot_quality_factor(quality_factor, detectors)
    plot_spectra(spectra, detectors)
    plot_cumulative_high_let_dose(high_let, detectors)
    band = Patch(facecolor=DISAGREEMENT_COLOR, alpha=0.4, linewidth=0, label=f"disagree > {DISAGREEMENT_FACTOR} times")
    panel(dose_rate, "a", "Dose rate", handles=dose_rate.get_legend_handles_labels()[0] + [band])
    panel(dose_equivalent_rate, "b", "Dose equivalent rate")
    panel(quality_factor, "c", "Quality factor Q of each minute: dose equivalent / dose")
    panel(spectra, "d", "Merged spectrum of the whole flight")
    panel(high_let, "e", "Cumulative high-LET dose over time, with its counting error", ncols=1)
    for axes in (dose_rate, dose_equivalent_rate, quality_factor, high_let):
        time_axis(axes, f"time [clock of {second.name}]")
    save(figure, folder / "comparison.png")


def main():
    """Read the command line and compare the two detectors."""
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
