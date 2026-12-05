import pathlib

import pytest

from hawk.formats.table import COLUMNS, convert, dat_line, data_rows, record

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"
EXAMPLE = ROOT / "assignments" / "2" / "example.dat"
HWK2DAT_TABLE = ROOT / "results" / "4_dos_programs" / "E1906211.hw2"
HIGH_VOLTAGE_UNIT, DOSE, DOSE_EQUIVALENT, Q = 4, 24, 28, 30


def row_at(time):
    return next(row for row in data_rows(TASK1) if row[0] == time)


def simple_line(time):
    return dat_line(record(row_at(time)))


def test_writes_the_header_of_example_dat_and_one_line_per_data_row(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    lines = (tmp_path / "task1.dat").read_text(encoding="utf-8").splitlines()
    assert lines[0] == EXAMPLE.read_text(encoding="utf-8").splitlines()[0]
    assert len(lines) == 1 + 660


def test_row_without_gps_fix_has_nan_position_and_keeps_its_dose():
    assert simple_line("3:00:11") == "2005-01-20T03:00:11, nan, nan, nan, 0.09234, 0.09888"


def test_west_longitude_is_negative():
    assert simple_line("3:13:20") == "2005-01-20T03:13:20, 51.102245, -6.183692, 839, 0.10392, 0.10740"


def test_microsievert_row_is_converted_by_its_own_unit():
    assert simple_line("7:02:28") == "2005-01-20T07:02:28, 69.245619, -42.191369, 10973, 2.89620, 61.98000"


def test_dose_equivalent_rate_over_dose_rate_is_the_q_that_the_detector_wrote():
    for row in data_rows(TASK1):
        dose_rate, dose_equivalent_rate = (float(value) for value in dat_line(record(row)).split(", ")[4:])
        dose, dose_equivalent, q = float(row[DOSE]), float(row[DOSE_EQUIVALENT]), float(row[Q])
        rounding = 0.005 + q * (0.0005 / dose + 0.0005 / dose_equivalent)
        assert abs(dose_equivalent_rate / dose_rate - q) <= rounding


def test_full_line_adds_the_other_values_of_the_detector():
    assert dat_line(record(row_at("7:02:28")), COLUMNS) == (
        "2005-01-20T07:02:28, 69.245619, -42.191369, 10973, 2.89620, 61.98000, "
        "-730, 1.1, 25, OkGPS, 804, 99, 0.16104, 21.41, 1.00006"
    )


def test_reads_a_table_as_hwk2dat_prints_it_and_leaves_out_its_unfinished_last_row():
    rows = data_rows(HWK2DAT_TABLE)
    assert len(rows) == 8
    assert dat_line(record(rows[0])) == "2019-06-21T12:23:51, nan, nan, nan, 4014.60000, 11862.00000"


def test_unknown_unit_stops_the_conversion():
    row = row_at("7:02:28")
    row[HIGH_VOLTAGE_UNIT] = "mV"
    with pytest.raises(ValueError, match="mV"):
        record(row)


def test_corrected_file_names_the_corrections_of_each_row_and_comes_with_the_list_of_sections(tmp_path):
    convert(TASK1, tmp_path / "task1.dat", full=True, peak_shifts=(0.1, -0.03))
    lines = (tmp_path / "task1.dat").read_text(encoding="utf-8").splitlines()
    corrections = {line.split(", ")[0][-8:]: line.split(", ")[-1] for line in lines}
    sections = (tmp_path / "task1_sections.dat").read_text(encoding="utf-8").splitlines()
    assert lines[0].endswith("dead_time_correction, correction")
    assert corrections["03:01:07"] == "none"
    assert corrections["07:03:28"] == "voltage_corrected+temperature_corrected"
    assert sections[0] == "# fault, first [UTC], last [UTC], rows, correction"
    assert "west_flag, 2005-01-20T03:13:20, 2005-01-20T03:47:02, 35, longitude_flipped" in sections


def test_the_time_is_utc_only_where_the_gps_time_equals_the_clock(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    convert(ROOT / "results" / "4_dos_programs" / "E0001011.hw2", tmp_path / "flight.dat")
    assert (tmp_path / "task1.dat").read_text(encoding="utf-8").startswith("# time [UTC],")
    assert (tmp_path / "flight.dat").read_text(encoding="utf-8").startswith("# time [detector clock],")
