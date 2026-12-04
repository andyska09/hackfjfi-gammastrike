# Roadmap: Task 2, Aviation Microdosimetry

The steps from the raw files to the finished entry, in the order we do them. The roadmap has
no time estimates. A step is done when its checks pass and its write-up is in place.

`S1` to `S5` are the sub-tasks of [ASSIGNMENT.md](../../assignments/2/ASSIGNMENT.md). A fact
marked ✔ is one we ran again on 4 Dec. The other facts come from the probes in
[task_choice.md](literature/task_choice.md).

## Decisions of 4 Dec

- Order: S1 → S2 → S4 → S5 → S3 → extras. S3 comes after S4 and S5, so that it starts with
  full knowledge of the real data.
- The manufacturer's DOS programs run in DOSBox-X.
- One person, Ondřej, works with AI agents. The steps run one after the other.
- We cannot ask the guarantor. We answer each open question from the data, and `README.md`
  states each answer with its reason.
- The code of S1 lives in `hawk/table.py`.

## Rules for every step

1. Each step has a check that is not us: the original programs, the numbers that the
   detector wrote, or a physical limit.
2. One command makes each result in `results/`.
3. At the end of the step, update [solution.md](solution.md), `README.md` and the
   [term list](learning/term_list.md).
4. A choice that changes the plan goes to Ondřej as its own question, when its step starts.

## Overview

| step | we build | input | output | check that is not us |
|:--|:--|:--|:--|:--|
| S1 | a reader for the text table and a writer for `.dat` | `task1` | `results/task1.dat` | the Q that the detector wrote: H / D = Q in every row |
| S2 | the plots | `results/task1.dat` | a map, the dose rate and the dose equivalent rate over time | the dose rate follows the altitude |
| S4 | a runner for the DOS programs | the three binary files | the outputs of the original programs. For `E1906211.222`: the cumulative dose over time and one merged spectrum | the original programs |
| S5 | our own decoder for the binary files | the three binary files | dose rate, dose equivalent rate, merged spectrum, cumulative high-LET dose | the S4 outputs, value for value |
| S3 | a fault finder with corrections | `task1`, `spectra_*.dat` | flags, corrected data, plots before and after | physical limits, and faults that we plant in clean data |

## S1: read `task1`, write `.dat`

**Goal.** One command turns a text table of `HWK2DAT.EXE` into a `.dat` file in the format
of `example.dat`.

**Input.** `assignments/2/task1`, 844 lines of UTF-8 text:

| lines | content |
|:--|:--|
| 1–182 | header: the settings of the detector and two Q tables |
| 183–184 | the column names, split over two lines |
| 185–844 | 660 data rows, about one per minute, 41 fields each |

**Output.** `results/task1.dat`: one line per data row, under the header line of
`example.dat`:

```text
# time [UTC], latitude [deg], longitude [deg], altitude [m], dose_rate [uGy/h], dose_equivalent_rate [uSv/h]
```

**Field map.** Field numbers count from 1 in a data row.

| output column | fields | rule |
|:--|:--|:--|
| time [UTC] | 2, 1 | `20JAN05` and `3:00:11` → `2005-01-20T03:00:11` |
| latitude [deg] | 14, 15 | `N` → +, `S` → − |
| longitude [deg] | 16, 17 | `E` → +, `W` → − |
| altitude [m] | 18 | as written |
| dose_rate [uGy/h] | 25, 26 | the dose of the row in µGy, divided by the time that the row covers, in h |
| dose_equivalent_rate [uSv/h] | 29, 30 | the same, in µSv |

**Traps in the data.** All ✔.

1. The column names have 39 fields, but the data rows have 41: two empty fields follow the
   gamma counts. So the reader reads by position, not by name.
2. The unit can change from row to row. 23 rows give the dose equivalent in `µSv`, the
   others in `nSv`. The values are right: `1.033 µSv` = 48.27 nGy × Q 21.41. So the reader
   reads the unit of each row.
3. In all 614 rows with a GPS fix, the local time equals the GPS time. So the local time is
   UTC.
4. 46 rows have no GPS fix (`Only2Sat`). Their position fields are empty, but their dose is
   valid.
5. The rows are 42 to 64 s apart, not exactly 60 s.
6. Faults stay in the output: the fix at `0,0,0` and the `W` flag east of Greenwich. S1
   writes what the file says. S3 finds and fixes the faults.

**Open question: which time does the dose of one row cover?** Either the time since the row
before, or one fixed minute. A probe decides it. At cruise the dose rate is steady. So if
the dose of a row grows with the gap to the row before, the first answer is right.

**Decision at the start of S1.** Ask Ondřej.

| decision | options | my pick |
|:--|:--|:--|
| how a missing position looks | `nan`, or an empty field | `nan`: a reader sees at once that the value is missing, and numpy and pandas read it |

**Code.** `hawk/table.py`, run as `uv run python -m hawk.table <in> <out>`.

**Tools.** Python 3.13 and uv, both installed. The standard library only: `csv`,
`datetime`, `argparse`, `pathlib`. pytest for the tests, with `pythonpath = ["."]` in
`pyproject.toml`, so that the tests can import `hawk`. No new packages.

**Order of work.**

1. Answer the open question above with a throwaway probe in `scratch/`.
2. Ask Ondřej the decision above.
3. Write `hawk/table.py`: read the data rows by position, convert them, write the `.dat`.
4. Write the tests: the `µSv` rows, a `W` longitude, a row without a fix, the row count.
5. Run the checks below.
6. Update `README.md`, `solution.md` and the term list.

**Checks.**

- 660 rows in, 660 rows out.
- In every row, dose_equivalent_rate / dose_rate equals the Q column (field 31), within the
  rounding of the printed numbers. This checks the units and the `µSv` rows against a
  number that the detector wrote.
- Three rows checked by hand against the raw text: the first row, a `µSv` row, and a row
  without a fix.
- In S4, the same reader must read the real `HWK2DAT.EXE` tables of the three binary files.

**Done when** one command writes `results/task1.dat`, the tests pass, and `README.md` says
how to run it.

## S2: plots of `task1`

**Goal.** One command draws three figures from `results/task1.dat`: the route on a map, the
dose rate over time, and the dose equivalent rate over time.

**Tools.** `numpy` and `matplotlib`, added with `uv add`. For the map, one decision at the
start of S2:

| option | what it gives | my pick |
|:--|:--|:--|
| `cartopy` | a static PNG with coastlines, good for the README | ✔ |
| `folium` | an interactive map in the browser | |

**Checks.**

- The dose rate rises and falls with the altitude.
- The route ends near New York, at 142 m. The raw route starts in the sea, because of the
  wrong `W` flag. This is the first view of an S3 fault.

**Done when** the figures are in `results/` and in `README.md`, with units on every axis and
the time in UTC.

## S4: the manufacturer's programs in DOSBox-X

**Goal.** One command runs `HWK2DAT.EXE` or `SPECT2.EXE` on any binary file and returns its
text output. With it, we turn `E1906211.222` into the cumulative dose over time and one
lineal energy spectrum over the full range.

**Tools.** DOSBox-X (`brew install --cask dosbox-x`). From Python: `subprocess` and
`tempfile`.

**Order of work.**

1. Install DOSBox-X.
2. Run `HWK2DAT.EXE` by hand once. Find the flags that run it with no window and then exit
   (`-silent`, `-c`, `-exit`).
3. Wrap it in Python, in `hawk/`: copy the program and the data file into an empty folder, mount the
   folder as `C:`, run the program with `>` into a file, and read the file.
4. Run both programs on all three binary files. `SPECT2.EXE` needs a start and an end time:
   take them from the first and the last row of the `HWK2DAT.EXE` table. Keep the outputs in
   `results/`: they are the reference for S5.
5. Cumulative dose: read the `HWK2DAT.EXE` table with the S1 reader, then sum the dose of
   the rows over time.
6. Spectrum: read the `SPECT2.EXE` table and merge its two parts: hi-gain below
   25.6 keV/µm, lo-gain above.
7. Write the result as `.dat`.

**Decision at S4.** Ask Ondřej: one `.dat` file with two tables, or two files, one for the
dose and one for the spectrum.

**Checks.**

- The merged spectrum has no false peak at 25.6 keV/µm.
- We expect the alpha peak near 129 keV/µm, because this is a calibration measurement. A
  peak elsewhere is a finding.
- The S1 reader reads all three `HWK2DAT.EXE` tables.

**Done when** one command makes the `.dat` of `E1906211.222` from the raw file, and the
outputs of the original programs for all three files are in `results/`.

## S5: our own decoder for the binary files

**Goal.** Python reads the binary files without the manufacturer's programs. It gives the
dose rate and the dose equivalent rate over time, one merged lineal energy spectrum, and the
cumulative dose of the events above 25.6 keV/µm. Bonus: the same for `D2103241.243`, and a
comparison of the two detectors.

**Tools.** Python and `numpy`. No new tools.

**Order of work.**

1. A record reader: type, run id, sequence number, length, checksum, payload. It checks
   every checksum. ✔ The probe parsed every byte of the three files this way.
2. A decoder for each record type: text, the values per minute, and the spectra (256 + 1024
   channels, packed).
3. Dose numbers from the spectra: $D = k \sum n_i y_i$, $H = k \sum n_i y_i Q(y_i)$,
   $Q = H / D$.
4. The high-LET dose: the same sum over $y_i > 25.6$ keV/µm only, summed over time.
5. Bonus: decode the other format version of the `D` file. Compare the two detectors minute
   by minute on the same flights.

**Checks.**

- Our values per minute equal the `HWK2DAT.EXE` table of the same file.
- Our summed spectrum equals the `SPECT2.EXE` table, channel for channel. Counts are whole
  numbers, so the match must be exact.
- Our dose from the spectra matches the dose that the detector wrote. The probe found 0.5 %
  in the calibration file, but 6–18 % in the flight files. So one factor is still unknown:
  find it.

**Done when** one command makes every S5 output from a raw file, and the checks pass.

## S3: faults in `task1` and their corrections

**Goal.** One command finds the problem sections of `task1`, applies one correction per
kind of fault, and draws the original and the corrected data side by side.

**Method, for each fault:**

1. a test that finds it,
2. a physical reason why it is a fault,
3. a correction, automatic where possible,
4. a flag in the output that says what changed and why.

**Leads.** They are leads, not facts.

| lead | sign in the data | first idea for the fix |
|:--|:--|:--|
| `W` flag east of Greenwich | ✔ all 614 fixes say `W`. The longitude moves toward 0° and then turns back | flip the sign before the route crosses 0° |
| fix at `0,0,0` | ✔ one row, 3:12:19, far from the fixes around it | drop it and fill the gap |
| rows without a fix | ✔ 46 rows with empty position fields | fill along the great circle, and flag the rows |
| altitude jumps | the probe said up to 840 m. ✔ The largest step between two real fixes is 554 m, in the descent at 10:24:40. Weak lead | none, if the recheck holds |
| HV drop | ✔ 51 rows at −729 to −731 V from 6:54 to 7:44. The setpoint is −735 V. In `spectra_voltage_dependence.dat` the alpha peak moves 1.5 keV/µm per 10 V near 730 V, and sits at 129.0 keV/µm at 760 V | the 15 % per keV/µm rule of the task text |
| temperature | ✔ 29–33 °C from 7:04 to 7:17, then 20 °C from 7:18 to 7:23, else 22–24 °C. The last 233 rows all read 23 °C | estimate the shift from `spectra_tem_dependence.dat` |
| the dose event | ✔ Q rises from 6:42. The dose per row goes from about 2.7 to 87.6 nGy, Q up to 22, and the gamma counts stay flat. GLE 69 began at about 06:48 UTC. The HV drop and the temperature spike fall inside the event | decide from the data: a burst from the Sun, or the alpha source |

**Checks.**

- Physical limits: the speed and the climb rate of an airliner.
- Plant each fault into clean data from S5. The finder must find it, and the fix must undo
  it.

**Done when** each fault has its test, reason, fix and flag, and one figure shows the data
before and after.

## Extras

Each extra needs Ondřej's OK first.

- Model comparison: run PARMA, the model inside EXPACS, along the route of `task1`, and
  compare it with the measured dose rate. The task text names EXPACS. A human must accept
  its conditions of use before the download.
- An interactive map of the route, in the browser.
- One command that rebuilds every result from the raw files.

## Steps only a human can do

- Install DOSBox-X before S4.
- For the model comparison: accept the conditions of use of EXPACS and download it.
- Stage, commit and push, and merge into `main` before Sat 5 Dec 23:59.
- If we reach the finals: the talk as PDF before Sun 6 Dec 23:59. The final is on Mon 7 Dec:
  a 5 min talk and 5 min of questions.

## Write-up

Part of every step, not only of the end:

- `README.md`: what it does, how to install and run it, the structure of the repository,
  and how the code works.
- [solution.md](solution.md): the method, by the [spec rules](spec_rules.md).
- The [term list](learning/term_list.md): each term, once it is settled.
- `AI_USE.md`: which AI tools we used, for what, and how.
