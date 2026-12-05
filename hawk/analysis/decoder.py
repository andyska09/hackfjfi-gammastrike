"""Decode a binary Hawk file in Python: table, spectra, cumulative dose and high-LET dose."""

import argparse
import math
from pathlib import Path

import numpy as np

from hawk.analysis.spectrum import (
    HI_GAIN_WIDTH,
    SPECTRUM_HEADER,
    join,
    merge,
    read_accumulated,
    spectrum,
    spectrum_lines,
)
from hawk.figures.decoder_plots import plot_rates_dose_and_spectrum
from hawk.formats.binary import SPECTRUM, read, unpack
from hawk.formats.hwk2dat import table as text_of_the_table
from hawk.formats.spect2 import TABLE, WHOLE_FILE
from hawk.formats.spect2 import spectra as text_of_the_spectra
from hawk.formats.table import HOURS_PER_ROW, cumulative_dose, data_rows, lo_gain_width, record, write

JOULE_PER_KEV = 1.602176634e-16
METRE_PER_MICROMETRE = 1e-6
MICROGRAY_PER_GRAY = 1e6
DENSITY_OF_TISSUE_KG_PER_M3 = 1000.0
DIAMETER_OF_THE_SPHERE_M = 0.125
JOULE_PER_METRE_OF_ONE_KEV_PER_MICROMETRE = JOULE_PER_KEV / METRE_PER_MICROMETRE
MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE = (
    MICROGRAY_PER_GRAY
    * 4
    * JOULE_PER_METRE_OF_ONE_KEV_PER_MICROMETRE
    / (math.pi * DENSITY_OF_TISSUE_KG_PER_M3 * DIAMETER_OF_THE_SPHERE_M**2)
)
HIGH_LET_BORDER = 25.6
GAMMA_CUTOFF = 10.0
LARGEST_CHANGE_OF_THE_COUNTS = 3

DOSE_HEADER = (
    "# time [detector clock], dose_rate [uGy/h], dose_equivalent_rate [uSv/h], cumulative_dose [uGy], "
    "cumulative_dose_of_the_spectra [uGy], cumulative_high_let_dose [uGy], "
    "counting_error_of_the_cumulative_high_let_dose [uGy], cumulative_high_let_dose_without_the_bursts [uGy], "
    "counting_error_without_the_bursts [uGy], burst"
)


def merged_spectra_of_the_minutes(records, width_of_the_lo_gain):
    """Merge the hi-gain and lo-gain spectrum of each minute into one spectrum."""
    # Keep only the spectrum records
    unpacked = [unpack(record) for record in records if record[0] == SPECTRUM]
    return [
        merge(spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))
        for hi_gain, lo_gain in unpacked
    ]


def events(merged, above):
    """Return the counts and lineal energies of the channels above a lineal energy."""
    lineal_energy = merged.lower_edge + merged.width / 2
    counted = lineal_energy > above
    return merged.counts[counted], lineal_energy[counted]


def dose(merged, above=0.0):
    """Return the dose in uGy from the channels above a lineal energy."""
    counts, lineal_energy = events(merged, above)
    return MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE * np.sum(counts * lineal_energy)


def squared_counting_error(merged, above=0.0):
    """Return the squared counting error of the dose, in uGy squared."""
    counts, lineal_energy = events(merged, above)
    return MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE**2 * np.sum(counts * lineal_energy**2)


def written_over_the_spectra(rows, minutes):
    """Return the table dose over the spectrum dose, below and above the gamma cutoff."""
    written_below = HOURS_PER_ROW * sum(row.gamma_dose_rate for row in rows)
    # Dose rate holds everything, so take away the gamma part
    written_above = HOURS_PER_ROW * sum(row.dose_rate for row in rows) - written_below
    above = sum(dose(minute, above=GAMMA_CUTOFF) for minute in minutes)
    below = sum(dose(minute) for minute in minutes) - above
    return written_below / below, written_above / above


def above_the_quiet_row_before(counts):
    """Mark rows whose counts jump above a few times the last quiet row."""
    marked, quiet = [], counts[0]
    for count in counts:
        marked.append(count > LARGEST_CHANGE_OF_THE_COUNTS * quiet)
        # A burst row does not become the new quiet level
        quiet = quiet if marked[-1] else count
    return np.array(marked)


def bursts(counts):
    """Mark burst rows by looking forwards and backwards in time."""
    return above_the_quiet_row_before(counts) | above_the_quiet_row_before(counts[::-1])[::-1]


def dose_lines(rows, cumulative, burst):
    """Write one text line per row of the dose file."""
    return [
        ", ".join(
            [row.time.isoformat(), f"{row.dose_rate:.5f}", f"{row.dose_equivalent_rate:.5f}"]
            + [f"{value:.6f}" for value in sums]
            + [str(int(marked))]
        )
        for row, sums, marked in zip(rows, cumulative, burst)
    ]


def process(binary, folder):
    """Decode one binary file and write the tables, the spectrum and the figure into the folder."""
    name = binary.stem
    table, spectra = folder / f"{name}.hw2", folder / f"{name}.sp2"
    folder.mkdir(parents=True, exist_ok=True)
    records = read(binary)
    table.write_bytes(text_of_the_table(records, binary.name.encode()))
    spectra.write_bytes(text_of_the_spectra(records, binary.name, TABLE, *WHOLE_FILE.upper().split()))
    rows = [record(row) for row in data_rows(table)]
    accumulated = read_accumulated(spectra, lo_gain_width(table))
    minutes = merged_spectra_of_the_minutes(records, lo_gain_width(table))
    if len(minutes) != len(rows):
        raise SystemExit(f"{binary} holds {len(minutes)} spectra, and its table has {len(rows)} data rows")
    high_let = np.array([dose(minute, above=HIGH_LET_BORDER) for minute in minutes])
    squared_error = np.array([squared_counting_error(minute, above=HIGH_LET_BORDER) for minute in minutes])
    burst = bursts(np.array([row.total_counts for row in rows]))
    # Errors add up in quadrature, so sum the squares and take the root
    cumulative = np.column_stack(
        [
            cumulative_dose(rows)[:, 0],
            np.cumsum([dose(minute) for minute in minutes]),
            np.cumsum(high_let),
            np.sqrt(np.cumsum(squared_error)),
            np.cumsum(high_let * ~burst),
            np.sqrt(np.cumsum(squared_error * ~burst)),
        ]
    )
    merged = merge(accumulated.hi_gain, accumulated.lo_gain)
    write(folder / f"{name}_dose.dat", [DOSE_HEADER] + dose_lines(rows, cumulative, burst))
    write(folder / f"{name}_spectrum.dat", [SPECTRUM_HEADER] + spectrum_lines(merged))
    plot_rates_dose_and_spectrum(
        rows,
        cumulative,
        burst,
        accumulated,
        merged,
        join(accumulated.lo_gain),
        HIGH_LET_BORDER,
        written_over_the_spectra(rows, minutes),
        GAMMA_CUTOFF,
        name,
        folder / f"{name}.png",
    )


def main():
    """Read the command line and decode the file."""
    parser = argparse.ArgumentParser(
        description="Decode a binary file of the Hawk without the DOS programs. Write the text table and the spectra "
        "as HWK2DAT.EXE and SPECT2.EXE print them, the dose rate, the dose equivalent rate and the cumulative "
        "high-LET dose over time, one merged spectrum, and one figure."
    )
    parser.add_argument("binary", type=Path, help="the binary file, for example assignments/2/E0001011.200")
    parser.add_argument("folder", type=Path, help="the folder for the outputs, for example results/5_decoder")
    args = parser.parse_args()
    process(args.binary, args.folder)


if __name__ == "__main__":
    main()
