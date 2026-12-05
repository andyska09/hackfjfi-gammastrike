import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from typing import NamedTuple

import numpy as np

from hawk.binary import SPECTRUM, read, unpack
from hawk.corrections import VOLTAGE_BAND
from hawk.dos_plots import plot_dose_and_spectrum
from hawk.table import (
    ASSIGNMENT,
    HOURS_PER_ROW,
    data_rows,
    high_voltage_setpoint,
    lo_gain_width,
    record,
    write,
)

HI_GAIN_WIDTH = 0.1
HIGHEST_JOIN = 22.5

PROGRAMS = ("HWK2DAT.EXE", "SPECT2.EXE")
WHOLE_FILE = "01jan00 00:00 31dec99 23:59"
DOSBOX_FLAGS = ("-silent", "-nopromptfolder", "-defaultconf", "-nolog")
NO_WINDOW = {"SDL_VIDEODRIVER": "dummy", "SDL_AUDIODRIVER": "dummy"}
TIME_LIMIT_S = 180
NO_DOSBOX = (
    "DOSBox-X runs the DOS programs, and it is not installed. macOS: brew install dosbox-x. "
    "Debian or Ubuntu: sudo apt install dosbox-x. Other Linux: flatpak install flathub com.dosbox_x.DOSBox-X. "
    "Windows: winget search DOSBox-X, then winget install it, and put dosbox-x on the PATH."
)

DOSE_HEADER = (
    "# time [detector clock], cumulative_dose [uGy], cumulative_dose_equivalent [uSv], "
    "cumulative_dose_dead_time_corrected [uGy], cumulative_dose_equivalent_dead_time_corrected [uSv]"
)
SPECTRUM_HEADER = "# lower_edge [keV/um], width [keV/um], counts"


class Spectrum(NamedTuple):
    lower_edge: np.ndarray
    width: np.ndarray
    counts: np.ndarray


class Part(NamedTuple):
    minutes: int
    merged: Spectrum


class Accumulated(NamedTuple):
    minutes: int
    hi_gain: Spectrum
    lo_gain: Spectrum


def run_dos_programs(binary, table, spectra):
    dosbox = shutil.which("dosbox-x")
    if dosbox is None:
        raise SystemExit(NO_DOSBOX)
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
        commands = [part for line in dos_lines for part in ("-c", line)]
        subprocess.run(
            [dosbox, *DOSBOX_FLAGS, *commands],
            env={**os.environ, **NO_WINDOW},
            capture_output=True,
            timeout=TIME_LIMIT_S,
            check=False,
        )
        for output, target in (("OUT.HW2", table), ("OUT.SP2", spectra)):
            if not (Path(work) / output).is_file():
                raise SystemExit(f"DOSBox-X did not write {output} for {binary}")
            shutil.copy(Path(work) / output, target)


def spectrum(counts, width):
    return Spectrum(np.arange(len(counts)) * width, np.full(len(counts), width), np.array(counts))


def read_accumulated(path, width_of_the_lo_gain):
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    minutes = [int(line.split()[1]) for line in lines if line.startswith("Accumulated")]
    if not minutes:
        raise SystemExit(f"SPECT2.EXE printed no spectrum: see {path}")
    channels = [line.split("|") for line in lines if line.lstrip()[:1].isdigit() and " to " in line]
    lo_gain = [int(sides[0].split()[-1]) for sides in channels]
    hi_gain = [int(sides[1].split()[-1]) for sides in channels if len(sides) == 2]
    return Accumulated(minutes[0], spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))


def join(lo_gain):
    return HIGHEST_JOIN // lo_gain.width[0] * lo_gain.width[0]


def merge(hi_gain, lo_gain):
    fine, coarse = round(join(lo_gain) / HI_GAIN_WIDTH), round(join(lo_gain) / lo_gain.width[0])
    return Spectrum(*(np.concatenate([below[:fine], above[coarse:]]) for below, above in zip(hi_gain, lo_gain)))


def first_hv_fault(records, setpoint):
    off = [abs(abs(row.high_voltage) - abs(setpoint)) > VOLTAGE_BAND for row in records]
    return off.index(True) if any(off) else len(records)


def spectra_before_and_after_the_hv_fault(binary, records, setpoint, width_of_the_lo_gain):
    minutes = [unpack(record) for record in read(binary) if record[0] == SPECTRUM][: len(records)]
    split = first_hv_fault(records, setpoint)
    parts = []
    for chosen in (minutes[:split], minutes[split:]):
        if not chosen:
            parts.append(Part(0, None))
            continue
        hi_gain = np.sum([hi for hi, _ in chosen], axis=0, dtype=int)
        lo_gain = np.sum([lo for _, lo in chosen], axis=0, dtype=int)
        merged = merge(spectrum(hi_gain, HI_GAIN_WIDTH), spectrum(lo_gain, width_of_the_lo_gain))
        parts.append(Part(len(chosen), merged))
    return parts


def cumulative_dose(records):
    dose = np.array([row.dose_rate for row in records]) * HOURS_PER_ROW
    dose_equivalent = np.array([row.dose_equivalent_rate for row in records]) * HOURS_PER_ROW
    dead_time = np.array([row.dead_time_correction for row in records])
    return np.cumsum([dose, dose_equivalent, dose * dead_time, dose_equivalent * dead_time], axis=1).T


def dose_lines(records, cumulative):
    return [
        ", ".join([row.time.isoformat()] + [f"{value:.6f}" for value in sums]) for row, sums in zip(records, cumulative)
    ]


def spectrum_lines(merged):
    return [f"{edge:.1f}, {width:.1f}, {count}" for edge, width, count in zip(*merged)]


def process(binary, folder):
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
