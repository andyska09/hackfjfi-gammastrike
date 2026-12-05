# Roadmap: Task 2, Aviation Microdosimetry

`S1` to `S5` are the sub-tasks of [ASSIGNMENT.md](../../assignments/2/ASSIGNMENT.md), in the
order we do them. S3 comes after S4 and S5, so that it starts with full knowledge of the
real data. The first probes of the data are in [task_choice.md](literature/task_choice.md).

## Rules

- We cannot ask the guarantor. The data answers each open question.
- One command makes each result in `results/`.
- `results/` has one folder per task of ASSIGNMENT.md: `1_conversion`, `2_plots`, `3_corrections`,
  `4_dos_programs`, `5_decoder`.

## Steps

| step | check that is not us |
|:--|:--|
| S1: `task1` → `.dat` | in every row, H / D equals the Q that the detector wrote |
| S2: the map, the dose rate and the dose equivalent rate over time (first draft done) | the dose rate follows the altitude |
| S4: `E1906211.222` through the DOS programs | the alpha peak sits at 129 keV/µm |
| S5: our own decoder for the binary files | the S4 outputs, value for value |
| S3: faults in `task1` and their corrections | the speed and the climb rate of an airliner, and faults that we plant into clean S5 data |

## S2: plots

**Status:** first draft done in `hawk/plots.py`. It still needs fixes.

- Ask Ondřej at the start: the map with `cartopy` (a static PNG for the README, my pick) or
  with `folium` (an interactive map in the browser).
- The raw route starts in the sea, because of the wrong `W` flag (see S3). It ends near New
  York, at 142 m.

## S4: the DOS programs in DOSBox-X

- Ondřej installs DOSBox-X first: `brew install dosbox-x`.
- Run both programs on all three binary files. Keep the outputs in `results/4_dos_programs/`: they are the
  reference for S5. Give `SPECT2.EXE` the times of the first and the last row of the
  `HWK2DAT.EXE` table as its start and end.
- Cumulative dose: read the `HWK2DAT.EXE` table with the S1 reader, and sum the dose over
  time. The S1 reader must read the tables of all three files.
- Spectrum: merge the two spectra of `SPECT2.EXE`: hi-gain below 25.6 keV/µm, lo-gain from
  25.6 keV/µm up. The merged spectrum has no peak at 25.6 keV/µm.
- Ask Ondřej at the start: one `.dat` file with two tables, or two files.

## S5: our decoder

1. Read the records: type, run id, sequence number, length, checksum and payload. Check every
   checksum.
2. Decode each record type: text, the values per minute, and the spectra (256 + 1024
   channels, packed).
3. Compute the dose from the spectra: $D = k \sum n_i y_i$ and $H = k \sum n_i y_i Q(y_i)$.
   The high-LET dose is the same sum over $y_i > 25.6$ keV/µm only. $D$ must equal the dose
   that the detector wrote, but the probes left one factor unknown: find it.
4. Bonus: the same for `D2103241.243`, which writes another version of the format.

## S3: faults

**Status:** started early. `hawk/corrections.py` corrects the zero fix and the `W` flag.

Each fault gets a test that finds it, a physical reason, a correction (automatic where
possible), and a flag in the output.

These are leads, not yet faults. We checked each sign in the data again on 4 Dec.

| lead | sign in the data | first idea for the fix |
|:--|:--|:--|
| `W` flag east of Greenwich | all 614 fixes say `W`. The longitude moves toward 0° and then turns back | flip the sign before the route crosses 0° |
| fix at `0,0,0` | one row, 3:12:19, far from the fixes around it | drop it and fill the gap |
| rows without a fix | 46 rows with empty position fields | fill along the great circle, and flag the rows |
| altitude jumps | the largest step between two real fixes is 554 m, at 10:24:40 in the descent. The probe said 840 m | none: a weak lead |
| HV drop | 51 rows at −729 to −731 V from 6:54 to 7:44. The setpoint is −735 V. In `spectra_voltage_dependence.dat` the alpha peak moves 1.5 keV/µm per 10 V near 730 V, and sits at 129.0 keV/µm at 760 V | the 15 % per keV/µm rule of the task text |
| temperature | 29–33 °C from 7:04 to 7:17, then 20 °C from 7:18 to 7:23, else 22–24 °C. The last 233 rows all read 23 °C | estimate the shift from `spectra_tem_dependence.dat` |
| the dose event | from 6:42 the dose per row rises from about 2.7 to 87.6 nGy, and Q to 22. The gamma counts stay flat. GLE 69 began at about 06:48 UTC. The HV drop and the temperature spike fall inside the event | a burst from the Sun, or the alpha source? |

## Extras

- PARMA, the model inside EXPACS, along the route of `task1`, against the measured dose rate.
  Ondřej must accept the EXPACS conditions of use before the download.
- An interactive map of the route.
- One command that rebuilds every result from the raw files.
