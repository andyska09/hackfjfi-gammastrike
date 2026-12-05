import pathlib

import numpy as np
import pytest

from hawk.formats.table import data_rows, record

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "4_dos_programs"
DEAD_TIME = 64.0002e-6
SECONDS_PER_ROW = 60
HALF_STEP_OF_THE_FIFTH_DECIMAL = 0.5e-5


@pytest.mark.parametrize("stem", ("E1906211", "E0001011"))
def test_written_dead_time_factor_of_each_data_row_is_the_non_paralysable_law_within_the_rounding_of_5_decimals(stem):
    records = [record(row) for row in data_rows(RESULTS / f"{stem}.hw2")]
    counts = np.array([row.total_counts for row in records])
    written = np.array([row.dead_time_correction for row in records])
    law = 1 / (1 - counts * DEAD_TIME / SECONDS_PER_ROW)
    assert np.all(np.abs(written - law) <= HALF_STEP_OF_THE_FIFTH_DECIMAL)
