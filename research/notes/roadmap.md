# Roadmap: Task 2, Aviation Microdosimetry

`S1` to `S5` are the sub-tasks of [ASSIGNMENT.md](../../assignments/2/ASSIGNMENT.md). The
table of steps gives the order we do them. S3 comes before S4 and S5: `task1` is synthetic,
so the binary files say nothing about its faults. The first probes of the data are in
[task_choice.md](literature/task_choice.md).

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
| S3: faults in `task1` and their corrections | real GPS fixes that we hide and fill again, the straight line through the positions of the alpha peak, and a fault that we plant into clean rows of `task1` |
| S4: `E1906211.222` through the DOS programs | the merged spectrum holds the total counts and the gamma counts that the detector wrote |
| S5: our own decoder for the binary files | the S4 outputs, value for value |

## S2: plots

**Status:** first draft done in `hawk/plots.py`. It still needs fixes.

- Ask Ondřej at the start: the map with `cartopy` (a static PNG for the README, my pick) or
  with `folium` (an interactive map in the browser).
- The raw route starts in the sea, because of the wrong `W` flag (see S3). It ends near New
  York, at 142 m.

## S4: the DOS programs in DOSBox-X

**Status:** built for `E1906211.222`. `hawk/dos.py` runs both programs in DOSBox-X and writes the five
files of `results/4_dos_programs/`. The method is in [solution.md](solution.md).

- The command needs DOSBox-X on the machine: `brew install dosbox-x`.
- The file has no alpha peak, so the check is a count check.
- The other two binary files come with S5: their outputs are the reference for S5. In `D2103241.243` the
  lo-gain sits about 9 keV/µm above the hi-gain, so the join of S4 does not fit it.
- After S5 and the README: one spectrum before the HV drop at 12:27 and one after it.
- Open: the plot of $y \cdot d(y)$ shows each channel. Ondřej decides on the real plot if the channels get
  grouped.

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

**Status:** built. `hawk/table.py --correct` runs the corrections of `hawk/corrections.py`, and
`hawk/spectra.py` measures the shift of the alpha peak. The method is in
[solution.md](solution.md).

| lead | outcome |
|:--|:--|
| `W` flag east of Greenwich | corrected: the longitude of 35 fixes is flipped |
| fix at `0,0,0` | corrected: the fix is removed |
| rows without a fix | 46 rows in 8 gaps. The 29 rows between two fixes are filled along the great circle. The rows at the start and at the end stay empty |
| altitude jumps | no fault: the step of 554 m at 10:24:40 is the first fix after a gap of 17 rows |
| HV drop | corrected: 52 rows at −729 to −732 V and the first row at −760 V, against the setpoint of −735 V. The alpha peak moves 0.100 keV/µm per V |
| temperature | corrected: 21 rows from 7:03 to 7:23. The alpha peak moves −0.030 keV/µm per °C. The 233 rows of exactly 23 °C from 10:07:30 are in the list of sections, without a correction |
| the dose event | kept. It fits GLE 69 in date, time and place. But Q of 22 and the flat gamma counts fit the alpha source better. The README must give both views |
| speed of the route | in the list of sections, without a correction: 46 rows from 7:13 to 7:58 move faster than 1200 km/h (about 2400 km/h). After 8:00 the route moves at about 310 km/h, and no test finds that |
| stuck voltage | in the list of sections, without a correction: 68 rows of exactly −735 V from 11:15:34 |
| dead time | no fault: the correction is 1.003 in two windows (9:24 to 10:08 and 11:29 to 11:50), and the dose there follows the altitude |

Open:

- Where we can test it, the dose in `task1` does not react to the voltage or to the
  temperature: the gamma dose stays flat, and the first row at −760 V reads like the rows
  after it. The dose correction rests on the 15 % rule of the task text. The README must say
  so.

## Extras

- PARMA, the model inside EXPACS, along the route of `task1`, against the measured dose rate.
  Ondřej must accept the EXPACS conditions of use before the download.
- An interactive map of the route.
- One command that rebuilds every result from the raw files.
