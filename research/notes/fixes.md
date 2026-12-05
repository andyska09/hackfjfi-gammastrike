# Fixes before the submission

State of 5 Dec 2026, 16:21. Each task has three fixes, the heaviest first. The to-dos that belong to no fix
follow under `# TODOS`, and the ideas from the branches of the team under `# FROM THE TEAM BRANCHES`.

## S1: conversion

1. **The dose rate does not hold the dead time factor.** [table.py](../../hawk/table.py) reads the factor and
   writes it in the full form, but does not use it. In `task1` this is 0.3 % at most. In `E1906211.222` the
   factor is about 2, so the rates are half of the real ones.
2. **The one check proves only three columns.** H / D = Q tests the dose, the dose equivalent and Q. No check
   tests the position, the altitude, the voltage, the temperature or the counts. The guarantor warned about
   this: a value in the wrong column still looks fine.
3. **The header says `time [UTC]` for every file.** The time is the clock of the detector. For `task1` the
   date of GLE 69 fits. For another file it can be wrong: the clock of `E0001011.200` is 21 years off.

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
2. **The dose correction has no limit.** [corrections.py:141](../../hawk/corrections.py#L141) computes
   `scale = 1 + 0.15 * shift`, and the dose is divided by it. At 67 V below the setpoint the scale is zero.
   With the HV fault of `E1906211.222`, 284 V, the dose turns negative. This is read from the formula, not
   run.
3. **The correction is largest where we can prove it least.** The voltage section (52 data rows) and the
   temperature section (21 data rows) lie inside the dose event. The correction lifts the peak by up to
   13.7 %. But where we can test it, the dose in `task1` does not react to the voltage or to the temperature:
   the gamma dose stays flat, and the first data row at −760 V reads like the data rows after it. So the dose
   correction rests on the 15 % rule of the task text alone. The dose event also has two views: GLE 69, or
   the alpha source ([task_choice.md](literature/task_choice.md)).

## S4: DOS programs

1. **The one spectrum mixes two states of the detector.** In
   [E1906211.png](../../results/4_dos_programs/E1906211.png), 6 of the 8 data rows lie in the voltage fault.
   The fault makes each event look smaller: lower HV, lower gain, smaller $y$. Open: one spectrum before the
   HV drop at 12:27 and one after it.
2. **The $y \cdot d(y)$ panel has a false spike.** It is 0.32 high at the last lo-gain channel, near
   1535 keV/µm, and a few events make it. The counts also rise again from about 1000 keV/µm up, and nothing
   explains that. Open, Ondřej decides: the plot with grouped channels.
3. **The program names only the macOS install.** [dos.py:54](../../hawk/dos.py#L54) stops with
   `brew install dosbox-x`. A jury member on Linux or Windows gets no help.

## S5: decoder

1. **The burst is not marked, and it changes the results.** In
   [E0001011.png](../../results/5_decoder/E0001011.png), five data rows near 17:46 add about 1.5 of the
   4.56 µGy. In [comparison.png](../../results/5_decoder/comparison.png) they add a step of about 0.03 µGy to
   the cumulative high-LET dose of 0.298 µGy. Both numbers are read from the figures. The burst is probably
   not radiation: its largest data row holds 57,482 events, and the other detector on the flight counts 549
   events in the data row that pairs with it.
2. **The decoder does not check the checksum of a record.** [binary.py](../../hawk/binary.py) only writes a
   checksum, for the records that it changes. A damaged record passes without a message.
3. **The two cumulative doses differ, with no word why.** The dose as written ends at 4.6 µGy, and the dose
   from the spectra at 3.6 µGy, about a fifth lower. The detector adds dose below 10 keV/µm, and we do not
   know its rule (to-do 7). The figure does not say so.

# TODOS

Sorted by importance. A fix from the list above is not repeated here.

1. **One command that rebuilds every result from the raw files.** Then run the full test suite: it never ran
   as a whole. `pylint` is not installed.
   - No command makes the three files of `tests/reference/`. They are real outputs of `SPECT2.EXE`, from one
     DOSBox-X call with the flags of `hawk/dos.py` and these DOS lines:

     ```
     SPECT2 l 21jun19 00:00 21jun19 23:59 E1906211.222>LWHOLE.SP2
     SPECT2 t 21jun19 12:25 21jun19 12:28 E1906211.222>TPART.SP2
     SPECT2 l 21jun19 12:25 21jun19 12:28 E1906211.222>LPART.SP2
     ```
2. **Fix the graphs of S4 and S5.** Ondřej wrote this to-do and did not say what is wrong. The fixes of S4 and
   S5 above name the faults that the agent saw.
2.1. **3D replay of the flight** We replay the plane flying from one city to another on the globe, it will have a popup with the values so can see how they change, the outline of the text box will be the color of the dose they incur, so during the flight it will change. This just for fun demonstration purposes.
3. **Check the facts from the web search against their sources,** before the README cites them: the size of
   the sphere, the dead time rule and the versions of the Hawk. One sub-agent found them. Only the dose
   formula is checked, in `research/papers/green1999.md`.
4. **Remove the extra files from `results/4_dos_programs/`.** It holds five files for each of the three
   binary files. The task asks for `E1906211.222`. Of `E0001011` and `D2103241`, only `.hw2` and `.sp2` are
   needed, as the DOS reference of `tests/test_decoder.py`. Ondřej decides: keep only these, or move them to
   `tests/reference/`.
5. **Three things that were proposed and not built:** a $y \cdot d(y)$ panel in the S5 figure, a test of $k$
   against the written dose above 10 keV/µm, and a test for a damaged file. A new test of S5 needs Ondřej's
   yes.
6. **Improvements of S5.** They wait for Ondřej's word.
   - Label the lo-gain channels with their real width.
   - Give the dose with the dead time factor, next to the dose as written. The factor follows
     $1 / (1 - \text{rate} \cdot \tau)$ with $\tau$ = 64 µs. The probes are in `scratch/s4/`.
   - Give the dose of each step of 4 s from the short records, as its own file. It needs a note: the proof
     holds in the lab file only.
7. **Find the rule by which the detector adds dose below 10 keV/µm.** Above 10 keV/µm the written dose is
   $k \sum n_i y_i$, within 0.5 % in both E files. Below it the detector writes more: 3 % more in
   `E1906211.222`, 31 % more in `E0001011.200`, 59 % more in `D2103241.243`. The extra changes from minute to
   minute. With the rule, the dose of the spectra equals the written dose in every minute. The probe:
   `PYTHONPATH=. uv run python scratch/s5/k_probe.py E0001011.200`.
   - The papers: Meier et al. 2016, section 2.1, say that the Hawk records no event below 0.3 keV/µm, and
     that in the Hawk 2 "a function extrapolates the LET spectrum to zero". Taylor et al. 2002 say that the
     prototype fills the part below 0.4 keV/µm with a straight line. No paper gives the function.

   What to try:
   1. For each minute, take the extra: the written gamma dose minus $k \sum n_i y_i$ below 10 keV/µm. Test
      simple rules against it: a straight line from zero to the first channels, a flat line with the height
      of the first channels, a fixed dose per count. The detector writes four digits, so the right rule fits
      every minute to the last digit. There are 787 minutes with three kinds of spectra.
   2. Use `E1906211.222` as the control: its extra is only 3 %.
   3. Check the dose equivalent the same way. Below 10 keV/µm, Q is 1. So $H - D$ holds only the part above
      10 keV/µm: $H - D = k \sum n_i y_i (Q_i - 1)$, with the Q table of the header. This tests $k$ and the
      Q table with no extra dose in the way.
   4. `Adjustment Constant 0.7860` stands in every header, and nothing explains it. A guess, not tested: it
      plays a role here.
8. **Explore the short records.** Their facts are in the section "The hidden records" of
    [dos_programs.md](literature/dos_programs.md). One more fact: in `D2103241.243` the 15 values of a normal
    minute sum to our own sum from the spectrum, with a ratio of 1.01. But over the whole file they reach the
    written dose, which is 47 % above our sum. So the extra dose of to-do 7 comes in a few steps, in lumps,
    and the short records show when. The probes are `scratch/s5/hidden_probe.py` and
    `scratch/s5/hidden_proof.py`.

    What to try:
    1. Draw the values of some minutes over time, next to the dose of their data rows. Find the steps that
       carry the lumps.
    2. A flight minute has only a few events per step. So a small value is the dose of one event. Divide the
       values by $k$: if the result looks like the low end of the spectrum, a plain step holds $k \sum y$ and
       no extra.
    3. Count the steps with $w$ = 0. They exist in both flight files. A guess: a step without an event.
    4. Check the timing: 15 steps per data row, but the data rows are 56 to 65 s apart.
    5. Draw the burst of `E0001011.200` with these steps.
9. **Explain `Alpha SetChn 98`.** The header of each table says it, and the detector writes `Cal. Adj.` =
    estimated channel / 98. With 1.5 keV/µm per lo-gain channel, channel 98 is 147 keV/µm, not the
    129 keV/µm of the task text. 129 / 98 = 1.316 keV/µm per channel. `D2103241.243` says
    `Alpha SetChn 155`, with 1.0 keV/µm per channel.
10. **A lead for S3 that is not used: the real HV fault of `E1906211.222`.**
    - Its look: the HV falls, the dose halves (70 → 34 µGy per minute), H falls to a third, Q falls
      (3.1 → 2.4), and the gamma counts almost double.
    - The error codes: `H-` or `H+` comes with an HV error. `N1` comes with "Hi Count <> Lo Count".
    - A lag of one data row: the HV reads −438 V one data row before the dose drops.
    - Not usable: a "% dose per volt" number, because the HV jumps inside a minute and the data row gives one
      reading.

11. **Write `README.md` and `AI_USE.md`.** They hold 6 and 3 lines. The task text says that the documentation
    counts more than the numbers. The README must also say:
    - S1 and S3: the answer of the guarantor on the GPS data of `task1`. It is in `notes.local.md`.
    - S3: both views of the dose event, and what fix 3 of S3 says about the dose correction.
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
12. **Merge `ondrej` into `main` before 23:59.** `main` is 21 commits behind, and only `main` counts.

# FROM THE TEAM BRANCHES

The top 3 ideas of `origin/patrik` and of `origin/third_iteration` that `ondrej` does not have, from a study of
5 Dec 2026. A path under a branch is a path in that branch. Copies of both branches are in
`scratch/branch_patrik/` and `scratch/branch_third/`.

## `origin/patrik`

1. **One command that rebuilds everything.** `hawk all` in `hawk/cli.py:150-178` runs 12 steps and stops at the
   first failure. `--offline` skips the steps that need the network. It ran in 21 s and wrote 39 files. For us:
   about 35 lines in a new `hawk/__main__.py` that calls our `process()` functions. Without DOSBox-X it skips S4
   and says how to install it. It closes to-do 1. `third_iteration` has the same idea.
2. **PARMA along the route.** PARMA is the model inside EXPACS. `hawk/external.py:90-135` downloads
   `parma_cpp.zip` from JAEA, checks its SHA-256 hash and compiles it with the 58 lines of
   `hawk/parma_driver.cpp`. `hawk/flight.py:189-249` plots the model against the measured dose rate. A first run
   took 31 s. At cruise the model gives 6.71 µSv/h and `task1` gives 0.181 µSv/h, 35 times less. For us: about
   100 lines of Python and 58 of C++. It needs a C++ compiler and the network on the first run, and must skip
   itself without them. Use the real GPS fixes only, not the guessed ends of Patrik's track. The figure needs a
   clear word on the gap of 35 times. It closes fix 2 of S2. Not run again by the main agent.
3. **Counting error of the high-LET dose.** `hawk/spectrum.py:134`. A dose from few events is uncertain, and
   the counting error says by how much. Ours becomes 298 nGy ± 8.4 % for `E0001011.200` and 320 nGy ± 8.7 % for
   `D2103241.243`. So the gap of 7 % between the two detectors of the bonus lies inside the error. For us: about
   3 lines.

## `origin/third_iteration`

1. **The error messages of the detector.** The binary file holds `[ERROR]` texts after the first data row.
   `HWK2DAT.EXE` drops them, and so does our copy. `hawk/binary.py:235-247` keeps each one with the data row of
   its minute. `E0001011.200` says `[ERROR] Main Tepc Chamber` in the first minute of the burst, 17:42:20.
   `E1906211.222` says `HV 284 V from setpoint` and 6 more HV errors from 12:26 to 12:32, and twice
   `Hi Count <> Lo Count`. So the detector names the burst and the HV fault itself. For us: about 20 lines in
   `binary.py` and in the two figures. It helps fix 1 of S5 and fix 1 of S4. `patrik` has the same idea. No
   source says what "Main Tepc Chamber" means.
2. **The rules of the detector as fault checks.** `hawk/verify.py:330-362` tests four rules: the gamma dose is
   never above the dose; Q is never below 1; a data row with no event above the gamma cutoff has the same dose,
   gamma dose and dose equivalent; the dose above the cutoff is at least $k$ times 10 keV/µm for each event
   there. None of the 787 data rows of the three binary files breaks a rule. `task1` breaks them in 278, 30, 587
   and 69 of its 660 data rows. In the dose event, 58 of 62 data rows hold less dose than their events must
   leave. For us: about 20 lines in [corrections.py](../../hawk/corrections.py). The third rule hits most of the
   file, so it is one section for the whole file. It closes fix 1 of S3 and helps fix 3. `patrik` has the same
   idea.
3. **The 15 % rule only where the spectra cover it.** `hawk/shift_rule.py:21-23` and `hawk/faults.py:201-216`.
   The spectra of the organizers cover 700 to 800 V and 5 to 35 °C. Outside this range the branch marks the data
   row and does not correct it. Our correction has no limit: `--correct` on `results/4_dos_programs/E1906211.hw2`
   writes −2892 µGy/h at 12:27. For us: about 6 lines in [corrections.py](../../hawk/corrections.py). It closes
   fix 2 of S3.