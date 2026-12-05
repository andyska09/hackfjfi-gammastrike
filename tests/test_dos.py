import pathlib

import numpy as np
import pytest

from hawk.analysis.spectrum import HI_GAIN_WIDTH, merge, read_accumulated, spectrum
from hawk.formats.table import data_rows, lo_gain_width, record

RESULTS = pathlib.Path(__file__).resolve().parents[1] / "results" / "4_dos_programs"
ASSIGNMENT = pathlib.Path(__file__).resolve().parents[1] / "assignments" / "2"
TABLE, SPECTRA = RESULTS / "E1906211.hw2", RESULTS / "E1906211.sp2"
GAMMA_CUTOFF = 10.0
TOTAL_LIMIT = 0.002


def sorted_by_both_mcas(lineal_energies, width_of_the_lo_gain):
    hi_gain, lo_gain = np.zeros(256, dtype=int), np.zeros(1024, dtype=int)
    for lineal_energy in lineal_energies:
        hi_gain[min(int(lineal_energy / HI_GAIN_WIDTH), 255)] += 1
        lo_gain[int(lineal_energy / width_of_the_lo_gain)] += 1
    return spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain)


def merged_spectrum_of_the_file():
    accumulated = read_accumulated(SPECTRA, lo_gain_width(TABLE))
    return merge(accumulated.hi_gain, accumulated.lo_gain)


def counts_of_the_table(quantity):
    return sum(getattr(record(row), quantity) for row in data_rows(TABLE))


@pytest.mark.parametrize(
    "width_of_the_lo_gain, events",
    (
        (1.5, [0.05, 9.95, 22.45, 22.55, 24.05, 25.55, 129.0, 1535.0]),
        (1.0, [0.05, 9.95, 21.95, 22.05, 24.05, 25.55, 129.0, 1023.5]),
    ),
)
def test_merged_spectrum_holds_each_event_once_in_the_channel_of_its_lineal_energy(width_of_the_lo_gain, events):
    merged = merge(*sorted_by_both_mcas(events, width_of_the_lo_gain))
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


def test_the_message_for_a_missing_dosbox_names_the_install_on_every_system():
    from hawk.dos import NO_DOSBOX

    assert "brew" in NO_DOSBOX and "apt" in NO_DOSBOX and "winget" in NO_DOSBOX


def test_the_spectra_before_and_after_the_hv_fault_hold_the_total_counts_within_two_thousandths_and_split_at_12_26():
    from hawk.dos import spectra_before_and_after_the_hv_fault

    records = [record(row) for row in data_rows(TABLE)]
    before, after = spectra_before_and_after_the_hv_fault(ASSIGNMENT / "E1906211.222", records, -722, 1.5)
    assert (before.minutes, after.minutes) == (2, 6)
    events = before.merged.counts.sum() + after.merged.counts.sum()
    assert abs(events / counts_of_the_table("total_counts") - 1) <= TOTAL_LIMIT


def test_the_dose_distribution_on_logarithmic_bins_has_area_one_and_no_spike_at_its_end():
    from hawk.figures.dos_plots import dose_distribution_on_log_bins

    edges, share = dose_distribution_on_log_bins(merged_spectrum_of_the_file())
    assert np.sum(share * np.diff(np.log(edges))) == pytest.approx(1.0, rel=1e-5)
    assert share[edges[1:] > 1000].max() < 0.05
