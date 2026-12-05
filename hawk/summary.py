import argparse
import statistics
from collections import Counter
from pathlib import Path

from hawk.table import data_rows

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
    try:
        float(value)
    except ValueError:
        return False
    return True


def describe_numbers(numbers):
    return f"min {min(numbers):g}   median {statistics.median(numbers):g}   max {max(numbers):g}"


def describe_texts(texts):
    counts = Counter(texts)
    if len(counts) > MOST_LISTED:
        return f"{len(counts)} different texts, first {texts[0]}, last {texts[-1]}"
    return "   ".join(f"{text} ×{count}" for text, count in counts.most_common())


def describe(values):
    numbers = [float(value) for value in values if value and is_number(value)]
    texts = [value for value in values if value and not is_number(value)]
    parts = ([describe_numbers(numbers)] if numbers else []) + ([describe_texts(texts)] if texts else [])
    return "   |   ".join(parts) or "always empty"


def summary(table):
    rows = data_rows(table)
    lines = [f"{len(rows)} data rows in {table}", "", f"{'#':>2}  {'field':<22} {'filled':>6}  values"]
    for index, name in enumerate(FIELDS):
        values = [row[index].strip() for row in rows]
        filled = sum(1 for value in values if value)
        lines.append(f"{index:>2}  {name:<22} {filled:>6}  {describe(values)}")
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(description="Print a summary of each field of a text table of HWK2DAT.EXE.")
    parser.add_argument("table", type=Path, help="the text table, for example assignments/2/task1")
    print(summary(parser.parse_args().table))


if __name__ == "__main__":
    main()
