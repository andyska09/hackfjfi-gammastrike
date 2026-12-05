import argparse
from pathlib import Path

from hawk.table import HEADER

LATITUDE, LONGITUDE, ALTITUDE = 1, 2, 3


def has_fix(row):
    return row[LATITUDE] != "nan"


def is_zero_fix(row):
    return has_fix(row) and float(row[LATITUDE]) == 0 and float(row[LONGITUDE]) == 0 and float(row[ALTITUDE]) == 0


def fixes_before_the_fold(rows):
    fixes = [index for index, row in enumerate(rows) if has_fix(row)]
    if not fixes:
        return []
    longitudes = [float(rows[index][LONGITUDE]) for index in fixes]
    fold = longitudes.index(max(longitudes))
    if max(longitudes) > 0 or fold in (0, len(fixes) - 1):
        return []
    return fixes[: fold + 1]


def correct(lines):
    rows = [line.split(", ") for line in lines if not line.startswith("#")]
    corrections = ["none"] * len(rows)
    for index, row in enumerate(rows):
        if is_zero_fix(row):
            row[LATITUDE : ALTITUDE + 1] = ["nan"] * 3
            corrections[index] = "zero_fix_removed"
    for index in fixes_before_the_fold(rows):
        rows[index][LONGITUDE] = rows[index][LONGITUDE].removeprefix("-")
        corrections[index] = "longitude_flipped"
    return [HEADER + ", correction"] + [", ".join(row + [name]) for row, name in zip(rows, corrections)]


def main():
    parser = argparse.ArgumentParser(description="Correct the GPS fixes of a .dat file.")
    parser.add_argument("dat", type=Path, help="the .dat file, for example results/1_conversion/task1.dat")
    parser.add_argument(
        "out", type=Path, help="the corrected .dat file, for example results/3_corrections/task1_corrected.dat"
    )
    args = parser.parse_args()
    lines = args.dat.read_text(encoding="utf-8").splitlines()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text("\n".join(correct(lines)) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
