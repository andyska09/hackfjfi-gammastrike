import argparse
import math
from datetime import datetime
from pathlib import Path

HEADER = "# time [UTC], latitude [deg], longitude [deg], altitude [m], dose_rate [uGy/h], dose_equivalent_rate [uSv/h]"
HOURS_PER_ROW = 1 / 60

TIME, DATE = 0, 1
LATITUDE, NORTH_SOUTH, LONGITUDE, EAST_WEST, ALTITUDE = 13, 14, 15, 16, 17
DOSE, DOSE_UNIT = 24, 25
DOSE_EQUIVALENT, DOSE_EQUIVALENT_UNIT = 28, 29

SIGN = {"N": 1, "S": -1, "E": 1, "W": -1}
MICROGRAY = {"nGy": 1e-3, "µGy": 1.0}
MICROSIEVERT = {"nSv": 1e-3, "µSv": 1.0}


def data_rows(path):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [line.split(",") for line in lines if line[:1].isdigit()]


def coordinate(value, hemisphere):
    return float(value) * SIGN[hemisphere] if value else math.nan


def dat_line(row):
    time = datetime.strptime(f"{row[DATE]} {row[TIME]}", "%d%b%y %H:%M:%S")
    latitude = coordinate(row[LATITUDE], row[NORTH_SOUTH])
    longitude = coordinate(row[LONGITUDE], row[EAST_WEST])
    altitude = float(row[ALTITUDE]) if row[ALTITUDE] else math.nan
    dose_rate = float(row[DOSE]) * MICROGRAY[row[DOSE_UNIT]] / HOURS_PER_ROW
    dose_equivalent_rate = float(row[DOSE_EQUIVALENT]) * MICROSIEVERT[row[DOSE_EQUIVALENT_UNIT]] / HOURS_PER_ROW
    return (
        f"{time.isoformat()}, {latitude:z.6f}, {longitude:z.6f}, {altitude:.0f}, "
        f"{dose_rate:.5f}, {dose_equivalent_rate:.5f}"
    )


def convert(table, dat):
    lines = [HEADER] + [dat_line(row) for row in data_rows(table)]
    Path(dat).parent.mkdir(parents=True, exist_ok=True)
    Path(dat).write_text("\n".join(lines) + "\n", encoding="utf-8")


def main():
    parser = argparse.ArgumentParser(description="Convert a text table of HWK2DAT.EXE into a .dat file.")
    parser.add_argument("table", type=Path, help="the text table, for example assignments/2/task1")
    parser.add_argument("dat", type=Path, help="the .dat file to write, for example results/1_conversion/task1.dat")
    args = parser.parse_args()
    convert(args.table, args.dat)


if __name__ == "__main__":
    main()
