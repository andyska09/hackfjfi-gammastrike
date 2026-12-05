import pathlib

import numpy as np

from hawk.analysis.spectra import peak_centre, peak_centres, peak_shift_per_unit, read_spectra

ROOT = pathlib.Path(__file__).resolve().parents[1]
VOLTAGE = ROOT / "assignments" / "2" / "spectra_voltage_dependence.dat"
TEMPERATURE = ROOT / "assignments" / "2" / "spectra_tem_dependence.dat"


def test_alpha_peak_moves_a_tenth_of_a_kev_per_um_per_volt():
    assert abs(peak_shift_per_unit(VOLTAGE) - 0.100) <= 0.001


def test_alpha_peak_moves_three_hundredths_of_a_kev_per_um_down_per_degree():
    assert abs(peak_shift_per_unit(TEMPERATURE) - -0.030) <= 0.001


def test_alpha_peak_at_760_volts_sits_at_the_129_kev_per_um_the_task_demands():
    spectra = read_spectra(VOLTAGE)
    column = np.flatnonzero(spectra.settings == 760)[0]
    assert abs(peak_centre(spectra.lineal_energy, spectra.counts[:, column]) - 129.0) <= 0.05


def test_every_voltage_peak_lies_on_one_straight_line():
    spectra = read_spectra(VOLTAGE)
    centres = peak_centres(spectra)
    line = np.polyval(np.polyfit(spectra.settings, centres, 1), spectra.settings)
    assert np.all(np.abs(centres - line) <= 0.02)
