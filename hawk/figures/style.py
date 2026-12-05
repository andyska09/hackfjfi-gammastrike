"""Shared colours, fonts and page layout of all figures and HTML pages."""

import html
import textwrap
from pathlib import Path

import matplotlib.dates as mdates
import numpy as np
import plotly.graph_objects as go
import seaborn as sns
from matplotlib.colors import LinearSegmentedColormap, to_rgb
from matplotlib.figure import Figure

INK, QUIET_INK, MUTED = "#111111", "#444444", "#6E6E6E"
AXIS, GRID, FILL, PAPER = "#BDBDBD", "#E6E6E6", "#F2F2F2", "#FFFFFF"
OCEAN, LAND, COAST = PAPER, FILL, AXIS

DOSE_COLOR, DOSE_EQUIVALENT_COLOR, EVENT_COLOR = "#0072B2", "#D55E00", "#009E73"
VOLTAGE_COLOR, TEMPERATURE_COLOR = "#CC79A7", "#E69F00"
FIRST_DETECTOR_COLOR, SECOND_DETECTOR_COLOR, DISAGREEMENT_COLOR = "#56B4E9", "#000000", "#F0E442"
RAW_COLOR = "#7F7F7F"
OKABE_ITO = [
    DOSE_COLOR,
    DOSE_EQUIVALENT_COLOR,
    EVENT_COLOR,
    VOLTAGE_COLOR,
    TEMPERATURE_COLOR,
    FIRST_DETECTOR_COLOR,
    DISAGREEMENT_COLOR,
    SECOND_DETECTOR_COLOR,
]
DOSE_RAMP = ["#A6CDE6", DOSE_COLOR, "#003A5C"]
DOSE_COLORMAP = LinearSegmentedColormap.from_list("dose", DOSE_RAMP)
DOSE_COLORSCALE = [[step / (len(DOSE_RAMP) - 1), color] for step, color in enumerate(DOSE_RAMP)]

FONTS = ["Arial", "Helvetica", "Liberation Sans", "Nimbus Sans", "DejaVu Sans"]
FONTS_OF_A_PAGE = "Arial, Helvetica, 'Liberation Sans', 'Nimbus Sans', sans-serif"
TITLE_SIZE, PANEL_TITLE_SIZE, TEXT_SIZE, SMALL_SIZE, NOTE_SIZE = 12, 10, 9, 8, 7
PAGE_TEXT_SIZE, PAGE_READOUT_SIZE = 14, 17
MARGIN, TITLE_ROOM, LINE_ROOM, GAP, NOTE_ROOM = 0.12, 0.42, 0.17, 0.1, 0.28
CHARACTERS_PER_INCH = 16

sns.set_theme(
    context="paper",
    style="ticks",
    palette=OKABE_ITO,
    font="sans-serif",
    rc={
        "font.sans-serif": FONTS,
        "font.size": TEXT_SIZE,
        "axes.labelsize": TEXT_SIZE,
        "axes.titlesize": PANEL_TITLE_SIZE,
        "legend.fontsize": SMALL_SIZE,
        "legend.title_fontsize": PANEL_TITLE_SIZE,
        "xtick.labelsize": SMALL_SIZE,
        "ytick.labelsize": SMALL_SIZE,
        "text.color": INK,
        "axes.edgecolor": AXIS,
        "axes.labelcolor": QUIET_INK,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "axes.grid.axis": "y",
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "xtick.color": QUIET_INK,
        "ytick.color": QUIET_INK,
        "legend.frameon": False,
        "figure.facecolor": PAPER,
        "savefig.dpi": 200,
    },
)


def tint(color, share):
    """Mix a colour with white; share 1 keeps the colour, 0 gives white."""
    return share * np.array(to_rgb(color)) + 1 - share


FAULTS = {
    "dose_event": ("dose event", {"facecolor": tint(EVENT_COLOR, 0.18)}),
    "voltage": ("voltage fault", {"facecolor": tint(VOLTAGE_COLOR, 0.25)}),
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
HALO = {"facecolor": PAPER, "edgecolor": "none", "alpha": 0.75, "pad": 1}


def frame(width, height, title, sentence, source):
    """Make an empty figure with a title, a wrapped sentence and a source note around the plot area."""
    # Wrap the sentence to the figure width
    lines = textwrap.wrap(sentence, round(CHARACTERS_PER_INCH * width))
    total = height + TITLE_ROOM + LINE_ROOM * len(lines) + GAP + NOTE_ROOM
    figure = Figure(figsize=(width, total), layout="constrained")
    # Keep the plot area at the requested height, with room for the notes
    figure.get_layout_engine().set(rect=(0, NOTE_ROOM / total, 1, height / total))
    left = MARGIN / width
    figure.text(left, 1 - MARGIN / total, title, size=TITLE_SIZE, weight="bold", va="top")
    figure.text(left, 1 - TITLE_ROOM / total, "\n".join(lines), color=QUIET_INK, va="top")
    figure.text(left, MARGIN / total, f"source: {source}", color=MUTED, size=NOTE_SIZE, va="bottom")
    return figure


def panel(axes, letter, title, handles=None, ncols=3):
    """Name a panel by a lettered title placed above it, built from its legend."""
    if handles is None:
        handles = axes.get_legend_handles_labels()[0]
    return axes.legend(
        handles=handles,
        title=f"({letter}) {title}",
        title_fontproperties={"weight": "bold", "size": PANEL_TITLE_SIZE},
        alignment="left",
        loc="lower left",
        bbox_to_anchor=(0, 1),
        borderaxespad=0.3,
        borderpad=0,
        ncols=ncols,
    )


def time_axis(axes, label):
    """Format the x axis as dates."""
    locator = mdates.AutoDateLocator()
    axes.xaxis.set_major_locator(locator)
    axes.xaxis.set_major_formatter(mdates.ConciseDateFormatter(locator))
    axes.set_xlabel(label)


def save(figure, path):
    """Save the figure to the path."""
    figure.savefig(path)


AXIS_OF_A_PAGE = {
    "gridcolor": GRID,
    "linecolor": AXIS,
    "tickcolor": AXIS,
    "ticks": "outside",
    "showline": True,
    "zeroline": False,
    "title": {"font": {"color": QUIET_INK}},
    "tickfont": {"color": QUIET_INK},
}
TEMPLATE = go.layout.Template(
    layout={
        "font": {"family": FONTS_OF_A_PAGE, "color": INK, "size": PAGE_TEXT_SIZE},
        "paper_bgcolor": PAPER,
        "plot_bgcolor": PAPER,
        "colorway": OKABE_ITO,
        "xaxis": {**AXIS_OF_A_PAGE, "showgrid": False},
        "yaxis": AXIS_OF_A_PAGE,
        "legend": {"orientation": "h", "yref": "container", "y": 1, "yanchor": "top", "x": 0, "xanchor": "left"},
        "margin": {"l": 70, "r": 30, "t": 70, "b": 50},
        "hoverlabel": {"font": {"family": FONTS_OF_A_PAGE}},
    }
)
CSS = f"""
html, body {{ height: 100%; margin: 0; }}
body {{ box-sizing: border-box; padding: 16px 24px 10px; display: flex; flex-direction: column;
  background: {PAPER}; color: {INK}; font-family: {FONTS_OF_A_PAGE}; }}
h1 {{ font-size: 20px; margin: 0 0 4px; }}
p.sentence {{ color: {QUIET_INK}; font-size: 15px; margin: 0 0 8px; max-width: 160ch; }}
p.note {{ color: {MUTED}; font-size: 12px; margin: 6px 0 0; }}
nav {{ display: flex; gap: 20px; border-bottom: 1px solid {AXIS}; margin: 0 0 8px; }}
nav button {{ font: inherit; color: {QUIET_INK}; background: none; border: 0; border-bottom: 2px solid transparent;
  padding: 4px 0; cursor: pointer; }}
nav button.shown {{ color: {INK}; font-weight: bold; border-bottom-color: {INK}; }}
section {{ flex: 1; min-height: 0; display: flex; flex-direction: column; }}
section[hidden] {{ display: none; }}
div.plot {{ flex: 1; min-height: 0; }}
div.plot > div {{ height: 100%; }}
"""
PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<title>{title}</title>
<style>{css}</style>
</head>
<body>
<h1>{title}</h1>
<p class="sentence">{sentence}</p>
{body}
<p class="note">source: {source}</p>
</body>
</html>
"""


def name_panel(figure, letter, title, left, top):
    """Add a bold lettered title above a panel of a Plotly figure."""
    figure.add_annotation(
        text=f"<b>({letter}) {title}</b>",
        x=left,
        y=top,
        xref="paper",
        yref="paper",
        xanchor="left",
        yanchor="bottom",
        showarrow=False,
    )


def plot_div(figure, name, with_plotly=True):
    """Return the HTML div of a Plotly figure in the common style."""
    figure.update_layout(template=TEMPLATE)
    # Plotly fills the page, and ships its script only once
    plot = figure.to_html(
        full_html=False, include_plotlyjs=with_plotly, div_id=name, default_height="100%", config={"responsive": True}
    )
    return f'<div class="plot">{plot}</div>'


def page(title, sentence, source, body):
    """Return the whole HTML page with the title, sentence, source and body."""
    texts = {"title": title, "sentence": sentence, "source": source}
    return PAGE.format(css=CSS, body=body, **{name: html.escape(text) for name, text in texts.items()})


def write_page(figure, path, title, sentence, source):
    """Write a Plotly figure as a full HTML page."""
    body = plot_div(figure, Path(path).stem)
    Path(path).write_text(page(title, sentence, source, body), encoding="utf-8")
