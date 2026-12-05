"""Write one HTML dashboard with three interactive views: flight, detector files and two detectors."""

import argparse
from pathlib import Path

import cartopy.crs as ccrs
import cartopy.feature as cfeature
import numpy as np
import plotly.graph_objects as go

from hawk.analysis.corrections import EARTH_RADIUS_KM, EVENT_QUALITY_FACTOR
from hawk.figures.comparison import read_table
from hawk.figures.dos_plots import dose_distribution_on_log_bins, edges
from hawk.figures.plots import MAP_MARGIN, Flight, clock, middle, without_zero_fixes
from hawk.figures.style import (
    AXIS,
    COAST,
    DISAGREEMENT_COLOR,
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    EVENT_COLOR,
    FAULTS,
    FILL,
    FIRST_DETECTOR_COLOR,
    GRID,
    INK,
    LAND,
    MUTED,
    PAPER,
    RAW_COLOR,
    SECOND_DETECTOR_COLOR,
    TEMPERATURE_COLOR,
    VOLTAGE_COLOR,
    name_panel,
    page,
    plot_div,
)
from hawk.figures.two_detectors import (
    DISAGREEMENT_FACTOR,
    DISAGREEMENT_HEADER,
    DOSE_EQUIVALENT_RATE,
    DOSE_RATE,
    disagreement,
    disagreement_lines,
    on_the_clock_of,
    read_detector,
)

TITLE = "Hawk dashboard"
SENTENCE = (
    "Three views of the HAWK data: the flight of task 1, the three binary files, and two detectors on one flight. "
    "The buttons choose the view, the menu above the plots chooses the file. "
    "Drag to zoom, double click to go back, move the mouse over a plot to read the values. "
    "In the flight view, a mark on the map shows where the plane was at the time under the mouse."
)
SOURCE = (
    "results/3_corrections/task1_full.dat, task1_full_corrected.dat, task1_full_corrected_sections.dat; "
    "results/4_dos_programs/*_dose.dat, *_spectrum.dat; results/5_decoder/*_dose.dat, *_spectrum.dat"
)
SCRIPT = """
<script>
const buttons = [...document.querySelectorAll("nav button")];
const views = buttons.map((button) => button.dataset.view);
function show(view) {
  for (const section of document.querySelectorAll("section")) section.hidden = section.id !== view;
  for (const button of buttons) button.classList.toggle("shown", button.dataset.view === view);
  Plotly.Plots.resize(document.querySelector("#" + view + " .plotly-graph-div"));
}
function showTheViewOfTheAddress() {
  const view = location.hash.slice(1);
  show(views.includes(view) ? view : views[0]);
}
for (const button of buttons) button.onclick = () => { location.hash = button.dataset.view; };
window.onhashchange = showTheViewOfTheAddress;
showTheViewOfTheAddress();
const flight = document.getElementById("flight_plot");
const planeMarker = flight.data.length - 1;
function markThePlane(x, y) {
  Plotly.restyle(flight, {x: [x], y: [y]}, planeMarker);
}
flight.on("plotly_hover", (event) => {
  const point = event.points.find((point) => point.data.meta);
  if (!point) return;
  const route = flight.data.find((trace) => trace.meta === point.data.meta && trace.xaxis === "x2");
  markThePlane([route.x[point.pointNumber]], [route.y[point.pointNumber]]);
});
flight.on("plotly_unhover", () => markThePlane([], []));
</script>
"""

FLIGHT_FILES = {"corrected": "task1_full_corrected.dat", "raw": "task1_full.dat"}
SECTIONS_FILE = "task1_full_corrected_sections.dat"
BINARY_FILES = ("E1906211", "E0001011", "D2103241")
FIRST_DETECTOR, SECOND_DETECTOR = "E0001011", "D2103241"
FAULT_COLORS = {
    "dose_event": EVENT_COLOR,
    "voltage": VOLTAGE_COLOR,
    "voltage_constant": VOLTAGE_COLOR,
    "temperature": TEMPERATURE_COLOR,
    "temperature_constant": TEMPERATURE_COLOR,
}

HALF_MINUTE = np.timedelta64(30, "s")
PANEL_GAP, PANEL_GAP_WITH_AN_AXIS = 0.045, 0.1
SMALLEST_HEIGHT = 780
THIN, NORMAL, WIDE, VERY_WIDE = 1.0, 1.5, 2.0, 4.5
BAND_KEY_SIZE = 12
PLANE_MARKER_SIZE = 14
CLOCK_FORMAT = "%H:%M:%S"
SPECTRUM_BOTTOM, EMPTY_BIN_BELOW_THE_BOTTOM = 0.3, 0.03
HIDDEN_AXIS = {"showticklabels": False, "ticks": "", "showgrid": False, "mirror": True, "showspikes": False}
UPPER_X_AXES = (("x3", "y"), ("x4", "y3"))
MENU = {
    "bgcolor": PAPER,
    "bordercolor": AXIS,
    "xanchor": "right",
    "y": 1,
    "yanchor": "bottom",
    "pad": {"b": 4},
}
ROUTE_HOVER = (
    "%{customdata[0]}<br>"
    "latitude %{customdata[1]:.4f}°, longitude %{customdata[2]:.4f}°<br>"
    "altitude %{customdata[3]:,.0f} m<br>"
    "dose rate %{customdata[4]:.3f} µGy/h<br>"
    "dose equivalent rate %{customdata[5]:.3f} µSv/h<extra></extra>"
)
FAULT_HOVER = (
    "%{y}: %{customdata[0]} to %{customdata[1]}, %{customdata[2]:.0f} rows, "
    "correction: %{customdata[3]}<extra></extra>"
)


def stack(shares, gap=PANEL_GAP):
    """Split the height into panel domains by shares, with a gap between panels."""
    height = (1 - gap * (len(shares) - 1)) / sum(shares)
    top, domains = 1.0, []
    for share in shares:
        domains.append([round(max(top - share * height, 0), 4), round(top, 4)])
        top -= share * height + gap
    return domains


def shown_only(figure, group):
    """Return the visibility flags that show only the traces of one group (and the shared ones)."""
    return [trace.meta in (None, group) for trace in figure.data]


def stairs(values, bin_edges, empty=np.nan):
    """Turn bin values into step-line points; bins with no counts become `empty`."""
    return np.repeat(bin_edges, 2)[1:-1], np.repeat(np.where(values > 0, values, empty), 2)


def route_of(table):
    """Return the route without the fixes at 0 N, 0 E."""
    return without_zero_fixes(Flight(*(getattr(table, name) for name in Flight._fields)))[0]


def projected(projection, route):
    """Project the route longitude and latitude to the map plane."""
    x, y, _ = projection.transform_points(ccrs.PlateCarree(), route.longitude, route.latitude).T
    return x, y


def land(projection):
    """Make the land outline of the map as one filled trace."""
    x, y = [], []
    for geometry in cfeature.LAND.with_scale("110m").geometries():
        for polygon in projection.project_geometry(geometry, ccrs.PlateCarree()).geoms:
            for ring in (polygon.exterior, *polygon.interiors):
                ring_x, ring_y = ring.xy
                # None breaks the line between rings.
                x += [*ring_x, None]
                y += [*ring_y, None]
    return go.Scatter(
        x=x,
        y=y,
        xaxis="x2",
        yaxis="y6",
        mode="lines",
        fill="toself",
        fillcolor=LAND,
        line={"color": COAST, "width": THIN},
        hoverinfo="skip",
        showlegend=False,
    )


def fault_bars(sections, fault):
    """Make horizontal bars for the faulty sections of one kind of fault."""
    rows = sections.fault == fault
    first, last = sections.first[rows], sections.last[rows]
    color = FAULT_COLORS.get(fault, MUTED)
    hatched = "hatch" in FAULTS.get(fault, ("", {}))[1]
    return go.Bar(
        base=first - HALF_MINUTE,
        x=(last - first + 2 * HALF_MINUTE) / np.timedelta64(1, "ms"),
        y=[fault.replace("_", " ")] * rows.sum(),
        yaxis="y5",
        orientation="h",
        marker={"color": color, "line": {"color": color, "width": THIN}, "pattern": {"shape": "/" if hatched else ""}},
        customdata=np.column_stack(
            [
                [clock(time) for time in first],
                [clock(time) for time in last],
                sections.rows[rows],
                sections.correction[rows],
            ]
        ),
        hovertemplate=FAULT_HOVER,
        showlegend=False,
    )


def flight_traces(table, route, projection, group):
    """Make all traces of one flight file: rates, Q, altitude, voltage, temperature and the map route."""
    x, y = projected(projection, route)
    over_time = {"x": table.time, "meta": group, "visible": group == "corrected", "mode": "lines"}
    return [
        go.Scatter(
            y=table.dose_rate,
            yaxis="y",
            name="dose rate [µGy/h]",
            line={"color": DOSE_COLOR, "width": NORMAL},
            hovertemplate="%{y:.3f}",
            **over_time,
        ),
        go.Scatter(
            y=table.dose_equivalent_rate,
            yaxis="y",
            name="dose equivalent rate [µSv/h]",
            line={"color": DOSE_EQUIVALENT_COLOR, "width": WIDE},
            hovertemplate="%{y:.3f}",
            **over_time,
        ),
        go.Scatter(
            y=table.quality_factor,
            yaxis="y7",
            name="quality factor Q",
            line={"color": INK, "width": THIN},
            hovertemplate="%{y:.2f}",
            showlegend=False,
            **over_time,
        ),
        go.Scatter(
            y=table.altitude / 1000,
            yaxis="y2",
            name="altitude",
            line={"color": INK, "width": THIN},
            hovertemplate="%{y:.2f} km",
            showlegend=False,
            **over_time,
        ),
        go.Scatter(
            y=table.high_voltage,
            yaxis="y3",
            name="high voltage",
            line={"color": VOLTAGE_COLOR, "width": NORMAL},
            hovertemplate="%{y} V",
            showlegend=False,
            **over_time,
        ),
        go.Scatter(
            y=table.temperature,
            yaxis="y4",
            name="temperature",
            line={"color": TEMPERATURE_COLOR, "width": NORMAL, "dash": "dashdot"},
            hovertemplate="%{y} °C",
            showlegend=False,
            **over_time,
        ),
        go.Scatter(
            x=x.tolist(),
            y=y.tolist(),
            xaxis="x2",
            yaxis="y6",
            mode="lines",
            line={"color": INK if group == "corrected" else RAW_COLOR, "width": WIDE},
            customdata=np.column_stack(
                [
                    [clock(time) for time in route.time],
                    route.latitude,
                    route.longitude,
                    route.altitude,
                    route.dose_rate,
                    route.dose_equivalent_rate,
                ]
            ),
            hovertemplate=ROUTE_HOVER,
            meta=group,
            visible=group == "corrected",
            showlegend=False,
        ),
    ]


def flight_view(folder):
    """Make the flight figure, with a button to switch between the corrected and the raw file."""
    tables = {group: read_table(folder / name) for group, name in FLIGHT_FILES.items()}
    routes = {group: route_of(table) for group, table in tables.items()}
    sections = read_table(folder / SECTIONS_FILE)
    projection = ccrs.Orthographic(*reversed(middle(routes["corrected"].latitude, routes["corrected"].longitude)))
    figure = go.Figure(land(projection))
    for group, table in tables.items():
        figure.add_traces(flight_traces(table, routes[group], projection, group))
    figure.add_traces([fault_bars(sections, fault) for fault in dict.fromkeys(sections.fault)])
    figure.add_trace(
        go.Scatter(
            x=[],
            y=[],
            xaxis="x2",
            yaxis="y6",
            mode="markers",
            marker={"color": INK, "size": PLANE_MARKER_SIZE, "line": {"color": PAPER, "width": WIDE}},
            hoverinfo="skip",
            showlegend=False,
        )
    )
    figure.add_shape(
        type="line",
        xref="x domain",
        yref="y7",
        x0=0,
        x1=1,
        y0=EVENT_QUALITY_FACTOR,
        y1=EVENT_QUALITY_FACTOR,
        line={"color": EVENT_COLOR, "width": NORMAL},
        name=f"limit of the dose event, Q = {EVENT_QUALITY_FACTOR}",
        showlegend=True,
    )
    # Map limits cover both routes, plus a margin.
    x, y = np.hstack([projected(projection, route) for route in routes.values()])
    margin = np.radians(MAP_MARGIN) * EARTH_RADIUS_KM * 1000
    rates, quality, altitude, voltage, temperature, timeline = stack([16, 10, 9, 9, 9, 47])
    left, right = [0, 0.6], [0.65, 1]
    figure.update_layout(
        hovermode="x unified",
        hoversubplots="axis",
        barmode="overlay",
        bargap=0.3,
        legend={"title": {"text": FLIGHT_FILES["corrected"]}},
        xaxis={
            "domain": left,
            "anchor": "y5",
            "type": "date",
            "title": {"text": f"time [UTC], {tables['corrected'].time[0].item():%d %b %Y}"},
            "tickformat": "%H:%M",
            "hoverformat": f"{CLOCK_FORMAT} UTC",
        },
        yaxis={"domain": rates, "type": "log", "dtick": 1, "title": {"text": "[µGy/h or µSv/h]"}},
        yaxis2={"domain": altitude, "title": {"text": "[km]"}},
        yaxis3={"domain": voltage, "title": {"text": "[V]"}},
        yaxis4={"domain": temperature, "title": {"text": "[°C]"}},
        yaxis5={"domain": timeline, "autorange": "reversed", "automargin": True, "dtick": 1},
        xaxis2={
            "domain": right,
            "anchor": "y6",
            "range": [np.nanmin(x) - margin, np.nanmax(x) + margin],
            "unifiedhovertitle": {"text": "point of the route"},
            **HIDDEN_AXIS,
        },
        yaxis6={
            "anchor": "x2",
            "range": [np.nanmin(y) - margin, np.nanmax(y) + margin],
            "scaleanchor": "x2",
            **HIDDEN_AXIS,
        },
        yaxis7={"domain": quality, "type": "log", "dtick": 1, "title": {"text": "Q [1]"}},
        updatemenus=[
            {
                "type": "buttons",
                "direction": "right",
                "buttons": [
                    {
                        "label": group,
                        "method": "update",
                        "args": [{"visible": shown_only(figure, group)}, {"legend.title.text": name}],
                    }
                    for group, name in FLIGHT_FILES.items()
                ],
                "x": left[1],
                **MENU,
            }
        ],
    )
    name_panel(figure, "a", "Dose rate and dose equivalent rate, log scale", left[0], rates[1])
    name_panel(figure, "b", "Quality factor Q as the detector wrote it, log scale", left[0], quality[1])
    name_panel(figure, "c", "Altitude", left[0], altitude[1])
    name_panel(figure, "d", "High voltage of the detector", left[0], voltage[1])
    name_panel(figure, "e", "Temperature of the detector", left[0], temperature[1])
    name_panel(
        figure, "f", f"The {len(sections.fault)} faulty sections, one row for each kind of fault", left[0], timeline[1]
    )
    name_panel(figure, "g", "GPS route, without the fix at 0° N, 0° E", right[0], 1)
    return figure


def file_traces(folder, name):
    """Make the traces of one binary file: cumulative doses, merged spectrum and dose distribution."""
    dose = read_table(folder / f"{name}_dose.dat")
    spectrum = read_table(folder / f"{name}_spectrum.dat")
    common = {"meta": name, "visible": name == BINARY_FILES[0], "mode": "lines"}
    as_written = {"name": "as written by the detector", "legendgroup": "as written", **common}
    as_written["line"] = {"color": RAW_COLOR, "width": VERY_WIDE}
    counts_per_width = spectrum.counts / spectrum.width
    lineal_energy, counts = stairs(counts_per_width, edges(spectrum), EMPTY_BIN_BELOW_THE_BOTTOM)
    log_edges, share = dose_distribution_on_log_bins(spectrum)
    distribution_edges, distribution = stairs(share, log_edges)
    return [
        go.Scatter(x=dose.time, y=dose.cumulative_dose, yaxis="y", hovertemplate="%{y:.4g} µGy", **as_written),
        go.Scatter(
            x=dose.time,
            y=dose.cumulative_dose_dead_time_corrected,
            yaxis="y",
            name="dose with the dead time factor",
            line={"color": DOSE_COLOR, "width": NORMAL},
            hovertemplate="%{y:.4g} µGy",
            **common,
        ),
        go.Scatter(
            x=dose.time,
            y=dose.cumulative_dose_equivalent,
            yaxis="y2",
            hovertemplate="%{y:.4g} µSv",
            showlegend=False,
            **as_written,
        ),
        go.Scatter(
            x=dose.time,
            y=dose.cumulative_dose_equivalent_dead_time_corrected,
            yaxis="y2",
            name="dose equivalent with the dead time factor",
            line={"color": DOSE_EQUIVALENT_COLOR, "width": WIDE},
            hovertemplate="%{y:.4g} µSv",
            **common,
        ),
        go.Scatter(
            x=lineal_energy,
            y=counts,
            customdata=np.repeat(counts_per_width, 2),
            xaxis="x2",
            yaxis="y3",
            name="merged spectrum",
            line={"color": INK, "width": THIN},
            hovertemplate="%{customdata:.3g} counts per keV/µm",
            showlegend=False,
            **common,
        ),
        go.Scatter(
            x=distribution_edges,
            y=distribution,
            xaxis="x2",
            yaxis="y4",
            name="y·d(y)",
            line={"color": INK, "width": THIN},
            hovertemplate="%{y:.3f}",
            showlegend=False,
            **common,
        ),
    ]


def files_view(folder):
    """Make the figure of the three binary files, with a dropdown to choose the file."""
    figure = go.Figure()
    for name in BINARY_FILES:
        figure.add_traces(file_traces(folder, name))
    figure.add_traces([go.Scatter(xaxis=x, yaxis=y, hoverinfo="skip", showlegend=False) for x, y in UPPER_X_AXES])
    upper, lower = stack([1, 1], PANEL_GAP_WITH_AN_AXIS)
    left, right = [0, 0.45], [0.55, 1]
    figure.update_layout(
        hovermode="x unified",
        hoversubplots="axis",
        xaxis={"domain": left, "anchor": "y2", "title": {"text": "time [detector clock]"}, "hoverformat": CLOCK_FORMAT},
        yaxis={"domain": upper, "rangemode": "tozero", "title": {"text": "cumulative dose [µGy]"}},
        yaxis2={"domain": lower, "rangemode": "tozero", "title": {"text": "cumulative dose equivalent [µSv]"}},
        xaxis2={
            "domain": right,
            "anchor": "y4",
            "type": "log",
            "title": {"text": "lineal energy y [keV/µm], log scale"},
            "dtick": 1,
            "unifiedhovertitle": {"text": "y = %{x:.3g} keV/µm"},
        },
        yaxis3={
            "domain": upper,
            "anchor": "x2",
            "type": "log",
            "range": [np.log10(SPECTRUM_BOTTOM), None],
            "title": {"text": "counts per keV/µm, log scale"},
            "dtick": 1,
            "exponentformat": "power",
        },
        yaxis4={"domain": lower, "anchor": "x2", "rangemode": "tozero", "title": {"text": "y·d(y) [1]"}},
        xaxis3={"overlaying": "x", "anchor": "y", "matches": "x", "type": "date", "tickmode": "auto"},
        xaxis4={"overlaying": "x2", "anchor": "y3", "matches": "x2", "type": "log", "dtick": 1},
        updatemenus=[
            {
                "type": "dropdown",
                "buttons": [
                    {"label": name, "method": "restyle", "args": [{"visible": shown_only(figure, name)}]}
                    for name in BINARY_FILES
                ],
                "x": right[1],
                **MENU,
            }
        ],
    )
    name_panel(figure, "a", "Cumulative dose over time", left[0], upper[1])
    name_panel(figure, "b", "Cumulative dose equivalent over time", left[0], lower[1])
    name_panel(figure, "c", "Merged spectrum of the whole file", right[0], upper[1])
    name_panel(figure, "d", "Dose distribution y·d(y): equal areas are equal shares of the dose", right[0], lower[1])
    return figure


def detector_traces(detector, color, width, symbol, label):
    """Make the dose rate, dose equivalent rate and Q traces of one detector."""
    quality_factor = detector.values[:, DOSE_EQUIVALENT_RATE] / detector.values[:, DOSE_RATE]
    common = {"x": detector.time, "name": label, "legendgroup": detector.name}
    line = {"mode": "lines", "line": {"color": color, "width": width}}
    return [
        go.Scatter(
            y=detector.values[:, DOSE_RATE],
            yaxis="y",
            hovertemplate=f"{detector.name}: dose rate %{{y:.3f}} µGy/h<extra></extra>",
            **line,
            **common,
        ),
        go.Scatter(
            y=detector.values[:, DOSE_EQUIVALENT_RATE],
            yaxis="y2",
            hovertemplate=f"{detector.name}: dose equivalent rate %{{y:.3f}} µSv/h<extra></extra>",
            showlegend=False,
            **line,
            **common,
        ),
        go.Scatter(
            y=quality_factor,
            yaxis="y3",
            mode="markers",
            marker={"color": color, "symbol": symbol},
            hovertemplate=f"{detector.name}: Q %{{y:.2f}}<extra></extra>",
            showlegend=False,
            **common,
        ),
    ]


def disagreement_table(first, second, row_shift, place):
    """Make the table of the minutes where the two detectors disagree."""
    header = DISAGREEMENT_HEADER.removeprefix("# ").replace("_", " ").replace("uGy", "µGy").split(", ")
    cells = [line.replace("T", " ").split(", ") for line in disagreement_lines(first, second, row_shift)]
    return go.Table(
        domain={"x": place, "y": [0, 1]},
        columnwidth=[3, 2, 2, 2],
        header={"values": [f"<b>{name}</b>" for name in header], "fill": {"color": FILL}, "line": {"color": GRID}},
        cells={"values": list(zip(*cells)), "fill": {"color": PAPER}, "line": {"color": GRID}},
    )


def detectors_view(folder):
    """Make the figure that compares the two detectors on one flight."""
    second = read_detector(folder, SECOND_DETECTOR)
    first, clock_shift, row_shift, _ = on_the_clock_of(read_detector(folder, FIRST_DETECTOR), second)
    seconds = clock_shift / np.timedelta64(1, "s")
    left, right = [0, 0.6], [0.66, 1]
    figure = go.Figure(
        detector_traces(
            first, FIRST_DETECTOR_COLOR, WIDE, "circle", f"{first.name}, its clock moved by {seconds:,.0f} s"
        )
        + detector_traces(second, SECOND_DETECTOR_COLOR, THIN, "x-thin-open", second.name)
        + [
            go.Scatter(
                x=[None],
                y=[None],
                mode="markers",
                marker={"color": DISAGREEMENT_COLOR, "symbol": "square", "size": BAND_KEY_SIZE},
                name=f"minute where the dose rates differ more than {DISAGREEMENT_FACTOR} times",
                hoverinfo="skip",
            ),
            disagreement_table(first, second, row_shift, right),
        ]
    )
    # Mark each disagreeing minute as a band on the three time panels.
    off_first, _ = disagreement(first, second, row_shift)
    for row in off_first:
        for panel in ("y", "y2", "y3"):
            figure.add_shape(
                type="rect",
                xref="x",
                yref=f"{panel} domain",
                x0=first.time[row] - HALF_MINUTE,
                x1=first.time[row] + HALF_MINUTE,
                y0=0,
                y1=1,
                fillcolor=DISAGREEMENT_COLOR,
                line={"width": 0},
                layer="below",
            )
    dose_rate, dose_equivalent_rate, quality_factor = stack([1, 1, 1])
    figure.update_layout(
        hovermode="x unified",
        hoversubplots="axis",
        xaxis={
            "domain": left,
            "anchor": "y3",
            "type": "date",
            "title": {"text": f"time [clock of {second.name}]"},
            "hoverformat": CLOCK_FORMAT,
        },
        yaxis={"domain": dose_rate, "type": "log", "dtick": 1, "title": {"text": "dose rate [µGy/h]"}},
        yaxis2={
            "domain": dose_equivalent_rate,
            "type": "log",
            "dtick": 1,
            "title": {"text": "dose equivalent rate [µSv/h]"},
        },
        yaxis3={"domain": quality_factor, "type": "log", "dtick": 1, "title": {"text": "Q [1]"}},
    )
    name_panel(figure, "a", "Dose rate over time, log scale", left[0], dose_rate[1])
    name_panel(figure, "b", "Dose equivalent rate over time, log scale", left[0], dose_equivalent_rate[1])
    name_panel(
        figure, "c", "Quality factor Q of each minute: dose equivalent / dose, log scale", left[0], quality_factor[1]
    )
    name_panel(figure, "d", f"The {len(off_first)} minutes where the dose rates differ", right[0], 1)
    return figure


def write_dashboard(results, path):
    """Write the dashboard page with all views to one HTML file."""
    views = [("flight", "Flight", flight_view(results / "3_corrections"))]
    if (results / "4_dos_programs").is_dir():
        views.append(("files", "Detector files", files_view(results / "4_dos_programs")))
    views.append(("detectors", "Two detectors", detectors_view(results / "5_decoder")))
    buttons, sections = "", ""
    for view, label, figure in views:
        # Only the first plot carries the Plotly library, the others reuse it.
        plot = plot_div(figure, f"{view}_plot", with_plotly=not sections)
        buttons += f'<button data-view="{view}">{label}</button>'
        sections += f'<section id="{view}" style="min-height: {SMALLEST_HEIGHT}px">{plot}</section>'
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(page(TITLE, SENTENCE, SOURCE, f"<nav>{buttons}</nav>{sections}{SCRIPT}"), encoding="utf-8")


def main():
    """Read the command line and write the dashboard."""
    parser = argparse.ArgumentParser(
        description="Write the interactive dashboard: one HTML file with three views, which works with no network."
    )
    parser.add_argument("results", type=Path, help="the results folder, for example results")
    parser.add_argument("out", type=Path, help="the folder for the page, for example results/6_dashboard")
    args = parser.parse_args()
    write_dashboard(args.results, args.out / "index.html")


if __name__ == "__main__":
    main()
