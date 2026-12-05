"""Compare the uncorrected and the corrected data of a flight in one figure."""

import argparse
from pathlib import Path
from types import SimpleNamespace

import cartopy.crs as ccrs
import matplotlib.dates as mdates
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import LogLocator, MaxNLocator

from hawk.analysis.corrections import SPEED_LIMIT_KMH, TEMPERATURE_BAND, VOLTAGE_BAND
from hawk.figures.plots import MAP_MARGIN, base_map, clock, first_and_last_fix
from hawk.figures.style import (
    AXIS,
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    FAULTS,
    HALO,
    INK,
    PAPER,
    QUIET_INK,
    RAW_COLOR,
    SMALL_SIZE,
    TEMPERATURE_COLOR,
    VOLTAGE_COLOR,
    frame,
    panel,
    save,
    time_axis,
)
from hawk.formats.table import HOURS_PER_ROW

RATES = (
    ("dose_rate", DOSE_COLOR, "dose rate [µGy/h]"),
    ("dose_equivalent_rate", DOSE_EQUIVALENT_COLOR, "dose equivalent rate [µSv/h]"),
)
TYPES = {
    "time": "datetime64[s]",
    "first": "datetime64[s]",
    "last": "datetime64[s]",
    "gps_status": str,
    "fault": str,
    "correction": str,
}
HALF_ROW = np.timedelta64(30, "s")
OFF_SCALE_BANDS = 6
ZOOM_MARGIN = 3
SENTENCE = (
    "Left: the GPS route of the flight before and after the correction, and a zoom on its start, where longitudes "
    "east of Greenwich were written as west. Right: the dose rate and the dose equivalent rate before and after "
    "the correction, the change that the correction made in percent, and the high voltage and the temperature of "
    "the detector. The bands mark the faulty sections, so each change of a rate can be traced to its fault."
)


def read_table(path):
    """Read a table file (header line, then comma separated rows) into a namespace of numpy columns."""
    header, *lines = Path(path).read_text(encoding="utf-8").splitlines()
    # Column names are the header words before the unit in brackets
    names = [name.split(" [")[0] for name in header.removeprefix("# ").split(", ")]
    columns = zip(*(line.split(", ") for line in lines))
    return SimpleNamespace(
        **{name: np.array(values, dtype=TYPES.get(name, float)) for name, values in zip(names, columns)}
    )


def flight_dose(table):
    """Return the total dose and the total dose equivalent of the flight, summed over the rows."""
    return table.dose_rate.sum() * HOURS_PER_ROW, table.dose_equivalent_rate.sum() * HOURS_PER_ROW


def ledger(uncorrected, corrected, sections):
    """Write the sentence that gives the dose before and after the correction and the share of the dose event."""
    (dose_before, equivalent_before), (dose_after, equivalent_after) = flight_dose(uncorrected), flight_dose(corrected)
    # Share of the corrected dose equivalent that falls in the dose event
    event = in_sections(corrected, sections, "dose_event")
    share = corrected.dose_equivalent_rate[event].sum() * HOURS_PER_ROW / equivalent_after * 100
    return (
        f"The correction changes the dose of the flight from {dose_before:.3f} to {dose_after:.3f} µGy and its dose "
        f"equivalent from {equivalent_before:.2f} to {equivalent_after:.2f} µSv. The dose event holds {share:.0f} % "
        "of the corrected dose equivalent."
    )


def corrected_by(table, correction):
    """Return the rows where the given correction was applied."""
    return np.array([correction in value.split("+") for value in table.correction])


def percent_change(corrected, uncorrected):
    """Return the change from uncorrected to corrected, in percent."""
    return (corrected / uncorrected - 1) * 100


def in_sections(table, sections, fault):
    """Return the rows that lie inside any section of the given fault."""
    inside = np.zeros(len(table.time), dtype=bool)
    for name, first, last in zip(sections.fault, sections.first, sections.last):
        if name == fault:
            inside |= (table.time >= first) & (table.time <= last)
    return inside


def shade(axes, sections, faults):
    """Colour a band over each section whose fault is in the list."""
    for fault, first, last in zip(sections.fault, sections.first, sections.last):
        if fault in faults:
            axes.axvspan(first - HALF_ROW, last + HALF_ROW, linewidth=0, **FAULTS[fault][1])


def fault_patches(faults):
    """Return legend patches for the given faults."""
    return [Patch(label=FAULTS[fault][0], **FAULTS[fault][1]) for fault in faults]


def draw_routes(axes, uncorrected, corrected, sections):
    """Draw the uncorrected route, the corrected route, the fast parts and the filled positions."""
    removed = corrected_by(corrected, "zero_fix_removed")
    axes.plot(
        np.where(removed, np.nan, uncorrected.longitude),
        np.where(removed, np.nan, uncorrected.latitude),
        color=RAW_COLOR,
        linewidth=4,
        transform=ccrs.PlateCarree(),
        label="uncorrected route",
    )
    fast = in_sections(corrected, sections, "speed")
    # Widen the fast rows by one, so the dotted line joins the solid one
    fast_or_next_to_it = np.convolve(fast, np.ones(3), "same") > 0
    axes.plot(
        np.where(fast, np.nan, corrected.longitude),
        np.where(fast, np.nan, corrected.latitude),
        color=INK,
        linewidth=1.2,
        transform=ccrs.PlateCarree(),
        label="corrected route",
    )
    axes.plot(
        np.where(fast_or_next_to_it, corrected.longitude, np.nan),
        np.where(fast_or_next_to_it, corrected.latitude, np.nan),
        color=INK,
        linewidth=1.2,
        linestyle=":",
        transform=ccrs.PlateCarree(),
        label=f"corrected route, faster than {SPEED_LIMIT_KMH} km/h",
    )
    filled = corrected_by(corrected, "position_filled")
    axes.scatter(
        corrected.longitude[filled],
        corrected.latitude[filled],
        s=12,
        color=PAPER,
        edgecolors=INK,
        linewidths=0.4,
        transform=ccrs.PlateCarree(),
        zorder=4,
        label="filled position, no GPS fix",
    )


def label_point(axes, table, index, text, **placement):
    """Write a text at a table row on the map and return its map position."""
    x, y = axes.projection.transform_point(table.longitude[index], table.latitude[index], ccrs.PlateCarree())
    axes.annotate(text, (x, y), textcoords="offset points", bbox=HALO, **placement)
    return x, y


def plot_route_map(figure, place, uncorrected, corrected, sections, zoom):
    """Draw panel a: the whole route before and after the correction, with the zoom box."""
    removed = corrected_by(corrected, "zero_fix_removed")
    axes = base_map(
        figure,
        place,
        np.concatenate([uncorrected.longitude[~removed], corrected.longitude]),
        np.concatenate([uncorrected.latitude[~removed], corrected.latitude]),
        MAP_MARGIN,
    )
    axes.set_anchor("N")
    draw_routes(axes, uncorrected, corrected, sections)
    for index in first_and_last_fix(corrected):
        label_point(axes, corrected, index, clock(corrected.time[index]), xytext=(6, -4), va="top")
    west, east, south, north = zoom
    axes.plot(
        [west, east, east, west, west],
        [south, south, north, north, south],
        color=QUIET_INK,
        linewidth=0.5,
        transform=ccrs.PlateCarree(),
    )
    # Describe the removed zero fixes for the legend
    off_map = ", ".join(
        f"{uncorrected.latitude[index]:g}°, {uncorrected.longitude[index]:g}° at {clock(uncorrected.time[index])}"
        for index in np.flatnonzero(removed)
    )
    handles = axes.get_legend_handles_labels()[0] + [
        Line2D(
            [], [], color=QUIET_INK, marker="x", linestyle="none", label=f"removed zero fix, off the map:\n{off_map}"
        ),
    ]
    panel(axes, "a", "GPS route before and after the correction", handles=handles, ncols=2)


def longitude_text(longitude):
    """Format a longitude as degrees East or West."""
    return f"{abs(longitude):.1f}° {'E' if longitude > 0 else 'W'}"


def plot_flip_map(figure, place, uncorrected, corrected, sections):
    """Draw panel b: the zoom on the start, where the longitude sign was flipped. Return the map extent."""
    flipped = corrected_by(corrected, "longitude_flipped")
    axes = base_map(
        figure,
        place,
        np.concatenate([uncorrected.longitude[flipped], corrected.longitude[flipped]]),
        np.concatenate([uncorrected.latitude[flipped], corrected.latitude[flipped]]),
        ZOOM_MARGIN,
    )
    axes.set_anchor("N")
    draw_routes(axes, uncorrected, corrected, sections)
    start = np.flatnonzero(flipped)[0]
    before = label_point(
        axes,
        uncorrected,
        start,
        f"uncorrected\n{longitude_text(uncorrected.longitude[start])}",
        xytext=(0, -8),
        ha="center",
        va="top",
        color=QUIET_INK,
    )
    after = label_point(
        axes,
        corrected,
        start,
        f"corrected\n{longitude_text(corrected.longitude[start])}, {clock(corrected.time[start])}",
        xytext=(0, -8),
        ha="center",
        va="top",
    )
    axes.annotate("", after, xytext=before, arrowprops={"arrowstyle": "->", "color": QUIET_INK, "shrinkB": 4})
    panel(axes, "b", "Zoom on the start of the flight, the box in (a)", handles=[])
    return axes.get_extent(ccrs.PlateCarree())


def plot_rates(axes, uncorrected, corrected, sections):
    """Draw panel c: the dose rate and the dose equivalent rate before and after the correction."""
    shade(axes, sections, FAULTS)
    for name, color, label in RATES:
        axes.plot(uncorrected.time, getattr(uncorrected, name), color=color, linewidth=3.5, alpha=0.3)
        axes.plot(corrected.time, getattr(corrected, name), color=color, linewidth=1.1, label=label)
    handles = axes.get_legend_handles_labels()[0] + [
        Line2D([], [], color=QUIET_INK, linewidth=1.1, label="corrected"),
        Line2D([], [], color=QUIET_INK, linewidth=3.5, alpha=0.3, label="uncorrected"),
    ]
    axes.set(ylabel="rate [µGy/h or µSv/h], log scale", yscale="log")
    axes.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
    axes.yaxis.set_major_formatter("{x:g}")
    panel(axes, "c", "Dose rate and dose equivalent rate over time", handles=handles + fault_patches(FAULTS), ncols=5)


def plot_change(axes, uncorrected, corrected, sections):
    """Draw panel d: the change made by the correction, in percent, and mark its extremes."""
    faults = ("voltage", "temperature")
    shade(axes, sections, faults)
    axes.axhline(0, color=AXIS, linewidth=0.8)
    # One row of percent change for each rate
    changes = np.array([percent_change(getattr(corrected, name), getattr(uncorrected, name)) for name, _, _ in RATES])
    for change, (_, color, label) in zip(changes, RATES):
        axes.plot(corrected.time, change, color=color, linewidth=1.2, label=label.split(" [")[0])
    # Label the largest rise and the largest drop
    for extreme in (np.nanargmax(changes), np.nanargmin(changes)):
        row = np.unravel_index(extreme, changes.shape)[1]
        axes.annotate(
            f"{changes.flat[extreme]:+.1f} % at {clock(corrected.time[row])}",
            (mdates.date2num(corrected.time[row]), changes.flat[extreme]),
            xytext=(10, 3),
            textcoords="offset points",
            va="bottom",
            color=QUIET_INK,
            fontsize=SMALL_SIZE,
            bbox=HALO,
        )
    axes.margins(y=0.12)
    axes.set_ylabel("change [%]")
    handles = axes.get_legend_handles_labels()[0] + fault_patches(faults)
    panel(axes, "d", "Change made by the correction: (corrected / uncorrected − 1) × 100", handles=handles, ncols=4)


def plot_with_normal_band(axes, time, values, band, color, linestyle, label, unit, on_top):
    """Draw one detector value with its normal range. Values far outside it are shown as arrows at the edge."""
    normal = np.median(values)
    # Values far from the median would squash the plot, so they leave the scale
    off_scale = np.abs(values - normal) > OFF_SCALE_BANDS * band
    low = min(values[~off_scale].min(), normal - band)
    high = max(values[~off_scale].max(), normal + band)
    margin = 0.15 * (high - low)
    span = high - low + 2 * margin
    # Put this curve in the top or the bottom half of the panel, so the two do not overlap
    axes.set_ylim(low - margin - span * on_top, high + margin + span * (not on_top))
    axes.set_yticks([tick for tick in MaxNLocator(4).tick_values(low, high) if low <= tick <= high])
    axes.spines["left" if on_top else "right"].set_bounds(low, high)
    axes.plot(time, np.where(off_scale, np.nan, values), color=color, linewidth=1.1, linestyle=linestyle, label=label)
    axes.axhline(normal - band, color=color, linewidth=0.8, linestyle="--")
    axes.axhline(
        normal + band, color=color, linewidth=0.8, linestyle="--", label=f"normal range: median ± {band:g} {unit}"
    )
    for when, value in zip(time[off_scale], values[off_scale]):
        edge, marker = (high + margin, "^") if value > normal else (low - margin, "v")
        axes.plot(when, edge, marker=marker, color=color)
        axes.annotate(
            f"{value:g} {unit} at {clock(when)}, off the scale",
            (mdates.date2num(when), edge),
            xytext=(8, 0),
            textcoords="offset points",
            va="center",
            color=QUIET_INK,
            fontsize=SMALL_SIZE,
            bbox=HALO,
        )
    axes.set_ylabel(f"{label} [{unit}]", color=color)
    axes.yaxis.label.set_y(0.75 if on_top else 0.25)
    axes.tick_params(axis="y", colors=color)


def plot_detector(axes, table, sections):
    """Draw panel e: the high voltage and the temperature of the detector."""
    faults = ("voltage", "temperature", "temperature_constant", "voltage_constant")
    shade(axes, sections, faults)
    # Second y axis for the temperature
    temperature = axes.twinx()
    temperature.spines.right.set_visible(True)
    plot_with_normal_band(
        axes, table.time, table.high_voltage, VOLTAGE_BAND, VOLTAGE_COLOR, "-", "high voltage", "V", True
    )
    plot_with_normal_band(
        temperature,
        table.time,
        table.temperature,
        TEMPERATURE_BAND,
        TEMPERATURE_COLOR,
        "-.",
        "temperature",
        "°C",
        False,
    )
    handles = axes.get_legend_handles_labels()[0] + temperature.get_legend_handles_labels()[0] + fault_patches(faults)
    panel(axes, "e", "High voltage and temperature of the detector", handles=handles, ncols=4)


def plot_comparison(uncorrected, corrected, sections, names, path):
    """Build the whole comparison figure from the two tables and the sections, and save it."""
    figure = frame(
        16,
        9,
        f"Uncorrected {names[0]} against corrected {names[1]}, {corrected.time[0].item():%d %b %Y}",
        f"{SENTENCE} {ledger(uncorrected, corrected, sections)}",
        ", ".join(names),
    )
    # Left column: two maps; right column: three time plots
    left, right = figure.add_gridspec(1, 2, width_ratios=(1, 1.9))
    maps = left.subgridspec(2, 1, height_ratios=(1, 1))
    times = right.subgridspec(3, 1, height_ratios=(3, 2, 2))
    zoom = plot_flip_map(figure, maps[1], uncorrected, corrected, sections)
    plot_route_map(figure, maps[0], uncorrected, corrected, sections, zoom)
    rates = figure.add_subplot(times[0])
    change = figure.add_subplot(times[1], sharex=rates)
    detector = figure.add_subplot(times[2], sharex=rates)
    plot_rates(rates, uncorrected, corrected, sections)
    plot_change(change, uncorrected, corrected, sections)
    plot_detector(detector, uncorrected, sections)
    for axes in (rates, change, detector):
        time_axis(axes, "time [UTC]")
    save(figure, path)


def main():
    """Read the three files from the command line and write the comparison figure."""
    parser = argparse.ArgumentParser(description="Compare the uncorrected and the corrected data of a flight.")
    parser.add_argument("uncorrected", type=Path, help="the uncorrected .dat file, for example task1_full.dat")
    parser.add_argument("corrected", type=Path, help="the corrected .dat file, for example task1_full_corrected.dat")
    parser.add_argument("sections", type=Path, help="the sections file, for example task1_full_corrected_sections.dat")
    parser.add_argument("out", type=Path, help="the folder for the figure, for example results/3_corrections")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plot_comparison(
        read_table(args.uncorrected),
        read_table(args.corrected),
        read_table(args.sections),
        (args.uncorrected.name, args.corrected.name, args.sections.name),
        args.out / f"{args.corrected.stem}_comparison.png",
    )


if __name__ == "__main__":
    main()
