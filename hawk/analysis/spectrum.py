"""Read the spectrum that SPECT2.EXE printed and merge hi-gain and lo-gain into one spectrum."""

from pathlib import Path
from typing import NamedTuple

import numpy as np

HI_GAIN_WIDTH = 0.1
HIGHEST_JOIN = 22.5

SPECTRUM_HEADER = "# lower_edge [keV/um], width [keV/um], counts"


class Spectrum(NamedTuple):
    """A spectrum: the lower edge and width of each channel, and its counts."""

    lower_edge: np.ndarray
    width: np.ndarray
    counts: np.ndarray


class Accumulated(NamedTuple):
    """An accumulated spectrum: the number of minutes and the hi-gain and lo-gain spectra."""

    minutes: int
    hi_gain: Spectrum
    lo_gain: Spectrum


def spectrum(counts, width):
    """Make a Spectrum from counts, with channels of equal width."""
    return Spectrum(np.arange(len(counts)) * width, np.full(len(counts), width), np.array(counts))


def read_accumulated(path, width_of_the_lo_gain):
    """Read the table that SPECT2.EXE printed and return an Accumulated."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    minutes = [int(line.split()[1]) for line in lines if line.startswith("Accumulated")]
    if not minutes:
        raise SystemExit(f"SPECT2.EXE printed no spectrum: see {path}")
    # Table lines hold lo-gain on the left of the `|` and hi-gain on the right.
    channels = [line.split("|") for line in lines if line.lstrip()[:1].isdigit() and " to " in line]
    lo_gain = [int(sides[0].split()[-1]) for sides in channels]
    hi_gain = [int(sides[1].split()[-1]) for sides in channels if len(sides) == 2]
    return Accumulated(minutes[0], spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))


def join(lo_gain):
    """Return the energy where hi-gain stops and lo-gain starts, rounded down to a lo-gain channel edge."""
    return HIGHEST_JOIN // lo_gain.width[0] * lo_gain.width[0]


def merge(hi_gain, lo_gain):
    """Merge the two spectra: fine channels below the join, coarse channels above it."""
    fine, coarse = round(join(lo_gain) / HI_GAIN_WIDTH), round(join(lo_gain) / lo_gain.width[0])
    return Spectrum(*(np.concatenate([below[:fine], above[coarse:]]) for below, above in zip(hi_gain, lo_gain)))


def spectrum_lines(merged):
    """Return the lines of a spectrum file: edge, width and counts."""
    return [f"{edge:.1f}, {width:.1f}, {count}" for edge, width, count in zip(*merged)]
