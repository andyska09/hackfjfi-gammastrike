import argparse
from pathlib import Path
from typing import NamedTuple

import cartopy
import cartopy.crs as ccrs
import cartopy.feature as cfeature
import matplotlib
import matplotlib.dates as mdates
import numpy as np
import plotly.graph_objects as go
import shapely
from matplotlib.colors import LinearSegmentedColormap, LogNorm
from matplotlib.figure import Figure
from matplotlib.ticker import LogLocator
from scipy.stats import spearmanr

from hawk.analysis.corrections import EARTH_RADIUS_KM, EVENT_QUALITY_FACTOR

INK, QUIET_INK, GRID, AXIS = "#191919", "#666666", "#e7e7e7", "#c2c2c2"
OCEAN, LAND, COAST = "#f9f9f9", "#e7e7e7", "#9c9c9c"
DOSE_COLOR, DOSE_EQUIVALENT_COLOR, EVENT_COLOR = "#257de0", "#f47230", "#00b894"
DOSE_RAMP = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]
DOSE_COLORMAP = LinearSegmentedColormap.from_list("dose", DOSE_RAMP)
GLOBE_BACKGROUND, GLOBE_INK, GLOBE_QUIET_INK = "#111111", "#efefef", "#9c9c9c"
GLOBE_OCEAN, GLOBE_LAND, GLOBE_COAST = "#1e2124", "#34363a", "#6b6f75"
ROUTE_RAMP = ["#c66000", "#d97f3b", "#eb9e69", "#fdbd93", "#ffdcbc"]
ROUTE_COLORSCALE = [[step / (len(ROUTE_RAMP) - 1), color] for step, color in enumerate(ROUTE_RAMP)]

ALTITUDE_STRETCH = 100
CAMERA_DISTANCE = 1.3
MAP_MARGIN = 5

HOVER = (
    "<b>%{customdata[3]:.3f} µGy/h</b> dose rate<br>"
    "<b>%{customdata[4]:.3f} µSv/h</b> dose equivalent rate<br>"
    "<b>%{customdata[5]:.2f}</b> Q<br>"
    "<b>%{customdata[2]:.0f} m</b> altitude<br>"
    "%{customdata[0]:.4f}°, %{customdata[1]:.4f}°<br>"
    "%{text} UTC<extra></extra>"
)

cartopy.config["pre_existing_data_dir"] = Path(__file__).parent / "maps"

matplotlib.rcParams.update(
    {
        "font.size": 10,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": QUIET_INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.titlelocation": "left",
        "axes.titlesize": 11,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": QUIET_INK,
        "ytick.color": QUIET_INK,
        "legend.frameon": False,
        "savefig.dpi": 200,
    }
)


class Flight(NamedTuple):
    time: np.ndarray
    latitude: np.ndarray
    longitude: np.ndarray
    altitude: np.ndarray
    dose_rate: np.ndarray
    dose_equivalent_rate: np.ndarray


def read_dat(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows = [line.split(",") for line in lines if not line.startswith("#")]
    time = np.array([row[0].strip() for row in rows], dtype="datetime64[s]")
    return Flight(time, *np.array([row[1:6] for row in rows], dtype=float).T)


def dose_event(flight):
    return flight.dose_equivalent_rate / flight.dose_rate > EVENT_QUALITY_FACTOR


def dose_rate_altitude_correlation(flight):
    calm = ~np.isnan(flight.altitude) & ~dose_event(flight)
    return spearmanr(flight.altitude[calm], flight.dose_rate[calm]).statistic


def cartesian(latitude, longitude, radius):
    latitude, longitude = np.radians(latitude), np.radians(longitude)
    return np.array(
        [
            radius * np.cos(latitude) * np.cos(longitude),
            radius * np.cos(latitude) * np.sin(longitude),
            radius * np.sin(latitude),
        ]
    )


def middle(latitude, longitude):
    x, y, z = np.nanmean(cartesian(latitude, longitude, 1.0), axis=1)
    return np.degrees(np.arctan2(z, np.hypot(x, y))), np.degrees(np.arctan2(y, x))


def first_and_last_fix(flight):
    fixes = np.flatnonzero(~np.isnan(flight.altitude))
    return [fixes[0], fixes[-1]]


def clock(time):
    return f"{time.item():%H:%M} UTC"


def base_map(figure, place, longitudes, latitudes, margin):
    latitude, longitude = middle(latitudes, longitudes)
    axes = figure.add_subplot(place, projection=ccrs.Orthographic(longitude, latitude))
    axes.set_extent(
        [
            np.nanmin(longitudes) - margin,
            np.nanmax(longitudes) + margin,
            np.nanmin(latitudes) - margin,
            np.nanmax(latitudes) + margin,
        ],
        crs=ccrs.PlateCarree(),
    )
    axes.add_feature(cfeature.OCEAN.with_scale("110m"), facecolor=OCEAN)
    axes.add_feature(cfeature.LAND.with_scale("110m"), facecolor=LAND)
    axes.coastlines("110m", color=COAST, linewidth=0.4)
    axes.gridlines(color=GRID, linewidth=0.5)
    return axes


def plot_map(flight, name, path):
    figure = Figure(figsize=(7, 7.8), layout="constrained")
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
        axes.annotate(clock(flight.time[index]), (x, y), xytext=(6, -4), textcoords="offset points", va="top")
    colorbar = figure.colorbar(points, ax=axes, orientation="horizontal", shrink=0.6, label="dose rate [µGy/h]")
    colorbar.ax.xaxis.set_major_formatter("{x:g}")
    axes.set_title(f"GPS route of {name}")
    figure.savefig(path)


def plot_dashboard(flight, name, path):
    figure = Figure(figsize=(13, 7), layout="constrained")
    grid = figure.add_gridspec(2, 2, width_ratios=(2, 1), height_ratios=(3, 2))
    rates = figure.add_subplot(grid[0, 0])
    altitude = figure.add_subplot(grid[1, 0], sharex=rates)
    scatter = figure.add_subplot(grid[:, 1])
    event = dose_event(flight)

    for axes in (rates, altitude):
        axes.fill_between(
            flight.time,
            0,
            1,
            where=event,
            transform=axes.get_xaxis_transform(),
            color=EVENT_COLOR,
            alpha=0.15,
            linewidth=0,
            label=f"dose event, Q > {EVENT_QUALITY_FACTOR}",
        )

    rates.plot(flight.time, flight.dose_rate, color=DOSE_COLOR, linewidth=1.2, label="dose rate [µGy/h]")
    rates.plot(
        flight.time,
        flight.dose_equivalent_rate,
        color=DOSE_EQUIVALENT_COLOR,
        linewidth=1.2,
        label="dose equivalent rate [µSv/h]",
    )
    rates.set(
        title="Dose rate and dose equivalent rate over time",
        ylabel="rate [µGy/h or µSv/h], log scale",
        xlabel="time [UTC]",
        yscale="log",
    )
    rates.legend(loc="upper right")

    altitude.plot(flight.time, flight.altitude / 1000, color=INK, linewidth=1.2)
    altitude.set(title="Altitude over time", ylabel="altitude [km]", xlabel="time [UTC]")
    locator = mdates.AutoDateLocator()
    altitude.xaxis.set_major_locator(locator)
    altitude.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))

    for rows, color, label in (
        (~event, DOSE_COLOR, "outside the dose event"),
        (event, EVENT_COLOR, f"dose event, Q > {EVENT_QUALITY_FACTOR}" + ", not in ρ"),
    ):
        scatter.scatter(
            flight.altitude[rows] / 1000,
            flight.dose_rate[rows],
            s=12,
            color=color,
            edgecolors="white",
            linewidths=0.4,
            label=label,
        )
    scatter.legend(loc="upper left", bbox_to_anchor=(0.02, 0.88))
    scatter.set(
        title="Dose rate vs altitude",
        xlabel="altitude [km]",
        ylabel="dose rate [µGy/h], log scale",
        yscale="log",
    )
    scatter.text(
        0.04,
        0.96,
        "rank correlation of altitude and dose rate,\n"
        f"outside the dose event: Spearman ρ = {dose_rate_altitude_correlation(flight):.2f}",
        transform=scatter.transAxes,
        va="top",
    )

    for axes in (rates, altitude, scatter):
        axes.grid()
    for axes in (rates, scatter):
        axes.yaxis.set_major_locator(LogLocator(subs=(1, 2, 5)))
        axes.yaxis.set_major_formatter("{x:g}")
    figure.suptitle(f"{name}, {flight.time[0].item():%d %b %Y}", x=0.01, ha="left")
    figure.savefig(path)


def earth(light):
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
        colorscale=[[0, GLOBE_OCEAN], [1, GLOBE_LAND]],
        showscale=False,
        hoverinfo="skip",
        lighting={"ambient": 0.7, "diffuse": 0.3, "specular": 0, "fresnel": 0},
        lightposition=light,
    )


def coastlines():
    pieces = []
    for line in cfeature.COASTLINE.with_scale("110m").geometries():
        longitude, latitude = np.array(line.coords).T
        pieces += [cartesian(latitude, longitude, EARTH_RADIUS_KM * 1.002), np.full((3, 1), np.nan)]
    x, y, z = np.hstack(pieces)
    return go.Scatter3d(x=x, y=y, z=z, mode="lines", line={"color": GLOBE_COAST, "width": 1.5}, hoverinfo="skip")


def curtain(flight, air, shades):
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
    log_dose_rate = np.log10(flight.dose_rate)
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
            "arrowcolor": GLOBE_QUIET_INK,
            "xanchor": "left",
            "font": {"color": GLOBE_INK},
        }
        for index in first_and_last_fix(flight)
    ]


def plot_globe(flight, name, path):
    log_dose_rate = np.log10(flight.dose_rate)
    shades = {"colorscale": ROUTE_COLORSCALE, "cmin": log_dose_rate.min(), "cmax": log_dose_rate.max()}
    air = cartesian(flight.latitude, flight.longitude, EARTH_RADIUS_KM + ALTITUDE_STRETCH * flight.altitude / 1000)
    latitude, longitude = middle(flight.latitude, flight.longitude)
    eye = dict(zip("xyz", cartesian(latitude, longitude, CAMERA_DISTANCE)))
    light = dict(zip("xyz", cartesian(latitude, longitude, 1e5)))
    figure = go.Figure([earth(light), coastlines(), curtain(flight, air, shades), route(flight, air, shades)])
    hidden = {"visible": False}
    figure.update_layout(
        template="plotly_dark",
        paper_bgcolor=GLOBE_BACKGROUND,
        title={"text": f"Route of {name} above the Earth, altitude stretched {ALTITUDE_STRETCH}×, color = dose rate"},
        font={"family": "system-ui, -apple-system, Segoe UI, sans-serif", "color": GLOBE_INK},
        showlegend=False,
        margin={"l": 0, "r": 0, "t": 60, "b": 30},
        annotations=[
            {
                "text": "drag to turn · scroll to zoom · hover the route for its values",
                "x": 0.01,
                "y": 0.0,
                "xref": "paper",
                "yref": "paper",
                "xanchor": "left",
                "showarrow": False,
                "font": {"color": GLOBE_QUIET_INK},
            }
        ],
        scene={
            "xaxis": hidden,
            "yaxis": hidden,
            "zaxis": hidden,
            "aspectmode": "data",
            "camera": {"eye": eye, "up": {"x": 0, "y": 0, "z": 1}},
            "annotations": end_labels(flight, air),
        },
    )
    figure.write_html(
        path,
        include_plotlyjs=True,
        default_height="100vh",
        post_script=f"document.body.style.cssText = 'margin: 0; background: {GLOBE_BACKGROUND}';",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Plot the route, the dose rate and the dose equivalent rate of a .dat file."
    )
    parser.add_argument("dat", type=Path, help="the .dat file, for example results/1_conversion/task1.dat")
    parser.add_argument("out", type=Path, help="the folder for the figures, for example results/2_plots")
    args = parser.parse_args()
    flight = read_dat(args.dat)
    args.out.mkdir(parents=True, exist_ok=True)
    stem = args.out / args.dat.stem
    plot_map(flight, args.dat.name, f"{stem}_map.png")
    plot_dashboard(flight, args.dat.name, f"{stem}_dashboard.png")
    plot_globe(flight, args.dat.name, f"{stem}_globe.html")


if __name__ == "__main__":
    main()
