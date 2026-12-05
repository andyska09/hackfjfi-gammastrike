"""Animated GIF of one flight: the route on a map with the dose rate and altitude curves growing."""

import argparse
from pathlib import Path

import cartopy.crs as ccrs
import matplotlib.path as mpath
import numpy as np
from matplotlib.animation import FuncAnimation, PillowWriter
from matplotlib.markers import MarkerStyle

from hawk.analysis.corrections import EVENT_QUALITY_FACTOR
from hawk.figures.plots import MAP_MARGIN, base_map, dose_event, read_dat, without_zero_fixes
from hawk.figures.style import (
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    FAULTS,
    HALO,
    INK,
    PAPER,
    QUIET_INK,
    RAW_COLOR,
    SMALL_SIZE,
    frame,
    panel,
    time_axis,
)

FRAME_MILLISECONDS = 70
DPI = 90
HALF_OF_THE_PLANE = np.array(
    [
        (1.00, 0.00),
        (0.84, 0.15),
        (0.38, 0.15),
        (-0.20, 0.98),
        (-0.52, 0.98),
        (-0.22, 0.15),
        (-0.62, 0.15),
        (-0.82, 0.48),
        (-1.02, 0.48),
        (-0.92, 0.00),
    ]
)
PLANE = mpath.Path(np.vstack([HALF_OF_THE_PLANE, HALF_OF_THE_PLANE[::-1] * (1, -1)]), closed=True)
READOUT = [
    ("time [UTC]", INK),
    ("altitude [km]", INK),
    ("dose rate [µGy/h]", DOSE_COLOR),
    ("dose equivalent rate [µSv/h]", DOSE_EQUIVALENT_COLOR),
]


def frame_rows(count, step=3):
    """Return the data rows that become animation frames, one for every `step` rows."""
    return np.arange(step - 1, count, step)


def on_the_map(flight, projection):
    """Convert longitude and latitude of the flight to x, y on the map projection."""
    points = projection.transform_points(ccrs.PlateCarree(), flight.longitude, flight.latitude)
    return points[:, 0], points[:, 1]


def step_along(values):
    """Return the change of the values from the previous to the next point, skipping missing values."""
    padded = np.concatenate([[np.nan], values, [np.nan]])
    ahead = np.where(np.isnan(padded[2:]), values, padded[2:])
    behind = np.where(np.isnan(padded[:-2]), values, padded[:-2])
    return ahead - behind


def heading(x, y):
    """Return the direction of travel in degrees at each point of the route."""
    return np.degrees(np.arctan2(step_along(y), step_along(x)))


def growing(axes, x, y, whole=None, **look):
    """Draw the whole curve in grey and return an empty line to be filled as the animation runs."""
    axes.plot(x, y, color=RAW_COLOR, linewidth=0.6, label=whole)
    return axes.plot([], [], **look)[0], x, y


def write_gif(flight, name, path, step=3):
    """Build the figure of the flight and save the animation to `path`."""
    # Drop the points where the detector has no GPS fix (zero position).
    flight, _ = without_zero_fixes(flight)
    sentence = (
        "The plane flies along the route in (a), and each curve below grows with it: the dose rate and the dose "
        "equivalent rate in (b), the altitude in (c). The thin grey lines show the whole flight, the vertical line "
        "marks the present minute, and the plane is hidden where the detector has no GPS fix."
    )
    figure = frame(8, 8.2, f"The flight of {name}, {flight.time[0].item():%d %b %Y}", sentence, name)
    grid = figure.add_gridspec(3, 1, height_ratios=(6, 3, 2))
    route = base_map(figure, grid[0], flight.longitude, flight.latitude, MAP_MARGIN)
    route.set_anchor("W")
    rates = figure.add_subplot(grid[1])
    altitude = figure.add_subplot(grid[2], sharex=rates)

    # Plane position and direction for every row.
    x, y = on_the_map(flight, route.projection)
    has_fix = ~np.isnan(x)
    nose = heading(x, y)
    curves = [growing(route, x, y, whole="the whole route", color=INK, linewidth=1.4, label="flown so far")]
    # The plane marker, empty until the first frame.
    plane = route.plot(
        [],
        [],
        marker=PLANE,
        markersize=20,
        markerfacecolor=INK,
        markeredgecolor=PAPER,
        markeredgewidth=0.8,
        zorder=4,
    )[0]
    no_fix = route.text(
        0.02, 0.04, "no GPS fix", transform=route.transAxes, color=QUIET_INK, size=SMALL_SIZE, bbox=HALO
    )
    # The readout on the right: a label and a number that changes in every frame.
    numbers = []
    for line, (label, color) in enumerate(READOUT):
        height = 0.7 - 0.13 * line
        route.text(1.05, height, label, transform=route.transAxes, color=QUIET_INK, va="center")
        numbers.append(
            route.text(1.52, height, "", transform=route.transAxes, color=color, weight="bold", ha="right", va="center")
        )
    panel(route, "a", "GPS route")

    # Shade the minutes with a dose event.
    rates.fill_between(
        flight.time,
        0,
        1,
        where=dose_event(flight),
        transform=rates.get_xaxis_transform(),
        linewidth=0,
        label=f"dose event, Q > {EVENT_QUALITY_FACTOR}",
        **FAULTS["dose_event"][1],
    )
    curves.append(
        growing(rates, flight.time, flight.dose_rate, color=DOSE_COLOR, linewidth=1.2, label="dose rate [µGy/h]")
    )
    curves.append(
        growing(
            rates,
            flight.time,
            flight.dose_equivalent_rate,
            color=DOSE_EQUIVALENT_COLOR,
            linewidth=1.6,
            label="dose equivalent rate [µSv/h]",
        )
    )
    rates.set(yscale="log", ylabel="rate [µGy/h or µSv/h], log scale")
    rates.yaxis.set_major_formatter("{x:g}")
    panel(rates, "b", "Dose rate and dose equivalent rate over time")

    curves.append(growing(altitude, flight.time, flight.altitude / 1000, color=INK, linewidth=1.2))
    altitude.set_ylabel("altitude [km]")
    panel(altitude, "c", "Altitude over time")
    # Vertical line marking the present minute.
    now = [axes.axvline(flight.time[0], color=QUIET_INK, linewidth=0.8) for axes in (rates, altitude)]
    for axes in (rates, altitude):
        time_axis(axes, "time [UTC]")

    # Fix the layout now, so it does not change between frames.
    figure.draw_without_rendering()
    figure.set_layout_engine("none")

    def show(row):
        """Draw one frame: grow the curves up to `row`, move the plane and update the numbers."""
        for curve, across, up in curves:
            curve.set_data(across[: row + 1], up[: row + 1])
        for line in now:
            line.set_xdata([flight.time[row], flight.time[row]])
        plane.set_visible(has_fix[row])
        no_fix.set_visible(not has_fix[row])
        if has_fix[row]:
            plane.set_data([x[row]], [y[row]])
            plane.set_marker(MarkerStyle(PLANE).rotated(deg=nose[row]))
        values = [
            f"{flight.time[row].item():%H:%M}",
            f"{flight.altitude[row] / 1000:.2f}" if has_fix[row] else "no fix",
            f"{flight.dose_rate[row]:.3f}",
            f"{flight.dose_equivalent_rate[row]:.3f}",
        ]
        for number, value in zip(numbers, values):
            number.set_text(value)

    # One frame for every `step`-th row.
    animation = FuncAnimation(figure, show, frames=frame_rows(len(flight.time), step))
    animation.save(path, writer=PillowWriter(fps=1000 / FRAME_MILLISECONDS), dpi=DPI)


def main():
    """Read the command line and write the GIF of one .dat file."""
    parser = argparse.ArgumentParser(description="Write an animation of the flight of a .dat file as a GIF.")
    parser.add_argument(
        "dat", type=Path, help="the .dat file, for example results/3_corrections/task1_full_corrected.dat"
    )
    parser.add_argument("out", type=Path, help="the folder for the GIF, for example results/3_corrections")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    write_gif(read_dat(args.dat), args.dat.name, args.out / f"{args.dat.stem}_flight.gif")


if __name__ == "__main__":
    main()
