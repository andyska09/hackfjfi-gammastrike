import pathlib

import numpy as np
import pytest

from hawk.analysis.decoder import HIGH_LET_BORDER, dose, process
from hawk.analysis.spectrum import HI_GAIN_WIDTH, merge, spectrum
from hawk.formats.binary import SPECTRUM, read, records, unpack
from hawk.formats.hwk2dat import table
from hawk.formats.spect2 import LINES, TABLE, WHOLE_FILE, spectra
from hawk.formats.table import data_rows, record

ROOT = pathlib.Path(__file__).resolve().parents[1]
ASSIGNMENT = ROOT / "assignments" / "2"
DOS_OUTPUTS = ROOT / "results" / "4_dos_programs"
OTHER_DOS_OUTPUTS = ROOT / "tests" / "reference"
LAB_FILE, FLIGHT_FILE, OLD_FILE = "E1906211.222", "E0001011.200", "D2103241.243"
WHOLE_DAY = ("21JUN19", "00:00", "21JUN19", "23:59")
FOUR_MINUTES = ("21JUN19", "12:25", "21JUN19", "12:28")
CUMULATIVE_DOSE_OF_THE_DECODER, CUMULATIVE_DOSE_OF_THE_DOS_PROGRAMS = 3, 1
MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE = 1.30557e-5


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
