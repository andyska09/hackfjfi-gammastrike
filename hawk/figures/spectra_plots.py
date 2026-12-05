"""Interactive figure of the calibration spectra with a slider over voltage or temperature."""

import argparse
from pathlib import Path

import numpy as np
import plotly.graph_objects as go
from plotly.subplots import make_subplots

from hawk.analysis.spectra import peak_centres, peak_slope, read_spectra
from hawk.figures.style import AXIS, GRID, INK, PAGE_READOUT_SIZE, QUIET_INK, RAW_COLOR, name_panel, write_page

TARGET_PEAK = 129.0
HI_GAIN_TOP = 25.5
LOW_END_RANGE = (0.0, 5.0)
PEAK_RANGE = (60.0, 200.0)
HEADROOM = 1.08
SLIDER_LENGTH = 0.6
QUANTITY = {"V": "high voltage", "°C": "temperature"}


def highest_count(spectra, window):
    """Return the highest count inside the lineal energy window, with some headroom on top."""
    low, high = window
    rows = (spectra.lineal_energy >= low) & (spectra.lineal_energy <= high)
    return HEADROOM * spectra.counts[rows].max()


def spectrum(spectra, column, rows, color, width, name):
    """Return a plotly line of one spectrum, for the channels in `rows`."""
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
    """Return a plotly vertical line at the given lineal energy."""
    return go.Scatter(
        x=[lineal_energy, lineal_energy],
        y=[0, top],
        mode="lines",
        line={"color": color, "width": 1, "dash": dash},
        name=name,
        hoverinfo="skip",
    )


def plot_spectra(spectra, name, path):
    """Build the page with two panels (low end and alpha peak) and a slider, and write it to `path`."""
    # The reference is the spectrum whose alpha peak is closest to the target.
    centres = peak_centres(spectra)
    reference = np.argmin(np.abs(centres - TARGET_PEAK))
    labels = [f"{setting:g} {spectra.unit}" for setting in spectra.settings]
    readouts = [f"{label}: alpha peak at {centre:.2f} keV/µm" for label, centre in zip(labels, centres)]
    hi_gain = spectra.lineal_energy <= HI_GAIN_TOP
    # Panel 1 shows the hi-gain channels, panel 2 the lo-gain ones.
    panels = ((1, hi_gain), (2, ~hi_gain))
    peak_top = highest_count(spectra, PEAK_RANGE)

    figure = make_subplots(
        rows=1,
        cols=2,
        horizontal_spacing=0.08,
    )
    for panel, rows in panels:
        trace = spectrum(spectra, reference, rows, RAW_COLOR, 3, f"reference: {labels[reference]}")
        figure.add_trace(trace, row=1, col=panel)
    # One spectrum and one peak line per setting; only the first is visible at the start.
    for column, centre in enumerate(centres):
        selected = {"visible": column == 0, "meta": column}
        for panel, rows in panels:
            trace = spectrum(spectra, column, rows, INK, 1.5, f"selected: {labels[column]}")
            figure.add_trace(trace.update(selected), row=1, col=panel)
        centre_line = vertical_line(centre, peak_top, INK, "dash", "centre of the selected alpha peak")
        figure.add_trace(centre_line.update(selected), row=1, col=2)
    target = f"{TARGET_PEAK:g} keV/µm, from the task text"
    figure.add_trace(vertical_line(TARGET_PEAK, peak_top, QUIET_INK, "dot", target), row=1, col=2)

    # Each slider step shows the traces of one setting and updates the readout text.
    steps = [
        {
            "label": label,
            "method": "update",
            "args": [
                {"visible": [trace.meta is None or trace.meta == step for trace in figure.data]},
                {"annotations[0].text": readout},
            ],
        }
        for step, (label, readout) in enumerate(zip(labels, readouts))
    ]
    figure.add_annotation(
        text=readouts[0],
        xref="paper",
        yref="paper",
        x=0.5,
        y=1.1,
        xanchor="center",
        yanchor="bottom",
        showarrow=False,
        font={"size": PAGE_READOUT_SIZE, "color": INK},
    )
    name_panel(figure, "a", "Low end, hi-gain MCA", figure.layout.xaxis.domain[0], 1)
    name_panel(figure, "b", "Alpha peak, lo-gain MCA", figure.layout.xaxis2.domain[0], 1)
    figure.update_layout(
        margin={"t": 150},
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
                    "font": {"size": PAGE_READOUT_SIZE, "color": INK},
                },
                "pad": {"t": 60},
                "font": {"color": QUIET_INK},
                "bgcolor": GRID,
                "activebgcolor": INK,
                "bordercolor": AXIS,
                "tickcolor": AXIS,
                "ticklen": 6,
                "minorticklen": 0,
            }
        ],
    )
    figure.update_xaxes(title_text="lineal energy y [keV/µm]")
    figure.update_xaxes(range=LOW_END_RANGE, row=1, col=1)
    figure.update_xaxes(range=PEAK_RANGE, row=1, col=2)
    figure.update_yaxes(
        range=[0, highest_count(spectra, LOW_END_RANGE)], title_text="counts per channel of 0.1 keV/µm", row=1, col=1
    )
    figure.update_yaxes(range=[0, peak_top], title_text="counts per channel of 1.5 keV/µm", row=1, col=2)
    title = f"{name}: the alpha peak moves {peak_slope(spectra):.3f} keV/µm per {spectra.unit}"
    sentence = (
        "Calibration spectra in two panels, the low end and the alpha peak. The slider picks the spectrum "
        f"of one {QUANTITY[spectra.unit]} setting; the grey line is the reference spectrum."
    )
    write_page(figure, path, title, sentence, name)


def main():
    """Read the command line and write the figure of one helper file."""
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
