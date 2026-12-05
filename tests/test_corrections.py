import math
import pathlib
from dataclasses import replace

import pytest

from hawk.analysis.corrections import EARTH_RADIUS_KM, angle_between, correct, correct_dose, direction, fill_gaps
from hawk.formats.table import data_rows, high_voltage_setpoint, record

ROOT = pathlib.Path(__file__).resolve().parents[1]
TASK1 = ROOT / "assignments" / "2" / "task1"
SETPOINT, VOLTAGE_SHIFT, TEMPERATURE_SHIFT = -735, 0.1, -0.03


def task1_records():
    return [record(row) for row in data_rows(TASK1)]


def indices_between(records, first, last):
    return [index for index, row in enumerate(records) if first <= row.time.time().isoformat() <= last]


def distance_km(row, true_direction):
    return EARTH_RADIUS_KM * angle_between(direction(row), true_direction)


def test_finds_the_sections_of_task1():
    sections = correct(task1_records(), high_voltage_setpoint(TASK1), VOLTAGE_SHIFT, TEMPERATURE_SHIFT)
    found = [(s.fault, s.first.time().isoformat(), s.last.time().isoformat(), s.rows, s.correction) for s in sections]
    assert found == [
        ("gps_gap", "03:00:11", "03:12:19", 13, "none"),
        ("voltage_startup", "03:00:11", "03:00:11", 1, "none"),
        ("zero_fix", "03:12:19", "03:12:19", 1, "zero_fix_removed"),
        ("west_flag", "03:13:20", "03:47:02", 35, "longitude_flipped"),
        ("dose_event", "06:44:22", "07:56:01", 73, "none"),
        ("voltage", "06:53:25", "07:44:07", 52, "voltage_corrected"),
        ("gps_gap", "06:58:33", "06:59:30", 2, "position_filled"),
        ("temperature", "07:03:28", "07:23:18", 21, "temperature_corrected"),
        ("speed", "07:13:21", "07:58:02", 46, "none"),
        ("gps_gap", "10:07:30", "10:23:41", 17, "position_filled"),
        ("temperature_constant", "10:07:30", "14:00:00", 233, "none"),
        ("gps_gap", "11:12:35", "11:12:35", 1, "position_filled"),
        ("voltage_constant", "11:15:34", "12:22:54", 68, "none"),
        ("gps_gap", "11:36:45", "11:36:45", 1, "position_filled"),
        ("gps_gap", "12:09:46", "12:15:48", 7, "position_filled"),
        ("gps_gap", "13:54:16", "13:54:16", 1, "position_filled"),
        ("gps_gap", "13:56:17", "14:00:00", 5, "none"),
    ]


def test_filled_positions_lie_near_the_real_fixes_that_we_hid():
    records = task1_records()
    hidden = indices_between(records, "05:00:00", "05:17:00")
    truth = [direction(records[index]) for index in hidden]
    for index in hidden:
        records[index].latitude = records[index].longitude = records[index].altitude = math.nan
    fill_gaps(records)
    assert len(hidden) == 17
    assert max(distance_km(records[index], true) for index, true in zip(hidden, truth)) < 5


def test_dose_above_the_gamma_cutoff_follows_the_shift_of_the_alpha_peak():
    first = task1_records()[0]

    def row(high_voltage=-735, temperature=23):
        doses = {"dose_rate": 10, "dose_equivalent_rate": 30, "gamma_dose_rate": 2}
        return replace(first, high_voltage=high_voltage, temperature=temperature, corrections=[], **doses)

    calm, low_voltage, hot, both, in_band = row(), row(-730), row(temperature=33), row(-730, 33), row(-734, 25)
    correct_dose([calm, row(), row(), low_voltage, hot, both, in_band], SETPOINT, VOLTAGE_SHIFT, TEMPERATURE_SHIFT)
    assert low_voltage.dose_rate == pytest.approx(2 + 8 / (1 - 0.15 * 0.5))
    assert low_voltage.dose_equivalent_rate == pytest.approx(2 + 28 / (1 - 0.15 * 0.5))
    assert hot.dose_rate == pytest.approx(2 + 8 / (1 - 0.15 * 0.3))
    assert both.dose_rate == pytest.approx(2 + 8 / (1 - 0.15 * 0.8))
    assert (calm.dose_rate, in_band.dose_rate, in_band.corrections) == (10, 10, [])
    assert both.corrections == ["voltage_corrected", "temperature_corrected"]


def test_planted_voltage_drop_is_found_and_undone():
    records = task1_records()
    planted = indices_between(records, "07:48:03", "07:56:01")
    truth = [records[index].dose_rate for index in planted]
    reads = 1 + 0.15 * VOLTAGE_SHIFT * (729 - 735)
    for index in planted:
        row = records[index]
        row.high_voltage = -729
        row.dose_rate = row.gamma_dose_rate + (row.dose_rate - row.gamma_dose_rate) * reads
    sections = correct(records, SETPOINT, VOLTAGE_SHIFT, TEMPERATURE_SHIFT)
    assert [records[index].dose_rate for index in planted] == pytest.approx(truth)
    assert [s.rows for s in sections if s.fault == "voltage" and s.first == records[planted[0]].time] == [9]


def test_the_first_row_alone_off_the_setpoint_is_a_start_up_and_keeps_its_dose():
    records = task1_records()
    logged = records[0].dose_rate
    sections = correct(records, high_voltage_setpoint(TASK1), VOLTAGE_SHIFT, TEMPERATURE_SHIFT)
    assert records[0].dose_rate == logged
    assert ("voltage_startup", 1) in [(s.fault, s.rows) for s in sections]
