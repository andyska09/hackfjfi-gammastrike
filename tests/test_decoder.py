import math
import pathlib

import numpy as np
import pytest

from hawk.analysis.decoder import (
    HIGH_LET_BORDER,
    bursts,
    dose,
    merged_spectra_of_the_minutes,
    process,
    squared_counting_error,
    written_over_the_spectra,
)
from hawk.analysis.spectrum import HI_GAIN_WIDTH, merge, spectrum
from hawk.formats.binary import SPECTRUM, read, records, unpack
from hawk.formats.hwk2dat import table
from hawk.formats.spect2 import LINES, TABLE, WHOLE_FILE, spectra
from hawk.formats.table import (
    DOSE,
    DOSE_UNIT,
    GAMMA_DOSE,
    GAMMA_DOSE_UNIT,
    MICROGRAY,
    data_rows,
    in_unit,
    lo_gain_width,
    record,
    without_empty_fields_from_the_dose_on,
)

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSIGNMENT = ROOT / "assignments" / "2"
DOS_OUTPUTS = ROOT / "results" / "4_dos_programs"
OTHER_DOS_OUTPUTS = ROOT / "tests" / "reference"
LAB_FILE, FLIGHT_FILE, OLD_FILE = "E1906211.222", "E0001011.200", "D2103241.243"
WHOLE_DAY = ("21JUN19", "00:00", "21JUN19", "23:59")
FOUR_MINUTES = ("21JUN19", "12:25", "21JUN19", "12:28")
CUMULATIVE_DOSE_OF_THE_DECODER, CUMULATIVE_DOSE_OF_THE_DOS_PROGRAMS = 3, 1
MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE = 1.30557e-5
MICROGRAY_OF_THE_DETECTOR_PER_COUNT_AND_KEV_PER_MICROMETRE = 1.32048e-5
FIRST_HI_GAIN_CHANNEL_ABOVE_THE_GAMMA_CUTOFF = 100
LAST_HI_GAIN_CHANNEL_OF_THE_DETECTOR = {1.5: 240, 1.0: 200}
BURSTS = (
    ("E0001011.hw2", [1, 46, 341, 342, 343, 344, 345, 346, 378, 379, 388]),
    ("D2103241.hw2", [344, 345]),
    ("E1906211.hw2", []),
)


def middles(counts, width):
    channels = spectrum(counts, width)
    return channels.lower_edge + channels.width / 2


def lineal_energy_above_the_gamma_cutoff_as_the_detector_sums_it(hi_gain, lo_gain, width_of_the_lo_gain):
    last = LAST_HI_GAIN_CHANNEL_OF_THE_DETECTOR[width_of_the_lo_gain]
    from_the_hi_gain = slice(FIRST_HI_GAIN_CHANNEL_ABOVE_THE_GAMMA_CUTOFF, last + 1)
    events_of_the_lo_gain = np.repeat(middles(lo_gain, width_of_the_lo_gain), lo_gain)
    highest = events_of_the_lo_gain[len(events_of_the_lo_gain) - hi_gain[last + 1 :].sum() :]
    return np.sum(hi_gain[from_the_hi_gain] * middles(hi_gain, HI_GAIN_WIDTH)[from_the_hi_gain]) + highest.sum()


def half_a_step_of_the_written_number(row, value, unit):
    decimals = len(row[value].partition(".")[2])
    return 0.5 * 10**-decimals * MICROGRAY[row[unit]]


@pytest.mark.parametrize("name", (LAB_FILE, FLIGHT_FILE, OLD_FILE))
def test_table_and_spectra_equal_the_text_of_the_dos_programs_byte_for_byte(name):
    records = read(ASSIGNMENT / name)
    stem = name.split(".", maxsplit=1)[0]
    assert table(records, name.encode()) == (DOS_OUTPUTS / f"{stem}.hw2").read_bytes()
    assert spectra(records, name, TABLE, *WHOLE_FILE.upper().split()) == (DOS_OUTPUTS / f"{stem}.sp2").read_bytes()


@pytest.mark.parametrize(
    "reference, layout, window",
    (
        ("lines_of_the_whole_file.sp2", LINES, WHOLE_DAY),
        ("table_of_four_minutes.sp2", TABLE, FOUR_MINUTES),
        ("lines_of_four_minutes.sp2", LINES, FOUR_MINUTES),
    ),
)
def test_spectra_as_lines_and_of_a_part_of_the_file_equal_the_text_of_spect2(reference, layout, window):
    ours = spectra(read(ASSIGNMENT / LAB_FILE), LAB_FILE, layout, *window)
    assert ours == (OTHER_DOS_OUTPUTS / reference).read_bytes()


def test_decoder_and_dos_programs_give_the_same_merged_spectrum_and_cumulative_dose(tmp_path):
    process(ASSIGNMENT / LAB_FILE, tmp_path)
    ours, theirs = tmp_path / "E1906211_spectrum.dat", DOS_OUTPUTS / "E1906211_spectrum.dat"
    assert ours.read_text(encoding="utf-8") == theirs.read_text(encoding="utf-8")
    ours = np.loadtxt(tmp_path / "E1906211_dose.dat", delimiter=",", usecols=CUMULATIVE_DOSE_OF_THE_DECODER)
    theirs = np.loadtxt(DOS_OUTPUTS / "E1906211_dose.dat", delimiter=",", usecols=CUMULATIVE_DOSE_OF_THE_DOS_PROGRAMS)
    assert np.array_equal(ours, theirs)


def test_both_spectra_of_each_minute_of_the_old_file_hold_the_total_counts_that_the_detector_wrote():
    written = [record(row).total_counts for row in data_rows(DOS_OUTPUTS / "D2103241.hw2")]
    unpacked = [
        unpack(spectrum_record) for spectrum_record in read(ASSIGNMENT / OLD_FILE) if spectrum_record[0] == SPECTRUM
    ]
    assert [hi_gain.sum() for hi_gain, _ in unpacked] == written
    assert [lo_gain.sum() for _, lo_gain in unpacked] == written


@pytest.mark.parametrize(
    "width_of_the_lo_gain, below_the_border, above_the_border",
    ((1.5, 16, {17: 26.25, 100: 150.75}), (1.0, 25, {26: 26.5, 150: 150.5})),
)
def test_high_let_dose_counts_the_channels_with_their_middle_above_the_border(
    width_of_the_lo_gain, below_the_border, above_the_border
):
    hi_gain, lo_gain = np.zeros(256, dtype=int), np.zeros(1024, dtype=int)
    hi_gain[5] = 1
    lo_gain[[below_the_border, *above_the_border]] = 1
    merged = merge(spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))
    by_hand = MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE * sum(above_the_border.values())
    assert dose(merged, above=HIGH_LET_BORDER) == pytest.approx(by_hand, rel=1e-5)


@pytest.mark.parametrize("text_table, marked", BURSTS)
def test_a_burst_is_a_data_row_with_more_than_three_times_the_counts_of_the_quiet_data_row_next_to_it(
    text_table, marked
):
    counts = np.array([record(row).total_counts for row in data_rows(DOS_OUTPUTS / text_table)])
    assert np.flatnonzero(bursts(counts)).tolist() == marked


def test_counting_error_of_a_dose_is_the_root_of_the_sum_of_the_squared_doses_of_its_events():
    hi_gain, lo_gain = np.zeros(256, dtype=int), np.zeros(1024, dtype=int)
    lo_gain[[16, 17, 100]] = 1, 1, 4
    merged = merge(spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, 1.5))
    by_hand = MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE * math.sqrt(26.25**2 + 4 * 150.75**2)
    assert math.sqrt(squared_counting_error(merged, above=HIGH_LET_BORDER)) == pytest.approx(by_hand, rel=1e-5)


@pytest.mark.parametrize("name", (LAB_FILE, FLIGHT_FILE, OLD_FILE))
def test_dose_above_the_gamma_cutoff_that_the_detector_wrote_equals_its_dose_per_event_times_our_lineal_energies(name):
    text_table = DOS_OUTPUTS / f"{name.split('.', maxsplit=1)[0]}.hw2"
    width = lo_gain_width(text_table)
    rows = [without_empty_fields_from_the_dose_on(row) for row in data_rows(text_table)]
    unpacked = [unpack(found) for found in read(ASSIGNMENT / name) if found[0] == SPECTRUM]
    for row, (hi_gain, lo_gain) in zip(rows, unpacked, strict=True):
        written = in_unit(row, DOSE, DOSE_UNIT, MICROGRAY) - in_unit(row, GAMMA_DOSE, GAMMA_DOSE_UNIT, MICROGRAY)
        room = half_a_step_of_the_written_number(row, DOSE, DOSE_UNIT) + half_a_step_of_the_written_number(
            row, GAMMA_DOSE, GAMMA_DOSE_UNIT
        )
        lineal_energy = lineal_energy_above_the_gamma_cutoff_as_the_detector_sums_it(hi_gain, lo_gain, width)
        from_the_events = MICROGRAY_OF_THE_DETECTOR_PER_COUNT_AND_KEV_PER_MICROMETRE * lineal_energy
        assert written == pytest.approx(from_the_events, abs=room)


def test_flight_detector_wrote_1_314_times_the_dose_of_the_spectra_below_the_gamma_cutoff_and_1_0045_times_above():
    text_table = DOS_OUTPUTS / "E0001011.hw2"
    rows = [record(row) for row in data_rows(text_table)]
    minutes = merged_spectra_of_the_minutes(read(ASSIGNMENT / FLIGHT_FILE), lo_gain_width(text_table))
    assert written_over_the_spectra(rows, minutes) == pytest.approx((1.314, 1.0045), abs=1e-3)


def test_a_changed_byte_breaks_the_checksum_of_its_record():
    data = bytearray((ASSIGNMENT / LAB_FILE).read_bytes())
    data[15000] ^= 0xFF
    with pytest.raises(SystemExit, match="checksum"):
        records(bytes(data))


def test_a_lost_record_breaks_the_sequence_of_the_records():
    data = (ASSIGNMENT / LAB_FILE).read_bytes()
    lost = records(data)
    with pytest.raises(SystemExit, match="sequence"):
        records(b"".join(lost[:40] + lost[41:]))
