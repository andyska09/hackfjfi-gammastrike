"""Convert the text table of HWK2DAT.EXE into a .dat file, with an option to correct the faults."""

import argparse
import math
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

import numpy as np

from hawk.analysis.corrections import correct
from hawk.analysis.spectra import peak_shift_per_unit

ASSIGNMENT = Path(__file__).resolve().parents[2] / "assignments" / "2"
HOURS_PER_ROW = 1 / 60

TIME, DATE = 0, 1
HIGH_VOLTAGE, HIGH_VOLTAGE_UNIT, HV_CURRENT, HV_CURRENT_UNIT, TEMPERATURE, TEMPERATURE_UNIT, GPS_STATUS = range(3, 10)
LATITUDE, NORTH_SOUTH, LONGITUDE, EAST_WEST, ALTITUDE, ALTITUDE_UNIT = range(13, 19)
GPS_TIME = 11
TOTAL_COUNTS, GAMMA_COUNTS = 20, 21
DOSE, DOSE_UNIT, GAMMA_DOSE, GAMMA_DOSE_UNIT = range(22, 26)
DOSE_EQUIVALENT, DOSE_EQUIVALENT_UNIT, QUALITY_FACTOR, DEAD_TIME_CORRECTION = range(26, 30)

NO_DEAD_TIME_CORRECTION = 1.0
LAST_WORD, WORD_OF_THE_WIDTH = -1, -3

SIGN = {"N": 1, "S": -1, "E": 1, "W": -1}
VOLT, MICROAMPERE, CELSIUS, METRE = {"V": 1.0}, {"uA": 1.0}, {"C": 1.0}, {"m": 1.0}
MICROGRAY = {"pG": 1e-6, "nG": 1e-3, "uG": 1.0, "mG": 1e3, "nGy": 1e-3, "µGy": 1.0}
MICROSIEVERT = {"pS": 1e-6, "nS": 1e-3, "uS": 1.0, "mS": 1e3, "nSv": 1e-3, "µSv": 1.0}

COLUMNS = (
    ("time [UTC]", "time", "%Y-%m-%dT%H:%M:%S"),
    ("latitude [deg]", "latitude", "z.6f"),
    ("longitude [deg]", "longitude", "z.6f"),
    ("altitude [m]", "altitude", ".0f"),
    ("dose_rate [uGy/h]", "dose_rate", ".5f"),
    ("dose_equivalent_rate [uSv/h]", "dose_equivalent_rate", ".5f"),
    ("high_voltage [V]", "high_voltage", ".0f"),
    ("hv_current [uA]", "hv_current", ".1f"),
    ("temperature [C]", "temperature", ".0f"),
    ("gps_status", "gps_status", ""),
    ("total_counts [cpm]", "total_counts", ".0f"),
    ("gamma_counts [cpm]", "gamma_counts", ".0f"),
    ("gamma_dose_rate [uGy/h]", "gamma_dose_rate", ".5f"),
    ("quality_factor", "quality_factor", ".2f"),
    ("dead_time_correction", "dead_time_correction", ".5f"),
)
SIMPLE_COLUMNS = COLUMNS[:6]
SECTIONS_HEADER = "# fault, first [UTC], last [UTC], rows, correction"


@dataclass
class Record:
    """One data row of the detector, with all values in plain units."""

    time: datetime
    latitude: float
    longitude: float
    altitude: float
    dose_rate: float
    dose_equivalent_rate: float
    high_voltage: float
    hv_current: float
    temperature: float
    gps_status: str
    total_counts: float
    gamma_counts: float
    gamma_dose_rate: float
    quality_factor: float
    dead_time_correction: float
    corrections: list = field(default_factory=list)


def data_rows(path):
    """Return the data rows of the table as lists of text fields. Other lines are skipped."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    rows = [[field.strip() for field in line.lstrip(", ").split(",")] for line in lines]
    return [row for row in rows if row[0][:1].isdigit() and len(row) > DEAD_TIME_CORRECTION]


def without_empty_fields_from_the_dose_on(row):
    """Drop the empty fields from the dose columns on, so that the columns line up."""
    return row[:DOSE] + [field for field in row[DOSE:] if field]


def number_in_the_header(path, name, word):
    """Return the number at position `word` in the first header line that holds `name`."""
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if name in line:
            return float(line.split()[word])
    raise ValueError(f"{path} names no {name}")


def high_voltage_setpoint(path):
    """Return the set point of the high voltage from the header of the table."""
    return number_in_the_header(path, "HvSetPoint", LAST_WORD)


def lo_gain_width(path):
    """Return the channel width of the lo-gain spectrum from the header of the table."""
    return number_in_the_header(path, "Table 2, for low gain", WORD_OF_THE_WIDTH)


def dead_time_correction(row):
    """Return the dead time correction of a row, or 1.0 if the row has no number."""
    written = row[DEAD_TIME_CORRECTION]
    return float(written) if written.replace(".", "").isdigit() else NO_DEAD_TIME_CORRECTION


def in_unit(row, value, unit, factors):
    """Return a value of a row, multiplied by the factor of its unit. Stop on an unknown unit."""
    if row[unit] not in factors:
        raise ValueError(f"data row {row[TIME]}: the unit {row[unit]!r} is not one of {list(factors)}")
    return float(row[value]) * factors[row[unit]]


def record(row):
    """Turn a row of text fields into a Record."""
    row = without_empty_fields_from_the_dose_on(row)
    # Without a GPS fix the position fields are empty.
    has_fix = bool(row[LATITUDE])
    return Record(
        time=datetime.strptime(f"{row[DATE]} {row[TIME]}", "%d%b%y %H:%M:%S"),
        latitude=float(row[LATITUDE]) * SIGN[row[NORTH_SOUTH]] if has_fix else math.nan,
        longitude=float(row[LONGITUDE]) * SIGN[row[EAST_WEST]] if has_fix else math.nan,
        altitude=in_unit(row, ALTITUDE, ALTITUDE_UNIT, METRE) if has_fix else math.nan,
        # One row is one minute, so dividing by HOURS_PER_ROW gives a rate per hour.
        dose_rate=in_unit(row, DOSE, DOSE_UNIT, MICROGRAY) / HOURS_PER_ROW,
        dose_equivalent_rate=in_unit(row, DOSE_EQUIVALENT, DOSE_EQUIVALENT_UNIT, MICROSIEVERT) / HOURS_PER_ROW,
        high_voltage=in_unit(row, HIGH_VOLTAGE, HIGH_VOLTAGE_UNIT, VOLT),
        hv_current=in_unit(row, HV_CURRENT, HV_CURRENT_UNIT, MICROAMPERE),
        temperature=in_unit(row, TEMPERATURE, TEMPERATURE_UNIT, CELSIUS),
        gps_status=row[GPS_STATUS],
        total_counts=float(row[TOTAL_COUNTS]),
        gamma_counts=float(row[GAMMA_COUNTS]),
        gamma_dose_rate=in_unit(row, GAMMA_DOSE, GAMMA_DOSE_UNIT, MICROGRAY) / HOURS_PER_ROW,
        quality_factor=float(row[QUALITY_FACTOR]),
        dead_time_correction=dead_time_correction(row),
    )


def cumulative_dose(records):
    """Return the running sums of dose and dose equivalent, each without and with the dead time correction."""
    dose = np.array([row.dose_rate for row in records]) * HOURS_PER_ROW
    dose_equivalent = np.array([row.dose_equivalent_rate for row in records]) * HOURS_PER_ROW
    dead_time = np.array([row.dead_time_correction for row in records])
    return np.cumsum([dose, dose_equivalent, dose * dead_time, dose_equivalent * dead_time], axis=1).T


def clock_is_utc(rows):
    """Return True if the detector clock always equals the GPS time, so the time is UTC."""
    pairs = [(row[TIME], row[GPS_TIME]) for row in rows if row[GPS_TIME].count(":") == 2]
    return bool(pairs) and all(clock == gps_time for clock, gps_time in pairs)


def header(columns, corrected, utc=True):
    """Return the header line of the .dat file."""
    names = [name for name, _, _ in columns]
    if not utc:
        names[0] = names[0].replace("[UTC]", "[detector clock]")
    return "# " + ", ".join(names + ["correction"] * corrected)


def dat_line(row, columns=SIMPLE_COLUMNS, corrected=False):
    """Return one line of the .dat file for a record."""
    values = [format(getattr(row, attribute), spec) for _, attribute, spec in columns]
    return ", ".join(values + ["+".join(row.corrections) or "none"] * corrected)


def section_line(section):
    """Return one line of the sections file for a corrected section."""
    first, last = section.first.isoformat(), section.last.isoformat()
    return f"{section.fault}, {first}, {last}, {section.rows}, {section.correction}"


def write(path, lines):
    """Write the lines to a file and make its folder if needed."""
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text("\n".join(lines) + "\n", encoding="utf-8")


def convert(table, dat, full=False, peak_shifts=None):
    """Convert the table to a .dat file. With `peak_shifts`, also correct the faults and write the sections file."""
    rows = data_rows(table)
    records = [record(row) for row in rows]
    columns = COLUMNS if full else SIMPLE_COLUMNS
    corrected = peak_shifts is not None
    if corrected:
        sections = correct(records, high_voltage_setpoint(table), *peak_shifts)
        sections_path = Path(dat).with_name(f"{Path(dat).stem}_sections.dat")
        write(sections_path, [SECTIONS_HEADER] + [section_line(section) for section in sections])
    lines = [dat_line(row, columns, corrected) for row in records]
    write(dat, [header(columns, corrected, clock_is_utc(rows))] + lines)


def main():
    """Read the command line and convert the table."""
    parser = argparse.ArgumentParser(description="Convert a text table of HWK2DAT.EXE into a .dat file.")
    parser.add_argument("table", type=Path, help="the text table, for example assignments/2/task1")
    parser.add_argument(
        "dat", type=Path, help="the .dat file to write, for example results/1_conversion/task1_simple.dat"
    )
    parser.add_argument("--full", action="store_true", help="add the other values of the detector as extra columns")
    parser.add_argument(
        "--correct",
        action="store_true",
        help="correct the faults, name the corrections of each data row in a last column, and list the sections",
    )
    parser.add_argument(
        "--voltage-spectra",
        type=Path,
        default=ASSIGNMENT / "spectra_voltage_dependence.dat",
        help="the spectra of the alpha source at different high voltages, for --correct",
    )
    parser.add_argument(
        "--temperature-spectra",
        type=Path,
        default=ASSIGNMENT / "spectra_tem_dependence.dat",
        help="the spectra of the alpha source at different temperatures, for --correct",
    )
    args = parser.parse_args()
    spectra = (args.voltage_spectra, args.temperature_spectra)
    peak_shifts = [peak_shift_per_unit(path) for path in spectra] if args.correct else None
    convert(args.table, args.dat, args.full, peak_shifts)


if __name__ == "__main__":
    main()
