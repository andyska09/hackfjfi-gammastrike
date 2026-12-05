# GammaStrike: a replacement for the DOS tools of the Hawk TEPC detector

**The Python package `hawk/` replaces the manufacturer's DOS programs `HWK2DAT.EXE` and `SPECT2.EXE`.**

- It reads the binary files of the Hawk directly. It needs no DOS, no emulator and no other program.
- It runs on any system with Python, and one file takes about 2 seconds.
- It writes the same bytes as the two DOS programs for the three binary files of the assignment. The tests check this.
- It does more than the DOS programs: dose rates over time, the high-LET dose, one merged spectrum, corrections of
  faulty data, and figures.

This is team GammaStrike's entry for HackFJFI 2026, Task 2, "Aviation Microdosimetry"
([assignments/2/ASSIGNMENT.md](assignments/2/ASSIGNMENT.md)). The Python package `hawk/` reads the data of the Hawk
detector, corrects its faults and draws figures. The Hawk is a TEPC (tissue-equivalent proportional counter): a small
gas chamber that measures how much energy radiation leaves in a volume that acts like a tiny piece of human tissue.

**You have a binary file of the Hawk (for example `E0001011.200`)? Run this from the repo root:**

```bash
uv run python -m hawk.analysis.decoder E0001011.200 my_results
```

It needs no other program. It writes these files to `my_results/`:

- `E0001011.hw2`: the text table, as the manufacturer's `HWK2DAT.EXE` prints it.
- `E0001011.sp2`: the spectra, as the manufacturer's `SPECT2.EXE` prints them.
- `E0001011_dose.dat`: dose rate, dose equivalent rate, cumulative dose and cumulative high-LET dose over time.
- `E0001011_spectrum.dat`: one merged lineal energy spectrum.
- `E0001011.png`: one figure of all of it.

## What it does

Terms used below:

- **Lineal energy**: the energy that one particle leaves in the chamber, divided by the mean path length through it,
  in keV/µm.
- **Dose equivalent**: the dose weighted by how harmful each kind of particle is to the body, in Sv. Dense tracks
  (high lineal energy, "high LET") count more.

The code does the five sub-tasks of the assignment:

1. It converts the text table of `HWK2DAT.EXE` into a plain `.dat` file.
2. It draws the flight route on a map, and the dose rate and dose equivalent rate over time.
3. It finds faulty sections of the data (for example a wrong high voltage or temperature), corrects them, and draws
   the data before and after the correction.
4. It runs the manufacturer's DOS programs on a binary file and writes the cumulative dose and one lineal energy
   spectrum.
5. It decodes a binary file without the DOS programs (the command above), and compares two detectors on one flight.

The method is in [research/notes/solution.md](research/notes/solution.md). The findings of each sub-task, with their
figures, are in [report.md](report.md).

## How to install and run it

You need [uv](https://docs.astral.sh/uv/) and Python 3.13 or newer. Install everything once:

```bash
uv sync
```

Run every command from the repo root as `uv run python -m <module>`. Add `--help` to any command to see its arguments.

Rebuild all results of the assignment from `assignments/2/` in one command:

```bash
uv run python -m hawk.all
```

It writes `results/`. Sub-task 4 runs the manufacturer's DOS programs in DOSBox-X. Without DOSBox-X, our own decoder
stands in for them and the command says so. Our decoder writes the same bytes as the DOS programs, and the tests check
this.

Other commands:

```bash
# A binary file with the manufacturer's DOS programs, in DOSBox-X (macOS: brew install dosbox-x).
# The code copies HWK2DAT.EXE and SPECT2.EXE from assignments/2/, so they must stay there.
# Without DOSBox-X on the PATH, our own decoder writes the outputs of the two programs.
uv run python -m hawk.dos E1906211.222 out

# A text table (from HWK2DAT.EXE, or the .hw2 of the decoder) to a .dat file.
# --full adds all columns. --correct finds and corrects faulty sections and lists them in out_sections.dat.
# --correct uses the calibration spectra of the assignment, unless you give --voltage-spectra or --temperature-spectra.
uv run python -m hawk.formats.table task1 out.dat --full --correct

# Figures of a flight .dat: map PNG, time-series PNG (_dashboard.png), interactive globe HTML, route GeoJSON.
uv run python -m hawk.figures.plots out.dat figures
uv run python -m hawk.figures.comparison uncorrected.dat corrected.dat sections.dat figures  # before and after
uv run python -m hawk.figures.flight_gif out.dat figures                    # animation of the flight
uv run python -m hawk.figures.two_detectors results/5_decoder E0001011 D2103241   # two detectors, one flight
uv run python -m hawk.figures.dashboard results results/6_dashboard          # one offline HTML page

# Small tools that print to the screen.
uv run python -m hawk.formats.hwk2dat E0001011.200                          # the text table
uv run python -m hawk.formats.spect2 t 05may07 09:00 05may07 10:00 E0001011.200   # spectra between two minutes
uv run python -m hawk.analysis.summary task1                                # a summary of each field
```

Run the tests:

```bash
uv run pytest tests/
```

## Repository structure

```
assignments/   the organizers' tasks and data (read-only)
hawk/          our code
  formats/     reads and writes files
  analysis/    the physics
  figures/     draws figures and pages
  all.py       rebuilds all results
  dos.py       runs the DOS programs in DOSBox-X, or our decoder without it
results/       what the code writes, one folder per sub-task, and the dashboard
research/      notes; research/notes/solution.md is the method
tests/         the tests
```

The code is under the MIT license ([LICENSE](LICENSE)). [AI_USE.md](AI_USE.md) says how we used AI tools.

## How the code works

- `formats/binary.py` splits a binary file into records, checks each checksum, and unpacks the packed spectra.
- `formats/hwk2dat.py` and `formats/spect2.py` print a binary file as the two DOS programs do.
- `formats/table.py` reads the text table and writes the `.dat` file, with all columns and corrections if asked.
- `analysis/corrections.py` finds faulty sections (GPS errors, stuck readings, dose events, high voltage
  or temperature off their set values) and corrects them.
- `analysis/spectra.py` fits the peak of the calibration spectra, to get how far the peak moves per volt or degree.
- `analysis/spectrum.py` joins the two spectra of the detector (high gain and low gain) into one.
- `analysis/decoder.py` decodes a binary file into dose, dose equivalent, high-LET dose and spectrum.
- `figures/` draws maps, time series, the globe, the GIF, the comparisons and the dashboard.
- `all.py` runs all steps in order. `dos.py` runs the DOS programs and reads their outputs.

| Sub-task | Command | Results folder |
|---|---|---|
| 1. Convert `task1` to `.dat` | `hawk.formats.table` | `results/1_conversion/` |
| 2. Map, dose rate, dose equivalent rate | `hawk.figures.plots` | `results/2_plots/` |
| 3. Find and correct faulty sections | `hawk.formats.table --correct`, `hawk.figures.comparison` | `results/3_corrections/` |
| 4. `E1906211.222` with the DOS programs | `hawk.dos` | `results/4_dos_programs/` |
| 5. `E0001011.200` without them, and `D2103241.243` | `hawk.analysis.decoder`, `hawk.figures.two_detectors` | `results/5_decoder/` |
