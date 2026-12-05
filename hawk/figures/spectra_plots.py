import argparse
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from hawk.analysis.spectra import peak_centres, peak_slope, read_spectra
from hawk.figures.plots import AXIS, DOSE_COLOR, GRID, INK, QUIET_INK

TARGET_PEAK = 129.0
HI_GAIN_TOP = 25.5
LOW_END_RANGE = (0.0, 5.0)
PEAK_RANGE = (60.0, 200.0)
HEADROOM = 1.08
SLIDER_LENGTH = 0.6
QUANTITY = {"V": "high voltage", "°C": "temperature"}


def highest_count(spectra, window):
    low, high = window
    rows = (spectra.lineal_energy >= low) & (spectra.lineal_energy <= high)
    return HEADROOM * spectra.counts[rows].max()


def spectrum(spectra, column, rows, color, width, name):
    return go.Scatter(
        x=spectra.lineal_energy[rows],
        y=spectra.counts[rows, column],
        mode="lines",
        line={"color": color, "width": width, "shape": "hvh"},
        name=name,
        legendgroup=name,
        showlegend=bool(rows[0]),
        hovertemplate=f"%{{x:.1f}} keV/µm<br>%{{y:.0f}} counts<extra>{name}</extra>",
    )


def vertical_line(lineal_energy, top, color, dash, name):
    return go.Scatter(
        x=[lineal_energy, lineal_energy],
        y=[0, top],
        mode="lines",
        line={"color": color, "width": 1, "dash": dash},
        name=name,
        hoverinfo="skip",
    )


def plot_spectra(spectra, name, path):
    centres = peak_centres(spectra)
    reference = np.argmin(np.abs(centres - TARGET_PEAK))
    labels = [f"{setting:g} {spectra.unit}" for setting in spectra.settings]
    readouts = [f"{label}: alpha peak at {centre:.2f} keV/µm" for label, centre in zip(labels, centres)]
    hi_gain = spectra.lineal_energy <= HI_GAIN_TOP
    panels = ((1, hi_gain), (2, ~hi_gain))
    peak_top = highest_count(spectra, PEAK_RANGE)

    figure = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
        subplot_titles=(
            "Low end, hi-gain MCA",
            "Alpha peak, lo-gain MCA",
        ),
    )
    for panel, rows in panels:
        trace = spectrum(spectra, reference, rows, AXIS, 3, f"reference: {labels[reference]}")
        figure.add_trace(trace, row=1, col=panel)
    for column, centre in enumerate(centres):
        selected = {"visible": column == 0, "meta": column}
        for panel, rows in panels:
            trace = spectrum(spectra, column, rows, DOSE_COLOR, 1.5, f"selected: {labels[column]}")
            figure.add_trace(trace.update(selected), row=1, col=panel)
        centre_line = vertical_line(centre, peak_top, DOSE_COLOR, "dash", "centre of the selected alpha peak")
        figure.add_trace(centre_line.update(selected), row=1, col=2)
    target = f"{TARGET_PEAK:g} keV/µm, from the task text"
    figure.add_trace(vertical_line(TARGET_PEAK, peak_top, INK, "dot", target), row=1, col=2)

    steps = [
        {
            "label": label,
            "method": "update",
            "args": [
                {"visible": [trace.meta is None or trace.meta == step for trace in figure.data]},
                {"title.subtitle.text": readout},
            ],
        }
        for step, (label, readout) in enumerate(zip(labels, readouts))
    ]
    figure.update_layout(
        template="plotly_white",
        paper_bgcolor="white",
        plot_bgcolor="white",
        font={"family": "system-ui, -apple-system, Segoe UI, sans-serif", "color": INK},
        title={
            "text": f"{name}: the alpha peak moves {peak_slope(spectra):.3f} keV/µm per {spectra.unit}",
            "subtitle": {"text": readouts[0], "font": {"color": DOSE_COLOR, "size": 15}},
        },
        legend={"x": 1.01, "xanchor": "left", "y": 1, "yanchor": "top", "font": {"color": QUIET_INK}},
        margin={"l": 70, "r": 30, "t": 110, "b": 40},
        sliders=[
            {
                "active": 0,
                "steps": steps,
                "len": SLIDER_LENGTH,
                "x": 0.5,
                "xanchor": "center",
                "currentvalue": {
                    "prefix": f"{QUANTITY[spectra.unit]}: ",
                    "xanchor": "center",
                    "font": {"size": 18, "color": INK},
                },
                "pad": {"t": 60},
                "font": {"size": 14, "color": QUIET_INK},
                "bgcolor": GRID,
                "activebgcolor": DOSE_COLOR,
                "bordercolor": AXIS,
                "tickcolor": AXIS,
                "ticklen": 6,
                "minorticklen": 0,
            }
        ],
    )
    figure.update_xaxes(
        title_text="lineal energy y [keV/µm]",
        title_font_color=QUIET_INK,
        tickfont_color=QUIET_INK,
        gridcolor=GRID,
        linecolor=AXIS,
        tickcolor=AXIS,
        ticks="outside",
        showline=True,
        zeroline=False,
    )
    figure.update_yaxes(
        title_font_color=QUIET_INK,
        tickfont_color=QUIET_INK,
        gridcolor=GRID,
        linecolor=AXIS,
        tickcolor=AXIS,
        ticks="outside",
        showline=True,
        zeroline=False,
    )
    figure.update_xaxes(range=LOW_END_RANGE, row=1, col=1)
    figure.update_xaxes(range=PEAK_RANGE, row=1, col=2)
    figure.update_yaxes(
        range=[0, highest_count(spectra, LOW_END_RANGE)], title_text="counts per channel of 0.1 keV/µm", row=1, col=1
    )
    figure.update_yaxes(range=[0, peak_top], title_text="counts per channel of 1.5 keV/µm", row=1, col=2)
    figure.write_html(
        path,
        include_plotlyjs=True,
        default_height="100vh",
        post_script="document.body.style.cssText = 'margin: 0; background: white';",
    )


def main():
    parser = argparse.ArgumentParser(
        description="Plot the calibration spectra of a helper file, with a slider over its voltage or temperature."
    )
    parser.add_argument(
        "spectra", type=Path, help="the helper file, for example assignments/2/spectra_voltage_dependence.dat"
    )
    parser.add_argument("out", type=Path, help="the folder for the figure, for example results/3_corrections")
    args = parser.parse_args()
    args.out.mkdir(parents=True, exist_ok=True)
    plot_spectra(read_spectra(args.spectra), args.spectra.name, args.out / f"{args.spectra.stem}.html")


if __name__ == "__main__":
    main()
