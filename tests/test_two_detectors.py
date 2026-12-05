import numpy as np
import pytest

from hawk.figures.two_detectors import Detector, high_let_gap


def made_up_detector(doses, squared_errors, bursts):
    values = np.zeros((len(doses), 9))
    values[:, 4] = np.cumsum(doses)
    values[:, 5] = np.sqrt(np.cumsum(squared_errors))
    values[:, 8] = bursts
    return Detector("made up", np.arange(len(doses)), values, None)


def test_high_let_gap_drops_a_burst_row_with_its_partner_and_the_rows_without_a_partner():
    first = made_up_detector([1, 2, 100, 3, 4], [1, 4, 100, 9, 16], [0, 0, 1, 0, 0])
    second = made_up_detector([3, 50, 4, 5], [9, 1, 16, 25], [0, 0, 0, 0])
    doses, errors, percent, sigmas = high_let_gap(first, second, row_shift=1)
    assert doses == pytest.approx([2 + 3 + 4, 3 + 4 + 5])
    assert errors == pytest.approx(np.sqrt([4 + 9 + 16, 9 + 16 + 25]))
    assert percent == pytest.approx(100 * 3 / 9)
    assert sigmas == pytest.approx(3 / np.sqrt(29 + 50))
