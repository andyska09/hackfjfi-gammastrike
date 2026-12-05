import pathlib
from types import SimpleNamespace

import numpy as np
import pytest

from hawk.figures.comparison import flight_dose, read_table

CORRECTIONS = pathlib.Path(__file__).resolve().parents[1] / "results" / "3_corrections"


def test_flight_dose_sums_the_minute_doses_of_the_rates():
    table = SimpleNamespace(dose_rate=np.array([60.0, 120.0, 180.0]), dose_equivalent_rate=np.array([30.0, 0.0, 30.0]))
    assert flight_dose(table) == pytest.approx((6.0, 1.0))


def test_the_correction_raises_the_dose_equivalent_of_the_flight():
    uncorrected = read_table(CORRECTIONS / "task1_full.dat")
    corrected = read_table(CORRECTIONS / "task1_full_corrected.dat")
    assert flight_dose(corrected)[1] > flight_dose(uncorrected)[1]
