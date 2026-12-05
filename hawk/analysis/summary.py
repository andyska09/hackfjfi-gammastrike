"""Print a summary of each field of a text table or .dat file."""

import argparse
import statistics
from collections import Counter
from pathlib import Path

from hawk.formats.table import data_rows

FIELDS = [
    "local time",
    "local date",
    "elapsed time",
    "high voltage",
    "high voltage unit",
    "HV current",
    "HV current unit",
    "temperature inside",
    "temperature unit",
    "GPS status 1",
    "GPS status 2",
    "GPS time",
    "GPS date",
    "latitude",
    "north/south",
    "longitude",
    "east/west",
    "altitude",
    "altitude unit",
    "error codes",
    "total counts [cpm]",
    "gamma counts < cutoff",
    "(not in header)",
    "(not in header)",
    "total dose",
    "total dose unit",
    "gamma dose < cutoff",
    "gamma dose unit",
    "dose equivalent",
    "dose equivalent unit",
    "Q factor",
    "dead time correction",
    "mPeak cal status",
    "(not in header)",
    "mPeak estimated",
    "mPeak counts",
    "mPeak cal. adj.",
    "cPeak cal status",
    "cPeak estimated",
    "cPeak counts",
    "cPeak cal. adj.",
]
MOST_LISTED = 5


def is_number(value):
    """Say whether the text can be read as a number."""
    try:
        float(value)
    except ValueError:
        return False
    return True


def describe_numbers(numbers):
    """Describe numbers by their minimum, median and maximum."""
    return f"min {min(numbers):g}   median {statistics.median(numbers):g}   max {max(numbers):g}"


def describe_texts(texts):
    """Describe texts by their counts, or by their first and last when there are many kinds."""
    counts = Counter(texts)
    if len(counts) > MOST_LISTED:
        return f"{len(counts)} different texts, first {texts[0]}, last {texts[-1]}"
    return "   ".join(f"{text} ×{count}" for text, count in counts.most_common())


def describe(values):
    """Describe a column of values: numbers, texts, or empty."""
    numbers = [float(value) for value in values if value and is_number(value)]
    texts = [value for value in values if value and not is_number(value)]
    parts = ([describe_numbers(numbers)] if numbers else []) + ([describe_texts(texts)] if texts else [])
    return "   |   ".join(parts) or "always empty"


def fields_and_rows(path):
    """Read a table file and return its field names and its rows."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    # A raw HWK2DAT table has no header, so use the known field names
    if not lines[0].startswith("#"):
        rows = data_rows(path)
        fields_of_a_row = min(len(row) for row in rows)
        numbered = [f"field {index}" for index in range(fields_of_a_row)]
        return (FIELDS if fields_of_a_row == len(FIELDS) else numbered), rows
    rows = [line.split(", ") for line in lines if not line.startswith("#")]
    return lines[0].removeprefix("# ").split(", "), [["" if value == "nan" else value for value in row] for row in rows]


def summary(path):
    """Return the summary text of a table file."""
    fields, rows = fields_and_rows(path)
    width = max(len(name) for name in fields)
    lines = [f"{len(rows)} data rows in {path}", "", f"{'#':>2}  {'field':<{width}} {'filled':>6}  values"]
    for index, name in enumerate(fields):
        values = [row[index].strip() for row in rows]
        filled = sum(1 for value in values if value)
        lines.append(f"{index:>2}  {name:<{width}} {filled:>6}  {describe(values)}")
    return "\n".join(lines)


def main():
    """Read the command line and print the summary."""
    parser = argparse.ArgumentParser(
        description="Print a summary of each field of a text table of HWK2DAT.EXE or of a .dat file."
    )
    parser.add_argument(
        "path", type=Path, help="the file, for example assignments/2/task1 or results/1_conversion/task1.dat"
    )
    print(summary(parser.parse_args().path))


if __name__ == "__main__":
    main()
