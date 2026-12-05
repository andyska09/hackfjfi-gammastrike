import re
from pathlib import Path
from typing import NamedTuple

import numpy as np
from scipy.optimize import curve_fit

PEAK_SEARCH_FROM = 60.0
PEAK_HALF_WINDOW = 20
START_WIDTH = 15.0


class Spectra(NamedTuple):
    unit: str
    settings: np.ndarray
    lineal_energy: np.ndarray
    counts: np.ndarray


def read_spectra(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    columns = [re.fullmatch(r"([\d.]+)\s*(.+)", name).groups() for name in lines[0].split("\t")[1:]]
    table = np.array([line.split("\t") for line in lines[1:]], dtype=float)
    settings = np.array([value for value, _ in columns], dtype=float)
    return Spectra(columns[0][1], settings, table[:, 0], table[:, 1:])


def bell(lineal_energy, height, centre, width):
    return height * np.exp(-0.5 * ((lineal_energy - centre) / width) ** 2)


def peak_centre(lineal_energy, counts):
    above = np.flatnonzero(lineal_energy > PEAK_SEARCH_FROM)
    top = above[np.argmax(counts[above])]
    window = slice(top - PEAK_HALF_WINDOW, top + PEAK_HALF_WINDOW + 1)
    start = (counts[top], lineal_energy[top], START_WIDTH)
    (_, centre, _), _ = curve_fit(bell, lineal_energy[window], counts[window], p0=start)
    return centre


def peak_centres(spectra):
    return np.array([peak_centre(spectra.lineal_energy, counts) for counts in spectra.counts.T])


def peak_slope(spectra):
    slope, _ = np.polyfit(spectra.settings, peak_centres(spectra), 1)
    return float(slope)


def peak_shift_per_unit(path):
    return peak_slope(read_spectra(path))
