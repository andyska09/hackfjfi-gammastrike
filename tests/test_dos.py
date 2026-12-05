import pathlib

import numpy as np

from hawk.dos import HI_GAIN_WIDTH, LO_GAIN_WIDTH, merge, read_accumulated, spectrum
from hawk.table import data_rows, record

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "4_dos_programs"
TABLE, SPECTRA = RESULTS / "E1906211.hw2", RESULTS / "E1906211.sp2"
GAMMA_CUTOFF = 10.0
TOTAL_LIMIT = 0.002


def sorted_by_both_mcas(lineal_energies):
    hi_gain, lo_gain = np.zeros(256, dtype=int), np.zeros(1024, dtype=int)
    for lineal_energy in lineal_energies:
        hi_gain[min(int(lineal_energy / HI_GAIN_WIDTH), 255)] += 1
        lo_gain[int(lineal_energy / LO_GAIN_WIDTH)] += 1
    return spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, LO_GAIN_WIDTH)


def merged_spectrum_of_the_file():
    accumulated = read_accumulated(SPECTRA)
    return merge(accumulated.hi_gain, accumulated.lo_gain)


def counts_of_the_table(quantity):
    return sum(getattr(record(row), quantity) for row in data_rows(TABLE))


def test_merged_spectrum_holds_each_event_once_in_the_channel_of_its_lineal_energy():
    events = [0.05, 9.95, 22.45, 22.55, 24.05, 25.55, 129.0, 1535.0]
    merged = merge(*sorted_by_both_mcas(events))
    assert merged.counts.sum() == len(events)
    for lineal_energy in events:
        channel = np.flatnonzero(merged.lower_edge <= lineal_energy)[-1]
        assert merged.counts[channel] == 1
        assert lineal_energy < merged.lower_edge[channel] + merged.width[channel]


def test_merged_spectrum_holds_the_total_counts_of_the_table_within_two_thousandths():
    events = merged_spectrum_of_the_file().counts.sum()
    assert abs(events / counts_of_the_table("total_counts") - 1) <= TOTAL_LIMIT


def test_merged_spectrum_below_the_gamma_cutoff_holds_the_gamma_counts_of_the_table():
    merged = merged_spectrum_of_the_file()
    below_cutoff = merged.lower_edge < GAMMA_CUTOFF - HI_GAIN_WIDTH / 2
    assert merged.counts[below_cutoff].sum() == counts_of_the_table("gamma_counts")
