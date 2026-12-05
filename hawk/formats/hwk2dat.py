import argparse
import sys
from pathlib import Path

from hawk.formats.binary import (
    BEGIN_OF_DATA,
    DATE_AT,
    END_OF_DATA,
    LOCAL_TIME_AT,
    ROW_PARTS,
    RUN_ID_AT,
    TEXT,
    TIME,
    read,
    text,
)

END_OF_LINE = b"\r\n"
LONGEST_LINE_OF_TEXT = 255
TIME_OF_BEGIN_AT, DATE_OF_BEGIN_AT = 7, 16
FIRST_LINES = (
    b"Program HawkData Version 2.0 01Jul03",
    b"",
    b"=> Open Data File for read mode",
    b"=> attempting to open Data File =%s",
    b"--- Display All Data in File ",
)
HEADER_OF_THE_TABLE = (
    b",Local, Local, Elapsed, High   , Units, HV     , Units    , Temp., "
    b"Temp., GPS    ,     GPS, GPS , GPS , GPS      , North, GPS     , East, "
    b" GPS    , Units, Error, Total      , Gamma Counts, Total, Dose, Gamma Dose, Units     , "
    b"Total    , Units   , Q     , DeadTime , Cal Status, Estimated, Counts, Cal. Adj., "
    b" Cal Status, Estimated, Counts, Cal. Adj.",
    b",Time,   Date,    Time, Voltage, Volts, Current, microAmps, Inside, "
    b"Units, Status1, Status2, Time, Date, Latitude, South, Longitude, West, "
    b"Altitude, meter, Codes, Counts (cpm), < cutoff , Dose , Units, < cutoff, Gamma Dose, "
    b"Dose Equ., Dose Equ., Factor, Correction, mPeak    , mPeak , mPeak , mPeak , cPeak , cPeak , cPeak , cPeak",
)


def begin_of_data(record):
    begin = text(record, TIME_OF_BEGIN_AT) + b" " + text(record, DATE_OF_BEGIN_AT)
    return b"[BOD  ] %s,  RunId $%02X" % (begin, record[RUN_ID_AT])


def start_of_a_row(record):
    return b", %s, %s, %s, " % (text(record, LOCAL_TIME_AT), text(record, DATE_AT), text(record))


def table(records, name):
    lines = [line.replace(b"%s", name) for line in FIRST_LINES] + [b""]
    in_the_table = False
    for record in records:
        kind = record[0]
        if kind == BEGIN_OF_DATA:
            lines[-1] += begin_of_data(record)
            lines += [b" *** Version 2.0 Data File Ok ***", b""]
        elif kind == TEXT and not in_the_table:
            lines[-1] += (b"[TEXT ] " + text(record))[:LONGEST_LINE_OF_TEXT]
            lines.append(b"")
        elif kind == TIME:
            lines += [] if in_the_table else HEADER_OF_THE_TABLE
            lines.append(start_of_a_row(record))
            in_the_table = True
        elif kind in ROW_PARTS:
            lines[-1] += text(record)
        elif kind == END_OF_DATA:
            lines[-1] += b"[ EOD ]"
            lines.append(b"")
            break
    lines[-1] += b"Ready to Close Data File"
    return END_OF_LINE.join(lines + [b"", b""])


def main():
    parser = argparse.ArgumentParser(
        description="Print the text table of a binary file of the Hawk, as HWK2DAT.EXE prints it. "
        "It also reads a file of the format before version 2.0."
    )
    parser.add_argument("binary", type=Path, help="the binary file, for example assignments/2/E0001011.200")
    args = parser.parse_args()
    sys.stdout.buffer.write(table(read(args.binary), args.binary.name.encode()))


if __name__ == "__main__":
    main()
