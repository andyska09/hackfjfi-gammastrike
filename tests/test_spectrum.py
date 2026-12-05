import pathlib

import numpy as np
import pytest

from hawk.analysis.spectrum import merge, read_accumulated
from hawk.formats.table import lo_gain_width

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "4_dos_programs"
LO_GAIN_CHANNELS = 1024


@pytest.mark.parametrize("stem", ("E1906211", "E0001011", "D2103241"))
def test_merged_spectrum_covers_0_to_the_top_of_the_lo_gain_with_no_gap_and_no_overlap_between_its_channels(stem):
    width_of_the_lo_gain = lo_gain_width(RESULTS / f"{stem}.hw2")
    accumulated = read_accumulated(RESULTS / f"{stem}.sp2", width_of_the_lo_gain)
    merged = merge(accumulated.hi_gain, accumulated.lo_gain)
    assert np.allclose(merged.lower_edge[0], 0)
    assert np.allclose(merged.lower_edge[1:], merged.lower_edge[:-1] + merged.width[:-1])
    assert np.allclose(merged.lower_edge[-1] + merged.width[-1], LO_GAIN_CHANNELS * width_of_the_lo_gain)
