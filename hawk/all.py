"""Rebuild every result of the five sub-tasks from the raw files, in the order of the sub-tasks, and then the dashboard
of the results. Stop at the first step that fails. Without DOSBox-X on the PATH, skip the DOS programs of sub-task 4
and go on."""

import argparse
import shutil
from functools import partial
from pathlib import Path

from hawk import dos
from hawk.analysis import decoder
from hawk.analysis.spectra import peak_shift_per_unit, read_spectra
from hawk.figures.comparison import plot_comparison, read_table
from hawk.figures.dashboard import write_dashboard
from hawk.figures.flight_gif import write_gif
from hawk.figures.plots import plot_dashboard, plot_globe, plot_map, read_dat
from hawk.figures.spectra_plots import plot_spectra
from hawk.figures.two_detectors import compare
from hawk.formats.table import ASSIGNMENT, convert

RESULTS = ASSIGNMENT.parents[1] / "results"
TASK1 = ASSIGNMENT / "task1"
SPECTRA = (ASSIGNMENT / "spectra_voltage_dependence.dat", ASSIGNMENT / "spectra_tem_dependence.dat")
DOS_BINARIES = ("E1906211.222", "E0001011.200", "D2103241.243")
DECODER_BINARIES = ("E0001011.200", "D2103241.243")


def convert_and_correct(table, dat):
    """Convert the table and apply all corrections, with the peak shifts of the calibration spectra."""
    convert(table, dat, full=True, peak_shifts=[peak_shift_per_unit(path) for path in SPECTRA])


def plot_flight(dat, out):
    """Draw the map, dashboard and globe of a flight."""
    flight = read_dat(dat)
    out.mkdir(parents=True, exist_ok=True)
    plot_map(flight, dat.name, out / f"{dat.stem}_map.png")
    plot_dashboard(flight, dat.name, out / f"{dat.stem}_dashboard.png")
    plot_globe(flight, dat.name, out / f"{dat.stem}_globe.html")


def animate_flight(dat):
    """Write an animated GIF of the flight next to its .dat file."""
    write_gif(read_dat(dat), dat.name, dat.with_name(f"{dat.stem}_flight.gif"))


def compare_with_the_uncorrected(uncorrected, corrected, sections):
    """Draw the corrected table against the uncorrected one, with the faulty sections."""
    names = (uncorrected.name, corrected.name)
    path = corrected.with_name(f"{corrected.stem}_comparison.png")
    plot_comparison(read_table(uncorrected), read_table(corrected), read_table(sections), names, path)


def plot_calibration_spectra(spectra, out):
    """Draw the calibration spectra as an HTML page."""
    plot_spectra(read_spectra(spectra), spectra.name, out / f"{spectra.stem}.html")


def steps(root, have_dosbox):
    """Return the list of (label, function) steps, in the order of the sub-tasks."""
    conversion, plots, corrections = root / "1_conversion", root / "2_plots", root / "3_corrections"
    dos_programs, decoded = root / "4_dos_programs", root / "5_decoder"
    simple, full = conversion / "task1_simple.dat", corrections / "task1_full.dat"
    corrected, sections = corrections / "task1_full_corrected.dat", corrections / "task1_full_corrected_sections.dat"
    return [
        ("1 convert task1 into task1_simple.dat", partial(convert, TASK1, simple)),
        ("2 plot task1_simple.dat", partial(plot_flight, simple, plots)),
        ("3 convert task1 into task1_full.dat", partial(convert, TASK1, full, full=True)),
        (
            "3 correct task1 into task1_full_corrected.dat and its sections",
            partial(convert_and_correct, TASK1, corrected),
        ),
        ("3 plot task1_full_corrected.dat", partial(plot_flight, corrected, corrections)),
        ("3 animate task1_full_corrected.dat", partial(animate_flight, corrected)),
        (
            "3 compare task1_full.dat with task1_full_corrected.dat",
            partial(compare_with_the_uncorrected, full, corrected, sections),
        ),
        *[(f"3 plot {spectra.name}", partial(plot_calibration_spectra, spectra, corrections)) for spectra in SPECTRA],
        *[
            (f"4 run the DOS programs on {name}", partial(dos.process, ASSIGNMENT / name, dos_programs))
            for name in DOS_BINARIES
            if have_dosbox
        ],
        *[(f"5 decode {name}", partial(decoder.process, ASSIGNMENT / name, decoded)) for name in DECODER_BINARIES],
        ("5 compare the two detectors E0001011 and D2103241", partial(compare, decoded, "E0001011", "D2103241")),
        (
            "3 to 5 write the interactive dashboard of the results",
            partial(write_dashboard, root, root / "6_dashboard" / "index.html"),
        ),
    ]


def run(listed_steps):
    """Run each step in order and print its number. Stop at the first failure."""
    for number, (label, step) in enumerate(listed_steps, 1):
        print(f"step {number}/{len(listed_steps)}, sub-task {label}", flush=True)
        step()


def main():
    """Read the command line, check for DOSBox-X and run all the steps."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "root", type=Path, nargs="?", default=RESULTS, help="the folder for the results, by default results/"
    )
    root = parser.parse_args().root
    # The DOS programs need DOSBox-X, so skip them without it
    have_dosbox = shutil.which("dosbox-x") is not None
    if not have_dosbox:
        print(f"{dos.NO_DOSBOX} Skipped: the DOS programs of sub-task 4, in {root / '4_dos_programs'}.")
    run(steps(root, have_dosbox))


if __name__ == "__main__":
    main()
