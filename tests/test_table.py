import pathlib

from hawk.table import convert, dat_line, data_rows

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"
EXAMPLE = ROOT / "assignments" / "2" / "example.dat"
DOSE, DOSE_EQUIVALENT, Q = 24, 28, 30


def row_at(time):
    return next(row for row in data_rows(TASK1) if row[0] == time)


def test_writes_the_header_of_example_dat_and_one_line_per_data_row(tmp_path):
    convert(TASK1, tmp_path / "task1.dat")
    lines = (tmp_path / "task1.dat").read_text(encoding="utf-8").splitlines()
    assert lines[0] == EXAMPLE.read_text(encoding="utf-8").splitlines()[0]
    assert len(lines) == 1 + 660


def test_row_without_gps_fix_has_nan_position_and_keeps_its_dose():
    assert dat_line(row_at("3:00:11")) == "2005-01-20T03:00:11, nan, nan, nan, 0.09234, 0.09888"


def test_west_longitude_is_negative():
    assert dat_line(row_at("3:13:20")) == "2005-01-20T03:13:20, 51.102245, -6.183692, 839, 0.10392, 0.10740"


def test_microsievert_row_is_converted_by_its_own_unit():
    assert dat_line(row_at("7:02:28")) == "2005-01-20T07:02:28, 69.245619, -42.191369, 10973, 2.89620, 61.98000"


def test_dose_equivalent_rate_over_dose_rate_is_the_q_that_the_detector_wrote():
    for row in data_rows(TASK1):
        dose_rate, dose_equivalent_rate = (float(value) for value in dat_line(row).split(", ")[4:])
        dose, dose_equivalent, q = float(row[DOSE]), float(row[DOSE_EQUIVALENT]), float(row[Q])
        rounding = 0.005 + q * (0.0005 / dose + 0.0005 / dose_equivalent)
        assert abs(dose_equivalent_rate / dose_rate - q) <= rounding
