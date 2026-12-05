"""Find and fix faults in the flight records, and list the faulty sections."""

import math
import statistics
from datetime import datetime
from itertools import groupby
from typing import NamedTuple

VOLTAGE_BAND = 2
TEMPERATURE_BAND = 2
CONSTANT_ROWS = 60
SPEED_LIMIT_KMH = 1200
EARTH_RADIUS_KM = 6371.0
EVENT_QUALITY_FACTOR = 2
DOSE_CHANGE_PER_PEAK_SHIFT = 0.15


class Section(NamedTuple):
    """One faulty stretch of rows: the fault, its first and last time, its row count and the fix applied."""

    fault: str
    first: datetime
    last: datetime
    rows: int
    correction: str


def has_fix(record):
    """Say whether the record has a GPS position."""
    return not math.isnan(record.latitude)


def runs(flags):
    """Return the index lists of each unbroken stretch of True flags."""
    groups = groupby(range(len(flags)), key=lambda index: flags[index])
    return [list(indices) for flag, indices in groups if flag]


def section(records, fault, indices, correction):
    """Make a Section from a list of row indices."""
    return Section(fault, records[indices[0]].time, records[indices[-1]].time, len(indices), correction)


def mark(records, indices, correction):
    """Write the name of the correction on each record in the list."""
    for index in indices:
        records[index].corrections.append(correction)


def remove_zero_fixes(records):
    """Blank out rows where latitude, longitude and altitude are all 0, a GPS failure."""
    found = runs([record.latitude == 0 and record.longitude == 0 and record.altitude == 0 for record in records])
    # Mark the bad position as missing
    for indices in found:
        for index in indices:
            records[index].latitude = records[index].longitude = records[index].altitude = math.nan
        mark(records, indices, "zero_fix_removed")
    return [section(records, "zero_fix", indices, "zero_fix_removed") for indices in found]


def flip_west_longitudes(records):
    """Fix the start of the flight where the west sign was missing, by flipping longitudes back."""
    fixes = [index for index, record in enumerate(records) if has_fix(record)]
    longitudes = [records[index].longitude for index in fixes]
    if not fixes or max(longitudes) > 0:
        return []
    # The largest longitude is where the sign flip happens
    fold = longitudes.index(max(longitudes))
    if fold in (0, len(fixes) - 1):
        return []
    flipped = fixes[: fold + 1]
    for index in flipped:
        records[index].longitude = -records[index].longitude
    mark(records, flipped, "longitude_flipped")
    return [section(records, "west_flag", flipped, "longitude_flipped")]


def direction(record):
    """Turn latitude and longitude into a unit vector on the sphere."""
    latitude, longitude = math.radians(record.latitude), math.radians(record.longitude)
    return (math.cos(latitude) * math.cos(longitude), math.cos(latitude) * math.sin(longitude), math.sin(latitude))


def angle_between(start, end):
    """Return the angle in radians between two unit vectors."""
    return math.acos(min(1.0, sum(a * b for a, b in zip(start, end))))


def fill(record, before, after):
    """Fill in a position between two known records, along the great circle, by time."""
    share = (record.time - before.time) / (after.time - before.time)
    start, end = direction(before), direction(after)
    angle = angle_between(start, end)
    near, far = (math.sin((1 - share) * angle), math.sin(share * angle)) if angle else (1 - share, share)
    x, y, z = (near * a + far * b for a, b in zip(start, end))
    record.latitude = math.degrees(math.atan2(z, math.hypot(x, y)))
    record.longitude = math.degrees(math.atan2(y, x))
    record.altitude = before.altitude + share * (after.altitude - before.altitude)


def fill_gaps(records):
    """Fill each GPS gap that has a known position on both sides, and list all gaps."""
    sections = []
    for indices in runs([not has_fix(record) for record in records]):
        before, after = indices[0] - 1, indices[-1] + 1
        if before < 0 or after == len(records):
            sections.append(section(records, "gps_gap", indices, "none"))
            continue
        for index in indices:
            fill(records[index], records[before], records[after])
        mark(records, indices, "position_filled")
        sections.append(section(records, "gps_gap", indices, "position_filled"))
    return sections


def speed_kmh(before, after):
    """Return the ground speed between two records in km/h."""
    hours = (after.time - before.time).total_seconds() / 3600
    return EARTH_RADIUS_KM * angle_between(direction(before), direction(after)) / hours


def fast_steps(records):
    """Find steps that are faster than the plane could fly."""
    steps = zip(records, records[1:])
    too_fast = [has_fix(a) and has_fix(b) and speed_kmh(a, b) > SPEED_LIMIT_KMH for a, b in steps]
    return [section(records, "speed", indices, "none") for indices in runs([False] + too_fast)]


def dose_events(records):
    """Find rows where the dose equivalent rate is far above the dose rate, a real radiation event."""
    in_event = [record.dose_equivalent_rate > EVENT_QUALITY_FACTOR * record.dose_rate for record in records]
    return [section(records, "dose_event", indices, "none") for indices in runs(in_event)]


def constant_readings(records, quantity, fault):
    """Find long stretches where a reading never changes, a stuck sensor."""
    groups = groupby(range(len(records)), key=lambda index: getattr(records[index], quantity))
    same = [list(indices) for _, indices in groups]
    return [section(records, fault, indices, "none") for indices in same if len(indices) > CONSTANT_ROWS]


def peak_shift(deviation, band, shift_per_unit):
    """Return the spectrum peak shift for a deviation, or 0 when it is inside the allowed band."""
    return shift_per_unit * deviation if abs(deviation) > band else 0.0


def above_gamma_cutoff_rescaled(rate, gamma_rate, scale):
    """Rescale only the part of the rate above the gamma part."""
    return gamma_rate + (rate - gamma_rate) / scale


def correct_dose(records, setpoint, voltage_shift, temperature_shift):
    """Correct the dose rates for voltage and temperature shifts, and list the corrected sections."""
    # The usual temperature is the median
    normal = statistics.median(record.temperature for record in records)
    by_voltage = [
        peak_shift(abs(record.high_voltage) - abs(setpoint), VOLTAGE_BAND, voltage_shift) for record in records
    ]
    by_temperature = [
        peak_shift(record.temperature - normal, TEMPERATURE_BAND, temperature_shift) for record in records
    ]
    sections = []
    # A voltage fault on the first row only is just the start-up, not a fault
    if len(records) > 1 and by_voltage[0] and not by_voltage[1]:
        by_voltage[0] = 0.0
        sections.append(section(records, "voltage_startup", [0], "none"))
    for record, voltage, temperature in zip(records, by_voltage, by_temperature):
        if not voltage and not temperature:
            continue
        # Both shifts change the dose by the same factor
        scale = 1 + DOSE_CHANGE_PER_PEAK_SHIFT * (voltage + temperature)
        record.dose_rate = above_gamma_cutoff_rescaled(record.dose_rate, record.gamma_dose_rate, scale)
        record.dose_equivalent_rate = above_gamma_cutoff_rescaled(
            record.dose_equivalent_rate, record.gamma_dose_rate, scale
        )
    for fault, shifts in (("voltage", by_voltage), ("temperature", by_temperature)):
        for indices in runs([shift != 0 for shift in shifts]):
            mark(records, indices, f"{fault}_corrected")
            sections.append(section(records, fault, indices, f"{fault}_corrected"))
    return sections


def correct(records, setpoint, voltage_shift, temperature_shift):
    """Run all checks and corrections on the records and return the sections sorted by time."""
    sections = remove_zero_fixes(records)
    sections += flip_west_longitudes(records)
    sections += fill_gaps(records)
    sections += fast_steps(records)
    sections += dose_events(records)
    sections += constant_readings(records, "temperature", "temperature_constant")
    sections += constant_readings(records, "high_voltage", "voltage_constant")
    sections += correct_dose(records, setpoint, voltage_shift, temperature_shift)
    return sorted(sections, key=lambda found: found.first)
