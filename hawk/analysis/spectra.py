"""Read the spectra of the alpha source and find how far its peak moves per unit of voltage or temperature."""

import re
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.optimize import curve_fit

PEAK_SEARCH_FROM = 60.0
PEAK_HALF_WINDOW = 20
START_WIDTH = 15.0


class Spectra(NamedTuple):
    """Spectra of the alpha source, one column of counts for each setting (voltage or temperature)."""

    unit: str
    settings: np.ndarray
    lineal_energy: np.ndarray
    counts: np.ndarray


def read_spectra(path):
    """Read a spectra file: a header with the settings, then one row per channel."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    columns = [re.fullmatch(r"([\d.]+)\s*(.+)", name).groups() for name in lines[0].split("\t")[1:]]
    table = np.array([line.split("\t") for line in lines[1:]], dtype=float)
    settings = np.array([value for value, _ in columns], dtype=float)
    return Spectra(columns[0][1], settings, table[:, 0], table[:, 1:])


def bell(lineal_energy, height, centre, width):
    """Gaussian bell curve, used to fit a peak."""
    return height * np.exp(-0.5 * ((lineal_energy - centre) / width) ** 2)


def peak_centre(lineal_energy, counts):
    """Return the centre of the highest peak above PEAK_SEARCH_FROM, found with a bell fit."""
    # Look only at channels above PEAK_SEARCH_FROM, to skip the noise at low energy.
    above = np.flatnonzero(lineal_energy > PEAK_SEARCH_FROM)
    top = above[np.argmax(counts[above])]
    window = slice(top - PEAK_HALF_WINDOW, top + PEAK_HALF_WINDOW + 1)
    start = (counts[top], lineal_energy[top], START_WIDTH)
    # Fit the bell only in a small window around the top.
    (_, centre, _), _ = curve_fit(bell, lineal_energy[window], counts[window], p0=start)
    return centre


def peak_centres(spectra):
    """Return the peak centre of each spectrum."""
    return np.array([peak_centre(spectra.lineal_energy, counts) for counts in spectra.counts.T])


def peak_slope(spectra):
    """Return the slope of a straight line fitted to peak centre against setting."""
    slope, _ = np.polyfit(spectra.settings, peak_centres(spectra), 1)
    return float(slope)


def peak_shift_per_unit(path):
    """Return how far the peak moves for one unit of the setting in the file."""
    return peak_slope(read_spectra(path))
