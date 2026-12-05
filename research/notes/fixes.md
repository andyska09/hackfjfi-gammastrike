# Fixes before the submission

State of 5 Dec 2026, 22:30. Each task has its open fixes, the heaviest first. The to-dos that belong to no fix
follow under `# TODOS`, and the ideas from the branches of the team under `# FROM THE TEAM BRANCHES`.

## S1: conversion

1. **The dose rate does not hold the dead time factor.** [table.py](../../hawk/formats/table.py) reads the factor and
   writes it in the full form, but does not use it. In `task1` this is 0.3 % at most. In `E1906211.222` the
   factor is about 2, so the rates are half of the real ones.
2. **The one check proves only three columns.** H / D = Q tests the dose, the dose equivalent and Q. No check
   tests the position, the altitude, the voltage, the temperature or the counts. The guarantor warned about
   this: a value in the wrong column still looks fine.

## S2: plots

1. **The map in `results/2_plots/` shows the raw route.** In
   [task1_simple_map.png](../../results/2_plots/task1_simple_map.png) the zero fix at 0°, 0° is the start
   point "03:12 UTC" near Africa, and it stretches the map. The real start lies in the sea. The figure does
   not say that the corrected map is in `results/3_corrections/`.
2. **The dose rate rises only 1.7 times from the ground to 11 km.** The
   [dashboard](../../results/2_plots/task1_simple_dashboard.png) shows 0.10 to 0.17 µGy/h. The explainer says
   about 100 times. The check ρ = 0.94 passes anyway, so it proves little. EXPACS gives the number from
   outside: it computes the dose rate of cosmic radiation for a place, an altitude and a date. The task text
   names it.
3. **The animation of the flight is not built.** The interactive globe is there already, so this is the
   lightest of the three.

## S3: corrections

1. **Impossible values are not in the list of sections.** In
   [task1_full.dat](../../results/3_corrections/task1_full.dat), 278 of the 660 data rows have a gamma dose
   above the dose, by up to 4 %. In 31 data rows the dose equivalent is below the dose, so Q is below 1. The
   gamma dose is a part of the dose, and Q is never below 1.
2. **The dose correction has no limit.** [corrections.py:141](../../hawk/analysis/corrections.py#L141) computes
   `scale = 1 + 0.15 * shift`, and the dose is divided by it. At 67 V below the setpoint the scale is zero.
   With the HV fault of `E1906211.222`, 284 V, the dose turns negative. This is read from the formula, not
   run.
3. **The correction is largest where we can prove it least.** The voltage section (52 data rows) and the
   temperature section (21 data rows) lie inside the dose event. The correction lifts the peak by up to
   13.7 %. But where we can test it, the dose in `task1` does not react to the voltage or to the temperature:
   the gamma dose stays flat, and the first data row at −760 V reads like the data rows after it. So the dose
   correction rests on the 15 % rule of the task text alone. The dose event also has two views: GLE 69, or
   the alpha source ([task_choice.md](literature/task_choice.md)).

## S5: decoder

1. **The fair comparison of the two detectors does not use one band.** The figure pairs the minutes and drops
   the bursts, but each detector starts at its own channel edge: 25.5 and 26.0 keV/µm. With 27.0 keV/µm, an
   edge of both, the gap is 18 % and not 16 %.
2. **The decoder drops the `[ERROR]` texts and the error codes.** The text `[ERROR] Main Tepc Chamber` marks
   the start of the burst, and the outputs do not show it.
3. **The lo-gain scale reads possibly 5 to 10 % too high.** The proton edge lies at 150 keV/µm in both flight
   files, and the papers give 136 to 142.5 keV/µm. Then both high-LET doses are 8 to 16 % lower. The outputs
   do not say this.
4. **The ratio of the two detectors differs between the two high-dose parts of the flight files:**
   1.47 ± 0.25 and 0.84 ± 0.22. Nothing explains that.

The proof of each number is in [01_high_let_dose.md](experiment_logs/01_high_let_dose.md).

# TODOS

Sorted by importance. A fix from the list above is not repeated here.

1. **No command makes the three files of `tests/reference/`.** `uv run python -m hawk.all` rebuilds every
   file of `results/`, but not these. They are real outputs of `SPECT2.EXE`, from one DOSBox-X call with the
   flags of `hawk/dos.py` and these DOS lines:

   ```
   SPECT2 l 21jun19 00:00 21jun19 23:59 E1906211.222>LWHOLE.SP2
   SPECT2 t 21jun19 12:25 21jun19 12:28 E1906211.222>TPART.SP2
   SPECT2 l 21jun19 12:25 21jun19 12:28 E1906211.222>LPART.SP2
   ```

   `pylint` is not installed.
2. **Fix the graphs of S4 and S5.** Ondřej wrote this to-do and did not say what is wrong.
2.1. **3D replay of the flight** We replay the plane flying from one city to another on the globe, it will have a popup with the values so can see how they change, the outline of the text box will be the color of the dose they incur, so during the flight it will change. This just for fun demonstration purposes.
3. **Check the size of the sphere against its source,** before the README cites it. The data sheet says
   12.5 cm, and that gives our $k$ = 13.06 pGy. The detector's own sums use 13.2048 pGy, which fits 12.43 cm.
   The other facts from the web search are checked now: the dose formula in `research/papers/green1999.md`,
   the dead time rule against the factor that the detector wrote ($\tau$ = 64.0002 µs, a test), and the
   versions of the Hawk in the headers of the binary files (`Hawk2 2.11 15Aug05` and `Hawk 2.20 05Aug02`).
4. **Remove the extra files from `results/4_dos_programs/`.** It holds five files for each of the three
   binary files. The task asks for `E1906211.222`. Of `E0001011` and `D2103241`, only `.hw2` and `.sp2` are
   needed, as the DOS reference of `tests/test_decoder.py`. Ondřej decides: keep only these, or move them to
   `tests/reference/`.
5. **One thing that was proposed and not built:** a $y \cdot d(y)$ panel in the S5 figure.
6. **Improvements of S5.** They wait for Ondřej's word.
   - Label the lo-gain channels with their real width.
   - Give the dose with the dead time factor, next to the dose as written. The factor follows
     $1 / (1 - \text{rate} \cdot \tau)$ with $\tau$ = 64.0002 µs.
   - Give the dose of each step of 4 s from the short records, as its own file. A step holds the dose as the
     detector sums it, with its fill below 1 keV/µm.
7. **Explain `Alpha SetChn 98` and `Adjustment Constant 0.7860`.** The header of each table says them.
   - The detector writes `Cal. Adj.` = estimated channel / 98. With 1.5 keV/µm per lo-gain channel,
     channel 98 is 147 keV/µm, not the 129 keV/µm of the task text. `D2103241.243` says `Alpha SetChn 155`,
     with 1.0 keV/µm per channel.
   - The detector's own sums use 1.5 and 1.0 keV/µm per channel, and the proton edge lies at 150 keV/µm on
     this scale. So the 129 keV/µm of the task text does not fit the files. A file with the alpha source
     open settles it. None of the three files has an alpha peak.
   - The constant 0.7860 plays no role in the dose that the detector adds below 1 keV/µm: the plain sum
     divided by 0.7860 fits 1 of 390 data rows.
8. **A lead for S3 that is not used: the real HV fault of `E1906211.222`.**
    - Its look: the HV falls, the dose halves (70 → 34 µGy per minute), H falls to a third, Q falls
      (3.1 → 2.4), and the gamma counts almost double.
    - The error codes: `H-` or `H+` comes with an HV error. `N1` comes with "Hi Count <> Lo Count".
    - A lag of one data row: the HV reads −438 V one data row before the dose drops.
    - Not usable: a "% dose per volt" number, because the HV jumps inside a minute and the data row gives one
      reading.

9. **Write `README.md` and `AI_USE.md`.** They hold 6 and 3 lines. The task text says that the documentation
    counts more than the numbers. The README must also say:
    - S1 and S3: the answer of the guarantor on the GPS data of `task1`. It is in `notes.local.md`.
    - S3: both views of the dose event, and what fix 3 of S3 says about the dose correction.
    - S5: the results and their proofs. They are in
      [01_high_let_dose.md](experiment_logs/01_high_let_dose.md).
    - S4: the points below. They are in no other file.
      - The command opens no window and takes about 3 s.
      - The real table of `HWK2DAT.EXE` has 39 fields against the 41 of `task1`, and the units `uG` and `uS`.
      - The ninth data row is left out. The file ends in the middle of a minute, so this data row has no dose.
      - The file has no GPS time, so nobody knows the time zone of the detector clock.
      - Dead time: the source is so strong that the detector misses half of the events. The sum is 389 µGy as
        written, and 804 µGy with the dead time factor.
      - The HV fault: from 12:26 the high voltage is up to 284 V from its setpoint, and the dose per minute
        halves at 12:27. We mark it and do not correct it: the 15 % rule fits a shift of a few volts.
      - The join: the two MCAs agree within 5 % from 19.5 to 24.0 keV/µm. Below that the lo-gain is wrong (the
        false peak of Taylor et al.). Above it the last hi-gain channels hold up to 43 % too many events. With
        the join at 22.5 keV/µm the merged spectrum holds 0.10 % too many events, with 25.5 keV/µm it holds
        0.38 % too many. This is the rule of Green et al. 1999: the same count above the join in both MCAs.
      - The overflow channel of the hi-gain is the "unwanted peak" of the task text.
      - Two `.dat` files, not one: each file holds one table.
      - The counts rise again from about 1000 keV/µm up, and the last bin of the $y \cdot d(y)$ panel is
        0.023 high. These are 109 events of the five data rows of the HV fault, against 1 event before it.
        They are large pulses of the fault that drive the lo-gain to its limit. They are not radiation.
10. **Merge `ondrej` into `main` before 23:59.** Only `main` counts.

# FROM THE TEAM BRANCHES

The top ideas of `origin/patrik` and of `origin/third_iteration` that `ondrej` does not have, from a study of
5 Dec 2026. A path under a branch is a path in that branch. Copies of both branches are in
`scratch/branch_patrik/` and `scratch/branch_third/`.

## `origin/patrik`

1. **PARMA along the route.** PARMA is the model inside EXPACS. `hawk/external.py:90-135` downloads
   `parma_cpp.zip` from JAEA, checks its SHA-256 hash and compiles it with the 58 lines of
   `hawk/parma_driver.cpp`. `hawk/flight.py:189-249` plots the model against the measured dose rate. A first run
   took 31 s. At cruise the model gives 6.71 µSv/h and `task1` gives 0.181 µSv/h, 35 times less. For us: about
   100 lines of Python and 58 of C++. It needs a C++ compiler and the network on the first run, and must skip
   itself without them. Use the real GPS fixes only, not the guessed ends of Patrik's track. The figure needs a
   clear word on the gap of 35 times. It closes fix 2 of S2. Not run again by the main agent.

## `origin/third_iteration`

1. **The error messages of the detector.** The binary file holds `[ERROR]` texts after the first data row.
   `HWK2DAT.EXE` drops them, and so does our copy. `hawk/binary.py:235-247` keeps each one with the data row of
   its minute. `E0001011.200` says `[ERROR] Main Tepc Chamber` in the first minute of the burst, 17:42:20.
   `E1906211.222` says `HV 284 V from setpoint` and 6 more HV errors from 12:26 to 12:32, and twice
   `Hi Count <> Lo Count`. So the detector names the burst and the HV fault itself. For us: about 20 lines in
   `binary.py` and in the two figures. It closes fix 2 of S5. `patrik` has the same idea. No
   source says what "Main Tepc Chamber" means. The text marks only 1 of the 6 data rows of the burst, and
   the error code of a data row speaks about the data row before it.
2. **The rules of the detector as fault checks.** `hawk/verify.py:330-362` tests four rules: the gamma dose is
   never above the dose; Q is never below 1; a data row with no event above the gamma cutoff has the same dose,
   gamma dose and dose equivalent; the dose above the cutoff is at least $k$ times 10 keV/µm for each event
   there. None of the 787 data rows of the three binary files breaks a rule. `task1` breaks them in 278, 30, 587
   and 69 of its 660 data rows. In the dose event, 58 of 62 data rows hold less dose than their events must
   leave. For us: about 20 lines in [corrections.py](../../hawk/analysis/corrections.py). The third rule hits most of the
   file, so it is one section for the whole file. It closes fix 1 of S3 and helps fix 3. `patrik` has the same
   idea.
3. **The 15 % rule only where the spectra cover it.** `hawk/shift_rule.py:21-23` and `hawk/faults.py:201-216`.
   The spectra of the organizers cover 700 to 800 V and 5 to 35 °C. Outside this range the branch marks the data
   row and does not correct it. Our correction has no limit: `--correct` on `results/4_dos_programs/E1906211.hw2`
   writes −2892 µGy/h at 12:27. For us: about 6 lines in [corrections.py](../../hawk/analysis/corrections.py). It closes
   fix 2 of S3.