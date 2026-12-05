"""Plot the route, dose rates and altitude of a flight from a .dat file."""

import argparse
import json
from pathlib import Path
from typing import NamedTuple

import cartopy
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
import plotly.graph_objects as go
import shapely
from matplotlib.colors import LogNorm
from matplotlib.ticker import LogLocator
from scipy.stats import spearmanr

from hawk.analysis.corrections import EARTH_RADIUS_KM, EVENT_QUALITY_FACTOR
from hawk.figures.style import (
    COAST,
    DOSE_COLOR,
    DOSE_COLORMAP,
    DOSE_COLORSCALE,
    DOSE_EQUIVALENT_COLOR,
    EVENT_COLOR,
    FAULTS,
    GRID,
    HALO,
    INK,
    LAND,
    OCEAN,
    PAPER,
    QUIET_INK,
    frame,
    panel,
    save,
    time_axis,
    write_page,
)

ALTITUDE_STRETCH = 100
CAMERA_DISTANCE = 1.3
MAP_MARGIN = 5
ROUTE_WIDTH = 3
MAP_WIDTH = 7
MAP_EXTRAS = 1.2

HOVER = (
    "<b>%{customdata[3]:.3f} µGy/h</b> dose rate<br>"
    "<b>%{customdata[4]:.3f} µSv/h</b> dose equivalent rate<br>"
    "<b>%{customdata[5]:.2f}</b> Q<br>"
    "<b>%{customdata[2]:.0f} m</b> altitude<br>"
    "%{customdata[0]:.4f}°, %{customdata[1]:.4f}°<br>"
    "%{text} UTC<extra></extra>"
)

cartopy.config["pre_existing_data_dir"] = Path(__file__).parent / "maps"


class Flight(NamedTuple):
    """One flight as columns of equal length: time, position, altitude and the two dose rates."""

    time: np.ndarray
    latitude: np.ndarray
    longitude: np.ndarray
    altitude: np.ndarray
    dose_rate: np.ndarray
    dose_equivalent_rate: np.ndarray


def read_dat(path):
    """Read a .dat file into a Flight. Lines that start with # are skipped."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows = [line.split(",") for line in lines if not line.startswith("#")]
    time = np.array([row[0].strip() for row in rows], dtype="datetime64[s]")
    return Flight(time, *np.array([row[1:6] for row in rows], dtype=float).T)


def without_zero_fixes(flight):
    """Turn the position of fake 0, 0 GPS fixes into NaN. Return the new flight and how many were found."""
    zero = (flight.latitude == 0) & (flight.longitude == 0)
    position = {name: np.where(zero, np.nan, getattr(flight, name)) for name in ("latitude", "longitude", "altitude")}
    return flight._replace(**position), int(zero.sum())


def dose_event(flight):
    """Mark the rows where the dose equivalent rate is much above the dose rate (Q above the event limit)."""
    return flight.dose_equivalent_rate / flight.dose_rate > EVENT_QUALITY_FACTOR


def dose_rate_altitude_correlation(flight):
    """Spearman rank correlation of altitude and dose rate, outside the dose event."""
    # Keep only rows with a fix and without the dose event
    calm = ~np.isnan(flight.altitude) & ~dose_event(flight)
    return spearmanr(flight.altitude[calm], flight.dose_rate[calm]).statistic


def cartesian(latitude, longitude, radius):
    """Turn latitude, longitude (degrees) and radius into x, y, z on a sphere."""
    latitude, longitude = np.radians(latitude), np.radians(longitude)
    return np.array(
        [
            radius * np.cos(latitude) * np.cos(longitude),
            radius * np.cos(latitude) * np.sin(longitude),
            radius * np.sin(latitude),
        ]
    )


def middle(latitude, longitude):
    """Return the latitude and longitude of the centre of the points, found in 3D so the date line is safe."""
    # Average the 3D points, then turn the mean back into latitude and longitude
    x, y, z = np.nanmean(cartesian(latitude, longitude, 1.0), axis=1)
    return np.degrees(np.arctan2(z, np.hypot(x, y))), np.degrees(np.arctan2(y, x))


def first_and_last_fix(flight):
    """Return the indices of the first and of the last row that has a GPS fix."""
    fixes = np.flatnonzero(~np.isnan(flight.altitude))
    return [fixes[0], fixes[-1]]


def clock(time):
    """Format a time as HH:MM UTC."""
    return f"{time.item():%H:%M} UTC"


def map_extent(longitudes, latitudes, margin):
    """Return the map box [west, east, south, north] around the points, plus a margin in degrees."""
    return [
        np.nanmin(longitudes) - margin,
        np.nanmax(longitudes) + margin,
        np.nanmin(latitudes) - margin,
        np.nanmax(latitudes) + margin,
    ]


def map_shape(longitudes, latitudes, margin):
    """Return the height-to-width ratio of the map box as it looks on the Orthographic globe."""
    latitude, longitude = middle(latitudes, longitudes)
    west, east, south, north = map_extent(longitudes, latitudes, margin)
    # Project the border of the box to see how tall the map is
    border = shapely.box(west, south, east, north).exterior
    left, bottom, right, top = (
        ccrs.Orthographic(longitude, latitude).project_geometry(border, ccrs.PlateCarree()).bounds
    )
    return (top - bottom) / (right - left)


def base_map(figure, place, longitudes, latitudes, margin):
    """Add a map axes with ocean, land, coastlines and grid, zoomed on the points."""
    latitude, longitude = middle(latitudes, longitudes)
    axes = figure.add_subplot(place, projection=ccrs.Orthographic(longitude, latitude))
    axes.set_extent(map_extent(longitudes, latitudes, margin), crs=ccrs.PlateCarree())
    axes.add_feature(cfeature.OCEAN.with_scale("110m"), facecolor=OCEAN)
    axes.add_feature(cfeature.LAND.with_scale("110m"), facecolor=LAND)
    axes.coastlines("110m", color=COAST, linewidth=0.4)
    axes.gridlines(color=GRID, linewidth=0.5)
    return axes


def plot_map(flight, name, path):
    """Draw the GPS route map, coloured by dose rate, and save it as an image."""
    flight, left_out = without_zero_fixes(flight)
    sentence = (
        "Each point is one GPS fix of the flight, and its colour gives the dose rate there. "
        "The two labels give the time of the first and of the last fix."
    )
    if left_out:
        sentence += f" {left_out} fix at 0° N, 0° E is left out; the corrected route is in results/3_corrections."
    # Figure height follows the map shape, plus room for text
    height = MAP_WIDTH * map_shape(flight.longitude, flight.latitude, MAP_MARGIN) + MAP_EXTRAS
    figure = frame(MAP_WIDTH, height, f"GPS route of {name}", sentence, name)
    axes = base_map(figure, 111, flight.longitude, flight.latitude, MAP_MARGIN)
    points = axes.scatter(
        flight.longitude,
        flight.latitude,
        c=flight.dose_rate,
        s=6,
        cmap=DOSE_COLORMAP,
        norm=LogNorm(flight.dose_rate.min(), flight.dose_rate.max()),
        transform=ccrs.PlateCarree(),
        zorder=3,
    )
    for index in first_and_last_fix(flight):
        x, y = axes.projection.transform_point(flight.longitude[index], flight.latitude[index], ccrs.PlateCarree())
        axes.annotate(
            clock(flight.time[index]), (x, y), xytext=(6, -4), textcoords="offset points", va="top", bbox=HALO
        )
    colorbar = figure.colorbar(points, ax=axes, orientation="horizontal", shrink=0.6, label="dose rate [µGy/h]")
    colorbar.ax.xaxis.set_major_formatter("{x:g}")
    panel(axes, "a", "GPS fixes, coloured by the dose rate")
    save(figure, path)


def plot_dashboard(flight, name, path):
    """Draw rates, altitude and dose rate against altitude in one figure, and save it."""
    flight, _ = without_zero_fixes(flight)
    sentence = (
        "The dose rate and the dose equivalent rate of the flight over time (a), its altitude (b), and the dose rate "
        f"against the altitude (c). The green band marks the dose event, where Q is above {EVENT_QUALITY_FACTOR}. "
        "The rank correlation of altitude and dose rate, outside the dose event: "
        f"Spearman ρ = {dose_rate_altitude_correlation(flight):.2f}."
    )
    title = f"Dose rates and altitude of {name}, {flight.time[0].item():%d %b %Y}"
    figure = frame(13, 7, title, sentence, name)
    # Left: rates over altitude; right: scatter over the full height
    grid = figure.add_gridspec(2, 2, width_ratios=(2, 1), height_ratios=(3, 2))
    rates = figure.add_subplot(grid[0, 0])
    altitude = figure.add_subplot(grid[1, 0], sharex=rates)
    scatter = figure.add_subplot(grid[:, 1])
    event = dose_event(flight)

    # Shade the dose event on both time plots
    for axes in (rates, altitude):
        axes.fill_between(
            flight.time,
            0,
            1,
            where=event,
            transform=axes.get_xaxis_transform(),
            linewidth=0,
            label=f"dose event, Q > {EVENT_QUALITY_FACTOR}",
            **FAULTS["dose_event"][1],
        )

    rates.plot(flight.time, flight.dose_rate, color=DOSE_COLOR, linewidth=1.2, label="dose rate [µGy/h]")
    rates.plot(
        flight.time,
        flight.dose_equivalent_rate,
        color=DOSE_EQUIVALENT_COLOR,
        linewidth=1.2,
        label="dose equivalent rate [µSv/h]",
    )
    rates.set(ylabel="rate [µGy/h or µSv/h], log scale", yscale="log")
    panel(rates, "a", "Dose rate and dose equivalent rate over time", ncols=2)

    altitude.plot(flight.time, flight.altitude / 1000, color=INK, linewidth=1.2)
    altitude.set(ylabel="altitude [km]")
    panel(altitude, "b", "Altitude over time")
    for axes in (rates, altitude):
        time_axis(axes, "time [UTC]")

    for rows, color, marker, label in (
        (~event, DOSE_COLOR, "o", "outside the dose event"),
        (event, EVENT_COLOR, "s", f"dose event, Q > {EVENT_QUALITY_FACTOR}" + ", not in ρ"),
    ):
        scatter.scatter(
            flight.altitude[rows] / 1000,
            flight.dose_rate[rows],
            s=12,
            color=color,
            marker=marker,
            edgecolors=PAPER,
            linewidths=0.4,
            label=label,
        )
    scatter.set(xlabel="altitude [km]", ylabel="dose rate [µGy/h], log scale", yscale="log")
    panel(scatter, "c", "Dose rate against altitude", ncols=1)

    for axes in (rates, scatter):
        axes.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
        axes.yaxis.set_major_formatter("{x:g}")
    save(figure, path)


def earth(light):
    """Build the 3D Earth ball: a sphere with land and ocean colours."""
    # Grid of points on the sphere, tested for land below
    latitude, longitude = np.meshgrid(np.linspace(-90, 90, 91), np.linspace(-180, 180, 181))
    land = shapely.union_all(list(cfeature.LAND.with_scale("110m").geometries()))
    x, y, z = cartesian(latitude, longitude, EARTH_RADIUS_KM)
    return go.Surface(
        x=x,
        y=y,
        z=z,
        surfacecolor=shapely.contains_xy(land, longitude, latitude).astype(float),
        cmin=0,
        cmax=1,
        colorscale=[[0, OCEAN], [1, LAND]],
        showscale=False,
        hoverinfo="skip",
        lighting={"ambient": 0.7, "diffuse": 0.3, "specular": 0, "fresnel": 0},
        lightposition=light,
    )


def coastlines():
    """Build the 3D coastline lines that sit just above the Earth ball."""
    pieces = []
    for line in cfeature.COASTLINE.with_scale("110m").geometries():
        longitude, latitude = np.array(line.coords).T
        pieces += [cartesian(latitude, longitude, EARTH_RADIUS_KM * 1.002), np.full((3, 1), np.nan)]
    x, y, z = np.hstack(pieces)
    return go.Scatter3d(x=x, y=y, z=z, mode="lines", line={"color": COAST, "width": 1.5}, hoverinfo="skip")


def curtain(flight, air, shades):
    """Build the 3D curtain of triangles between the route in the air and its point on the ground."""
    # Triangles join neighbour fixes of the air line and of the ground line
    has_fix = ~np.isnan(flight.altitude)
    count = has_fix.sum()
    left = np.flatnonzero(np.diff(np.flatnonzero(has_fix)) == 1)
    ground = cartesian(flight.latitude[has_fix], flight.longitude[has_fix], EARTH_RADIUS_KM * 1.001)
    x, y, z = np.hstack([air[:, has_fix], ground])
    return go.Mesh3d(
        x=x,
        y=y,
        z=z,
        i=np.concatenate([left, left + 1]),
        j=np.concatenate([left + 1, count + left + 1]),
        k=np.concatenate([count + left, count + left]),
        intensity=np.tile(np.log10(flight.dose_rate[has_fix]), 2),
        opacity=0.6,
        showscale=False,
        hoverinfo="skip",
        lighting={"ambient": 1, "diffuse": 0, "specular": 0, "fresnel": 0},
        **shades,
    )


def route(flight, air, shades):
    """Build the 3D route line, coloured by log dose rate, with a hover text for each point."""
    log_dose_rate = np.log10(flight.dose_rate)
    # Colorbar ticks at 1, 2, 5 times powers of ten, inside the colour range
    ticks = [mantissa * 10.0**power for power in range(-3, 4) for mantissa in (1, 2, 5)]
    ticks = [tick for tick in ticks if shades["cmin"] <= np.log10(tick) <= shades["cmax"]]
    colorbar = {
        "title": {"text": "dose rate<br>[µGy/h]"},
        "tickvals": np.log10(ticks),
        "ticktext": [f"{tick:g}" for tick in ticks],
    }
    customdata = np.column_stack(
        [
            flight.latitude,
            flight.longitude,
            flight.altitude,
            flight.dose_rate,
            flight.dose_equivalent_rate,
            flight.dose_equivalent_rate / flight.dose_rate,
        ]
    )
    return go.Scatter3d(
        x=air[0],
        y=air[1],
        z=air[2],
        mode="lines+markers",
        line={"color": log_dose_rate, "width": 5, **shades},
        marker={"size": 2, "color": log_dose_rate, "showscale": True, "colorbar": colorbar, **shades},
        text=np.datetime_as_string(flight.time),
        customdata=customdata,
        hovertemplate=HOVER,
    )


def end_labels(flight, air):
    """Build the two 3D labels with the time of the first and of the last fix."""
    return [
        {
            "x": air[0, index],
            "y": air[1, index],
            "z": air[2, index],
            "text": clock(flight.time[index]),
            "ax": 24,
            "ay": 24,
            "arrowhead": 0,
            "arrowwidth": 1,
            "arrowcolor": QUIET_INK,
            "xanchor": "left",
            "font": {"color": INK},
        }
        for index in first_and_last_fix(flight)
    ]


def plot_globe(flight, name, path):
    """Draw the 3D globe page of the flight and save it as HTML."""
    flight, _ = without_zero_fixes(flight)
    log_dose_rate = np.log10(flight.dose_rate)
    shades = {"colorscale": DOSE_COLORSCALE, "cmin": log_dose_rate.min(), "cmax": log_dose_rate.max()}
    # Lift the route above the ground, with the altitude stretched so it can be seen
    air = cartesian(flight.latitude, flight.longitude, EARTH_RADIUS_KM + ALTITUDE_STRETCH * flight.altitude / 1000)
    latitude, longitude = middle(flight.latitude, flight.longitude)
    # Camera and light look at the middle of the route
    eye = dict(zip("xyz", cartesian(latitude, longitude, CAMERA_DISTANCE)))
    light = dict(zip("xyz", cartesian(latitude, longitude, 1e5)))
    figure = go.Figure([earth(light), coastlines(), curtain(flight, air, shades), route(flight, air, shades)])
    hidden = {"visible": False}
    figure.update_layout(
        showlegend=False,
        margin={"l": 0, "r": 0, "t": 40, "b": 0},
        scene={
            "xaxis": hidden,
            "yaxis": hidden,
            "zaxis": hidden,
            "aspectmode": "data",
            "camera": {"eye": eye, "up": {"x": 0, "y": 0, "z": 1}},
            "annotations": end_labels(flight, air),
        },
    )
    write_page(
        figure,
        path,
        f"Route of {name} above the Earth, altitude stretched {ALTITUDE_STRETCH}×, colour = dose rate",
        "The line is the route of the flight, and the curtain below it reaches down to the ground. "
        "Drag to turn · scroll to zoom · hover the route for its values.",
        name,
    )


def write_route(flight, path):
    """Write the route as a GeoJSON file, one line for each unbroken run of GPS fixes."""
    flight, _ = without_zero_fixes(flight)
    has_fix = ~np.isnan(flight.latitude)
    # Split the rows into runs where the fix is present or missing
    runs = np.split(np.arange(len(has_fix)), np.flatnonzero(np.diff(has_fix)) + 1)
    positions = np.column_stack([flight.longitude, flight.latitude])
    features = [
        {
            "type": "Feature",
            "properties": {
                "first_fix": flight.time[run[0]].item().isoformat(),
                "last_fix": flight.time[run[-1]].item().isoformat(),
                "stroke": INK,
                "stroke-width": ROUTE_WIDTH,
            },
            "geometry": {"type": "LineString", "coordinates": positions[run].tolist()},
        }
        for run in runs
        if has_fix[run[0]] and len(run) > 1
    ]
    collection = {"type": "FeatureCollection", "features": features}
    Path(path).write_text(json.dumps(collection, indent=1) + "\n", encoding="utf-8")


def main():
    """Read the .dat file from the command line and write all figures and the route file."""
    parser = argparse.ArgumentParser(
        description="Plot the route, the dose rate and the dose equivalent rate of a .dat file."
    )
    parser.add_argument("dat", type=Path, help="the .dat file, for example results/1_conversion/task1.dat")
    parser.add_argument("out", type=Path, help="the folder for the figures, for example results/2_plots")
    args = parser.parse_args()
    flight = read_dat(args.dat)
    # A file without any GPS fix cannot give a route
    if np.isnan(without_zero_fixes(flight)[0].latitude).all():
        raise SystemExit(
            f"{args.dat} holds no GPS fix, so it has no route and no altitude to plot. "
            "For a binary file, the figure of hawk.analysis.decoder shows the dose rates over time."
        )
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / args.dat.stem
    plot_map(flight, args.dat.name, f"{stem}_map.png")
    plot_dashboard(flight, args.dat.name, f"{stem}_dashboard.png")
    plot_globe(flight, args.dat.name, f"{stem}_globe.html")
    write_route(flight, f"{stem}_route.geojson")


if __name__ == "__main__":
    main()
