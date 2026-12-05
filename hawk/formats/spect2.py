"""Add up the spectra of a Hawk binary file between two minutes, the same way as SPECT2.EXE does."""

import argparse
import re
import sys
from itertools import zip_longest
from pathlib import Path

import numpy as np

from hawk.formats.binary import (
    BEGIN_OF_DATA,
    DATE_AT,
    END_OF_DATA,
    HI_GAIN_CHANNELS,
    LOCAL_TIME_AT,
    SPECTRUM,
    TIME,
    read,
    text,
    unpack,
)

END_OF_LINE = "\r\n"
LO_GAIN_CHANNELS = 1024
MONTHS = ("JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC")
DATE = re.compile(rf"[0-3]\d({'|'.join(MONTHS)})\d\d")
CLOCK = re.compile(r"[0-2]\d:[0-5]\d")
TABLE, LINES = "t", "l"
WHOLE_FILE = "01jan00 00:00 31dec99 23:59"
RULE = "-" * 32 + "|" + "-" * 28
HEADER_OF_THE_TABLE = (
    "",
    "Table of Accumulated Spectrum",
    RULE,
    " Lo-Gain Data                   |    Hi-Gain Data            ",
    " Chn#   keV/um           Counts |    Chn#  keV/um      Counts",
    RULE,
)


def minute_key(date, clock):
    """Turn a date like 05MAY07 and a time like 09:00 into a text that sorts in time order."""
    return f"{date[5:7]}-{MONTHS.index(date[2:5]) + 1:02d}-{date[:2]}{clock}"


def accumulate(records, start, end):
    """Add up the spectra from minute `start` to `end`. Return the log lines, the minute count and both spectra."""
    lines, minutes, in_window = [], 0, False
    hi_gain, lo_gain = np.zeros(HI_GAIN_CHANNELS, dtype=int), np.zeros(LO_GAIN_CHANNELS, dtype=int)
    for record in records:
        kind = record[0]
        if kind == BEGIN_OF_DATA:
            lines += ["", "*Power On*"]
            in_window = False
        elif kind == TIME:
            date, clock = text(record, DATE_AT).decode(), text(record, LOCAL_TIME_AT).decode()[:5]
            if minute_key(date, clock) > end:
                break
            # Only a time record inside the window makes the next spectrum count.
            in_window = start <= minute_key(date, clock)
            lines += [f"{date} {clock}"] * in_window
        elif kind == SPECTRUM and in_window:
            hi_gain_of_the_minute, lo_gain_of_the_minute = unpack(record)
            hi_gain += hi_gain_of_the_minute
            lo_gain += lo_gain_of_the_minute
            minutes += 1
            in_window = False
        elif kind == END_OF_DATA:
            lines.append("[ EOD ]")
            break
    return lines, minutes, hi_gain, lo_gain


def rows_of_the_table(hi_gain, lo_gain):
    """Return the lines of the spectra as a table, lo-gain on the left and hi-gain on the right."""
    lo_gain_sides = [f"{i:4d}    {i:4d} to {i + 1:4d}  {count:9d}" for i, count in enumerate(lo_gain)]
    hi_gain_sides = [f" | {i:4d} {i / 10:6.3f} to {(i + 1) / 10:6.3f}  {count:9d}" for i, count in enumerate(hi_gain)]
    rows = [left + right for left, right in zip_longest(lo_gain_sides, hi_gain_sides, fillvalue="")]
    return [*HEADER_OF_THE_TABLE, *rows]


def rows_of_eight(counts):
    """Return the counts as lines of eight numbers."""
    return ["".join(f"{count:9d}" for count in counts[first : first + 8]) for first in range(0, len(counts), 8)]


def rows_of_the_lines(hi_gain, lo_gain):
    """Return the lines of the spectra as rows of eight counts, with a title for each spectrum."""
    return [
        "",
        "Magnified Spectrum 0 to  25.50 keV/um @ 0.1000 keV/um",
        *rows_of_eight(hi_gain),
        "",
        "Spectrum 0 to 1024 keV/um @ 1.5 keV/um",
        *rows_of_eight(lo_gain),
        "",
    ]


def spectra(records, name, layout, start_date, start_clock, end_date, end_clock):
    """Return the full output of SPECT2.EXE as bytes. `layout` is `t` (table) or `l` (lines)."""
    start, end = minute_key(start_date, start_clock), minute_key(end_date, end_clock)
    lines_of_the_records, minutes, hi_gain, lo_gain = accumulate(records, start, end)
    rows = rows_of_the_table if layout == TABLE else rows_of_the_lines
    lines = [
        "Program SPECT2 10Dec04 Version 2.01",
        f"File : {name}",
        f"spect2 {start_date} {start_clock} {end_date} {end_clock} {name.lower()}",
        "Accumulating Spectrum .... please wait... ",
        "",
        *lines_of_the_records,
        "",
        "Ready to Close Data File",
        f"Accumulated {minutes} minutes  of data",
        *rows(hi_gain, lo_gain),
    ]
    return "".join(line + END_OF_LINE for line in lines).encode()


def date(argument):
    """Check a date given on the command line and return it in upper case."""
    if not DATE.fullmatch(argument.upper()):
        raise argparse.ArgumentTypeError(f"{argument!r} is no date like 05may07")
    return argument.upper()


def clock(argument):
    """Check a time given on the command line and return it."""
    if not CLOCK.fullmatch(argument):
        raise argparse.ArgumentTypeError(f"{argument!r} is no time like 09:00")
    return argument


def main():
    """Read the command line and print the accumulated spectrum."""
    parser = argparse.ArgumentParser(
        description="Add up the spectra of a binary file of the Hawk between two minutes, and print them as "
        "SPECT2.EXE prints them. It also reads a file of the format before version 2.0."
    )
    parser.add_argument("layout", choices=(LINES, TABLE), metavar="format", help="l for lines of text, t for a table")
    parser.add_argument("sdate", type=date, help="the date of the first minute, for example 05may07")
    parser.add_argument("stime", type=clock, help="the time of the first minute, for example 09:00")
    parser.add_argument("edate", type=date, help="the date of the last minute")
    parser.add_argument("etime", type=clock, help="the time of the last minute")
    parser.add_argument("binary", type=Path, help="the binary file, for example assignments/2/E0001011.200")
    args = parser.parse_args()
    records = read(args.binary)
    sys.stdout.buffer.write(
        spectra(records, args.binary.name, args.layout, args.sdate, args.stime, args.edate, args.etime)
    )


if __name__ == "__main__":
    main()
