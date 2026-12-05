"""Run the DOS programs HWK2DAT.EXE and SPECT2.EXE in DOSBox-X and plot their results."""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

import numpy as np

from hawk.analysis.corrections import VOLTAGE_BAND
from hawk.analysis.spectrum import (
    HI_GAIN_WIDTH,
    SPECTRUM_HEADER,
    Spectrum,
    join,
    merge,
    read_accumulated,
    spectrum,
    spectrum_lines,
)
from hawk.figures.dos_plots import plot_dose_and_spectrum
from hawk.formats.binary import SPECTRUM, read, unpack
from hawk.formats.hwk2dat import table as text_of_the_table
from hawk.formats.spect2 import TABLE, WHOLE_FILE
from hawk.formats.spect2 import spectra as text_of_the_spectra
from hawk.formats.table import (
    ASSIGNMENT,
    cumulative_dose,
    data_rows,
    high_voltage_setpoint,
    lo_gain_width,
    record,
    write,
)

PROGRAMS = ("HWK2DAT.EXE", "SPECT2.EXE")
DOSBOX_FLAGS = ("-silent", "-nopromptfolder", "-defaultconf", "-nolog")
NO_WINDOW = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
TIME_LIMIT_S = 180
NO_DOSBOX = (
    "DOSBox-X is not installed, so our own decoder writes the outputs of HWK2DAT.EXE and SPECT2.EXE. "
    "To run the DOS programs themselves, install DOSBox-X. macOS: brew install dosbox-x. "
    "Debian or Ubuntu: sudo apt install dosbox-x. Other Linux: flatpak install flathub com.dosbox_x.DOSBox-X. "
    "Windows: winget search DOSBox-X, then winget install it, and put dosbox-x on the PATH."
)

DOSE_HEADER = (
    "# time [detector clock], cumulative_dose [uGy], cumulative_dose_equivalent [uSv], "
    "cumulative_dose_dead_time_corrected [uGy], cumulative_dose_equivalent_dead_time_corrected [uSv]"
)


class Part(NamedTuple):
    """The minutes and the merged spectrum of one part of the flight."""

    minutes: int
    merged: Spectrum


def run_our_decoder(binary, table, spectra):
    """Write the outputs of both DOS programs with our own decoder, to the given files."""
    records = read(binary)
    table.write_bytes(text_of_the_table(records, binary.name.encode()))
    spectra.write_bytes(text_of_the_spectra(records, binary.name, TABLE, *WHOLE_FILE.upper().split()))


def run_dos_programs(binary, table, spectra):
    """Run both DOS programs in DOSBox-X, or our decoder without it, and write their outputs to the given files."""
    dosbox = shutil.which("dosbox-x")
    if dosbox is None:
        print(NO_DOSBOX)
        run_our_decoder(binary, table, spectra)
        return
    # DOS programs need a short plain folder, so work in a temporary one
    with tempfile.TemporaryDirectory() as work:
        for program in PROGRAMS:
            shutil.copy(ASSIGNMENT / program, work)
        (Path(work) / binary.name).write_bytes(b"".join(read(binary)))
        dos_lines = [
            f'MOUNT C "{work}"',
            "C:",
            f"HWK2DAT {binary.name}>OUT.HW2",
            f"SPECT2 t {WHOLE_FILE} {binary.name}>OUT.SP2",
        ]
        # Each DOS line becomes a -c command for DOSBox-X
        commands = [part for line in dos_lines for part in ("-c", line)]
        subprocess.run(
            [dosbox, *DOSBOX_FLAGS, *commands],
            # Dummy video and audio drivers keep DOSBox-X from opening a window
            env={**os.environ, **NO_WINDOW},
            capture_output=True,
            timeout=TIME_LIMIT_S,
            check=False,
        )
        for output, target in (("OUT.HW2", table), ("OUT.SP2", spectra)):
            if not (Path(work) / output).is_file():
                raise SystemExit(f"DOSBox-X did not write {output} for {binary}")
            shutil.copy(Path(work) / output, target)


def first_row_after_the_hv_fault(records, setpoint):
    """Return the first row after the high voltage leaves its setpoint for two rows."""
    off = [abs(abs(row.high_voltage) - abs(setpoint)) > VOLTAGE_BAND for row in records]
    # One bad row is noise, two in a row is a fault
    lasting = [first and second for first, second in zip(off, off[1:])]
    return lasting.index(True) + 1 if any(lasting) else len(records)


def spectra_before_and_after_the_hv_fault(binary, records, setpoint, width_of_the_lo_gain):
    """Add up the spectra before and after the high voltage fault."""
    minutes = [unpack(record) for record in read(binary) if record[0] == SPECTRUM][: len(records)]
    split = first_row_after_the_hv_fault(records, setpoint)
    parts = []
    for chosen in (minutes[:split], minutes[split:]):
        if not chosen:
            parts.append(Part(0, None))
            continue
        # Add up the minutes channel by channel
        hi_gain = np.sum([hi for hi, _ in chosen], axis=0, dtype=int)
        lo_gain = np.sum([lo for _, lo in chosen], axis=0, dtype=int)
        merged = merge(spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))
        parts.append(Part(len(chosen), merged))
    return parts


def dose_lines(records, cumulative):
    """Write one text line per row of the dose file."""
    return [
        ", ".join([row.time.isoformat()] + [f"{value:.6f}" for value in sums]) for row, sums in zip(records, cumulative)
    ]


def process(binary, folder):
    """Run the DOS programs on one binary file and write the tables, spectra and figure."""
    name = binary.stem
    table, spectra = folder / f"{name}.hw2", folder / f"{name}.sp2"
    folder.mkdir(parents=True, exist_ok=True)
    run_dos_programs(binary, table, spectra)
    records = [record(row) for row in data_rows(table)]
    accumulated = read_accumulated(spectra, lo_gain_width(table))
    if accumulated.minutes != len(records):
        raise SystemExit(
            f"SPECT2.EXE added up {accumulated.minutes} minutes, "
            f"and the table of HWK2DAT.EXE has {len(records)} data rows"
        )
    cumulative = cumulative_dose(records)
    merged = merge(accumulated.hi_gain, accumulated.lo_gain)
    setpoint = high_voltage_setpoint(table)
    parts = spectra_before_and_after_the_hv_fault(binary, records, setpoint, lo_gain_width(table))
    write(folder / f"{name}_dose.dat", [DOSE_HEADER] + dose_lines(records, cumulative))
    write(folder / f"{name}_spectrum.dat", [SPECTRUM_HEADER] + spectrum_lines(merged))
    if parts[0].minutes and parts[1].minutes:
        for part, when in zip(parts, ("before", "after")):
            write(folder / f"{name}_spectrum_{when}_the_hv_fault.dat", [SPECTRUM_HEADER] + spectrum_lines(part.merged))
    plot_dose_and_spectrum(
        records,
        cumulative,
        setpoint,
        accumulated,
        merged,
        parts,
        join(accumulated.lo_gain),
        name,
        folder / f"{name}.png",
    )


def main():
    """Read the command line and process the file."""
    parser = argparse.ArgumentParser(
        description="Run HWK2DAT.EXE and SPECT2.EXE on a binary file of the Hawk, in DOSBox-X. "
        "Write their raw outputs, the cumulative dose over time, one merged spectrum, and one figure."
    )
    parser.add_argument("binary", type=Path, help="the binary file, for example assignments/2/E1906211.222")
    parser.add_argument("folder", type=Path, help="the folder for the outputs, for example results/4_dos_programs")
    args = parser.parse_args()
    process(args.binary, args.folder)


if __name__ == "__main__":
    main()
