import argparse
from pathlib import Path
from types import SimpleNamespace

import cartopy.crs as ccrs
import matplotlib.dates as mdates
import numpy as np
from matplotlib.colors import to_rgb
from matplotlib.figure import Figure
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
from matplotlib.ticker import LogLocator, MaxNLocator

from hawk.analysis.corrections import SPEED_LIMIT_KMH, TEMPERATURE_BAND, VOLTAGE_BAND
from hawk.figures.plots import (
    AXIS,
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    EVENT_COLOR,
    INK,
    MAP_MARGIN,
    QUIET_INK,
    base_map,
    clock,
    first_and_last_fix,
)

VOLTAGE_COLOR, TEMPERATURE_COLOR, FILLED_COLOR = "#6a4ce2", "#ec4647", "#f2a600"


def tint(color, share):
    return share * np.array(to_rgb(color)) + 1 - share


FAULTS = {
    "dose_event": ("dose event", {"facecolor": tint(EVENT_COLOR, 0.18)}),
    "voltage": ("voltage fault", {"facecolor": tint(VOLTAGE_COLOR, 0.2)}),
    "temperature": ("temperature fault", {"facecolor": tint(TEMPERATURE_COLOR, 0.25)}),
    "temperature_constant": (
        "constant temperature",
        {"facecolor": "none", "edgecolor": "none", "hatch": "///", "hatchcolor": AXIS, "hatch_linewidth": 0.6},
    ),
    "voltage_constant": (
        "constant voltage",
        {"facecolor": "none", "edgecolor": "none", "hatch": "\\\\\\", "hatchcolor": AXIS, "hatch_linewidth": 0.6},
    ),
}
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
WHITE_BOX = {"frameon": True, "facecolor": "white", "edgecolor": "none", "framealpha": 0.9}
HALO = {"facecolor": "white", "edgecolor": "none", "alpha": 0.75, "pad": 1}


def read_table(path):
    header, *lines = Path(path).read_text(encoding="utf-8").splitlines()
    names = [name.split(" [")[0] for name in header.removeprefix("# ").split(", ")]
    columns = zip(*(line.split(", ") for line in lines))
    return SimpleNamespace(
        **{name: np.array(values, dtype=TYPES.get(name, float)) for name, values in zip(names, columns)}
    )


def corrected_by(table, correction):
    return np.array([correction in value.split("+") for value in table.correction])


def percent_change(corrected, uncorrected):
    return (corrected / uncorrected - 1) * 100


def in_sections(table, sections, fault):
    inside = np.zeros(len(table.time), dtype=bool)
    for name, first, last in zip(sections.fault, sections.first, sections.last):
        if name == fault:
            inside |= (table.time >= first) & (table.time <= last)
    return inside


def shade(axes, sections, faults):
    for fault, first, last in zip(sections.fault, sections.first, sections.last):
        if fault in faults:
            axes.axvspan(first - HALF_ROW, last + HALF_ROW, linewidth=0, **FAULTS[fault][1])


def draw_routes(axes, uncorrected, corrected, sections):
    removed = corrected_by(corrected, "zero_fix_removed")
    axes.plot(
        np.where(removed, np.nan, uncorrected.longitude),
        np.where(removed, np.nan, uncorrected.latitude),
        color=AXIS,
        linewidth=4,
        transform=ccrs.PlateCarree(),
        label="uncorrected route",
    )
    axes.plot(
        corrected.longitude,
        corrected.latitude,
        color=DOSE_COLOR,
        linewidth=1.4,
        transform=ccrs.PlateCarree(),
        label="corrected route",
    )
    fast = in_sections(corrected, sections, "speed")
    axes.plot(
        np.where(fast, corrected.longitude, np.nan),
        np.where(fast, corrected.latitude, np.nan),
        color=INK,
        linewidth=1.4,
        linestyle=":",
        transform=ccrs.PlateCarree(),
        label=f"faster than {SPEED_LIMIT_KMH} km/h",
    )
    filled = corrected_by(corrected, "position_filled")
    axes.scatter(
        corrected.longitude[filled],
        corrected.latitude[filled],
        s=12,
        color=FILLED_COLOR,
        edgecolors=INK,
        linewidths=0.2,
        transform=ccrs.PlateCarree(),
        zorder=4,
        label="filled position, no GPS fix",
    )


def label_point(axes, table, index, text, **placement):
    x, y = axes.projection.transform_point(table.longitude[index], table.latitude[index], ccrs.PlateCarree())
    axes.annotate(text, (x, y), textcoords="offset points", bbox=HALO, **placement)
    return x, y


def plot_route_map(figure, place, uncorrected, corrected, sections, zoom):
    kept = ~corrected_by(corrected, "zero_fix_removed")
    axes = base_map(
        figure,
        place,
        np.concatenate([uncorrected.longitude[kept], corrected.longitude]),
        np.concatenate([uncorrected.latitude[kept], corrected.latitude]),
        MAP_MARGIN,
    )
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
    axes.set_title("GPS route before and after the correction")
    return axes.get_legend_handles_labels()[0]


def longitude_text(longitude):
    return f"{abs(longitude):.1f}° {'E' if longitude > 0 else 'W'}"


def plot_flip_map(figure, place, uncorrected, corrected, sections):
    flipped = corrected_by(corrected, "longitude_flipped")
    axes = base_map(
        figure,
        place,
        np.concatenate([uncorrected.longitude[flipped], corrected.longitude[flipped]]),
        np.concatenate([uncorrected.latitude[flipped], corrected.latitude[flipped]]),
        ZOOM_MARGIN,
    )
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
    axes.set_title(
        "Zoom on the start (box on the map above): longitudes\neast of Greenwich were written as west", fontsize=10
    )
    return axes.get_extent(ccrs.PlateCarree())


def plot_rates(axes, uncorrected, corrected, sections):
    shade(axes, sections, FAULTS)
    for name, color, label in RATES:
        axes.plot(uncorrected.time, getattr(uncorrected, name), color=color, linewidth=3.5, alpha=0.3)
        axes.plot(corrected.time, getattr(corrected, name), color=color, linewidth=1.1, label=label)
    handles = axes.get_legend_handles_labels()[0] + [
        Line2D([], [], color=QUIET_INK, linewidth=1.1, label="corrected"),
        Line2D([], [], color=QUIET_INK, linewidth=3.5, alpha=0.3, label="uncorrected"),
    ]
    axes.set(
        title="Dose rate and dose equivalent rate over time",
        ylabel="rate [µGy/h or µSv/h], log scale",
        yscale="log",
    )
    axes.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
    axes.yaxis.set_major_formatter("{x:g}")
    axes.legend(handles=handles, loc="upper right", ncols=2, **WHITE_BOX)


def plot_change(axes, uncorrected, corrected, sections):
    shade(axes, sections, ("voltage", "temperature"))
    axes.axhline(0, color=AXIS, linewidth=0.8)
    changes = np.array([percent_change(getattr(corrected, name), getattr(uncorrected, name)) for name, _, _ in RATES])
    for change, (_, color, label) in zip(changes, RATES):
        axes.plot(corrected.time, change, color=color, linewidth=1.2, label=label.split(" [")[0])
    for extreme in (np.nanargmax(changes), np.nanargmin(changes)):
        row = np.unravel_index(extreme, changes.shape)[1]
        axes.annotate(
            f"{changes.flat[extreme]:+.1f} % at {clock(corrected.time[row])}",
            (mdates.date2num(corrected.time[row]), changes.flat[extreme]),
            xytext=(14, 0),
            textcoords="offset points",
            va="center",
            color=QUIET_INK,
            fontsize=8,
        )
    axes.margins(y=0.12)
    axes.set(title="Change made by the correction: (corrected / uncorrected − 1) × 100", ylabel="change [%]")
    axes.legend(loc="upper right")


def plot_with_normal_band(axes, time, values, band, color, label, unit, on_top):
    normal = np.median(values)
    off_scale = np.abs(values - normal) > OFF_SCALE_BANDS * band
    low = min(values[~off_scale].min(), normal - band)
    high = max(values[~off_scale].max(), normal + band)
    margin = 0.15 * (high - low)
    span = high - low + 2 * margin
    axes.set_ylim(low - margin - span * on_top, high + margin + span * (not on_top))
    axes.set_yticks([tick for tick in MaxNLocator(4).tick_values(low, high) if low <= tick <= high])
    axes.spines["left" if on_top else "right"].set_bounds(low, high)
    for edge in (normal - band, normal + band):
        axes.axhline(edge, color=color, linewidth=0.8, linestyle="--")
    axes.text(
        0.01,
        normal + band,
        f"normal range: median ± {band:g} {unit}",
        transform=axes.get_yaxis_transform(),
        va="bottom",
        color=color,
        fontsize=8,
    )
    axes.plot(time, np.where(off_scale, np.nan, values), color=color, linewidth=1.1)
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
            fontsize=8,
        )
    axes.set_ylabel(f"{label} [{unit}]", color=color)
    axes.yaxis.label.set_y(0.75 if on_top else 0.25)
    axes.tick_params(axis="y", colors=color)


def plot_detector(axes, table, sections):
    shade(axes, sections, ("voltage", "temperature", "temperature_constant", "voltage_constant"))
    temperature = axes.twinx()
    temperature.spines.right.set_visible(True)
    plot_with_normal_band(axes, table.time, table.high_voltage, VOLTAGE_BAND, VOLTAGE_COLOR, "high voltage", "V", True)
    plot_with_normal_band(
        temperature, table.time, table.temperature, TEMPERATURE_BAND, TEMPERATURE_COLOR, "temperature", "°C", False
    )
    axes.set_title("High voltage and temperature of the detector")


def plot_comparison(uncorrected, corrected, sections, names, path):
    figure = Figure(figsize=(16, 9), layout="constrained")
    left, right = figure.add_gridspec(1, 2, width_ratios=(1, 1.15))
    maps = left.subgridspec(2, 2, height_ratios=(2.6, 1), width_ratios=(1.3, 1))
    times = right.subgridspec(3, 1, height_ratios=(3, 2, 2))
    zoom = plot_flip_map(figure, maps[1, 0], uncorrected, corrected, sections)
    handles = plot_route_map(figure, maps[0, :], uncorrected, corrected, sections, zoom)
    off_map = ", ".join(
        f"{uncorrected.latitude[index]:g}°, {uncorrected.longitude[index]:g}° at {clock(uncorrected.time[index])}"
        for index in np.flatnonzero(corrected_by(corrected, "zero_fix_removed"))
    )
    handles.append(
        Line2D(
            [], [], color=QUIET_INK, marker="x", linestyle="none", label=f"removed zero fix, off the map:\n{off_map}"
        )
    )
    key = figure.add_subplot(maps[1, 1])
    key.axis("off")
    key.legend(handles=handles, loc="center left")
    rates = figure.add_subplot(times[0])
    change = figure.add_subplot(times[1], sharex=rates)
    detector = figure.add_subplot(times[2], sharex=rates)
    plot_rates(rates, uncorrected, corrected, sections)
    plot_change(change, uncorrected, corrected, sections)
    plot_detector(detector, uncorrected, sections)
    for axes in (rates, change, detector):
        axes.grid()
    for axes in (rates, change):
        axes.tick_params(labelbottom=False)
    locator = mdates.AutoDateLocator()
    detector.xaxis.set_major_locator(locator)
    detector.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    detector.set_xlabel("time [UTC]")
    figure.legend(
        handles=[Patch(label=label, **style) for label, style in FAULTS.values()],
        loc="outside upper right",
        ncols=len(FAULTS),
    )
    figure.suptitle(
        f"Uncorrected {names[0]} vs corrected {names[1]}, {corrected.time[0].item():%d %b %Y}", x=0.01, ha="left"
    )
    figure.savefig(path)


def main():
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
        (args.uncorrected.name, args.corrected.name),
        args.out / f"{args.corrected.stem}_comparison.png",
    )


if __name__ == "__main__":
    main()
