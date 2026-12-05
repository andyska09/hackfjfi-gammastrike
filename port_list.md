# Port list: `origin/4_it_tmp` → `ondrej`

Port by hand. Read their file, then edit my file. Do not use `git merge`.

- Their code is in `scratch/4_it_tmp_export/`, a copy of `origin/4_it_tmp` at commit `7e73d6e`. `git show origin/4_it_tmp:<path>` gives the same content.
- Their layout is flat (`hawk/plots.py`). My layout is `hawk/analysis/`, `hawk/figures/`, `hawk/formats/`. Rewrite each import.
- Work from the top down. The most important file is first. One line is one file: `their file` → `my file`: what to port.
- Each new figure file uses the look of `hawk/figures/style.py`. `frame()` gives a figure its title, one sentence and a source note. `panel()` gives each panel a letter and a title. `time_axis()` and `save()` set the time axis and save the figure. All colours come from one palette.
- Keep what only my code has. The lines name it.
- Do not copy their `results/`. Make the results again with `uv run python -m hawk.all` after the port.
- Three subagents checked every line against the code of both sides. They read the code. They ran nothing.
- Items 1 to 14, 17 and 18 are ported and are not in this list: the look of the figures, the dashboard and the flight GIF. The list starts at item 15.

## Decisions for Ondřej

Decided by Ondřej: my method in all four. Do not port their method.

- Item 21: their new fault finders change the corrected numbers of task 1. One exception, decided by Ondřej: `voltage_startup` is ported, with its test and its line in the spec.
- Item 31: the dose per event, `MICROGRAY_PER_COUNT_AND_KEV_PER_MICROMETRE`. Theirs is 1.32049e-5, from a fit. Mine is 1.30557e-5, from the sphere.
- Item 33: the merge of the two spectra. Theirs joins at 25.5 keV/µm and holds the exact total of events. Mine joins at 22.5 and holds the total within 0.2 %.
- Item 33: without DOSBox-X, my `hawk/all.py` skips sub-task 4. Theirs draws from the stored `.hw2` and `.sp2` files.

## The steps of `hawk/all.py`

15. `hawk/all.py` → `hawk/all.py`: mine exists and is different. Mine calls functions, theirs starts `python -m`. Do not copy. Add `write_route(flight, out / f"{dat.stem}_route.geojson")` to `plot_flight`. Add the step of items 23, 26, 28 and 35 when that item is ported. A step that reads a file needs a wrapper function, like `plot_flight`.
16. `tests/test_all.py` → same: mine exists. Port nothing. Their two tests check `(module, arguments)` pairs and `--stored`, and my `steps` has neither.

## New figures and tests of the physics

19. `hawk/table.py` → `hawk/formats/table.py`: new fields `peak` and `dose_equivalent_unit` in `Record` and `record`. Item 21 needs them. Two new properties and two new columns of the full file, after `dead_time_correction`: `dose_rate_dead_time_corrected`, `dose_equivalent_rate_dead_time_corrected`. No clash: `read_table` reads by column name, `read_dat` reads the first 6 columns. Keep my `cumulative_dose`.
20. `tests/test_table.py` → same: one new test, of the two new columns. Three expected values change: the full line and the header get the two new columns, and the correction at 07:03:28 starts with `dead_time_recomputed`. The last one needs item 21.
21. `hawk/corrections.py` → `hawk/analysis/corrections.py`: **decided: port only `voltage_startup`.** Ported: `voltage_startup` in `correct_dose`. The first row, alone off the setpoint, is listed and keeps its dose. Not ported: 7 new fault finders in `correct`: constant `hv_current`, `altitude_spikes`, `dead_time_off_the_law`, `peak_fields`, `gamma_above_dose`, `quality_factor_below_one`, `unit_switches`. These change my numbers: `wrong_speed` in `fast_steps` (the speed section grows from 46 to 144 rows), `outside_calibrated_range` in `correct_dose` (those rows stay uncorrected), the dead time factor made again from the law, the filled altitude. Needs item 19.
22. `tests/test_corrections.py` → same: ported: the test of the start-up row, and `voltage_startup` in the expected list of the sections of task1. Not ported: +61 lines, all of item 21. The expected list of the sections of task1 grows. 3 new tests: `outside_calibrated_range`, the dead time made again, `quality_factor_below_one`.
23. `hawk/dead_time_plots.py` → new `hawk/figures/dead_time_plots.py`: figure `task1_dead_time.png`, the dead time factor against the law. Needs of item 21 only `DEAD_TIME_S`, `SECONDS_PER_ROW`, `DEAD_TIME_BAND`, `dead_time_by_the_law`. Reads `E1906211.hw2` and `E0001011.hw2` of `results/4_dos_programs`. Their dead time is `64e-6` s, my `tests/test_dead_time.py` uses `64.0002e-6` s. Step in `hawk/all.py`, after the DOS programs: `partial(plot_dead_time, TASK1, dos_programs, corrections / "task1_dead_time.png")`.
24. `tests/test_dead_time_plots.py` → new: copy, fix the import. Its first test repeats my `tests/test_dead_time.py`. Its second test expects 179 `dead_time` rows in the sections file. It passes only after `dead_time_off_the_law` of item 21 is in `correct` and `hawk.all` has run.
25. `hawk/data/nmdb_gle69.txt` → new, same path: copy. Data of the neutron monitors, for item 26.
26. `hawk/dose_event.py` → new `hawk/analysis/dose_event.py`: four tests if the dose event can be real radiation, in `task1_dose_event.dat`, and the figure `task1_dose_event.png` next to the neutron monitors. Needs item 25. Change `NMDB` to `parents[1] / "data"`. All shared names exist in mine. For the step in `hawk/all.py`, move the body of `main()` into a function.
27. `tests/test_dose_event.py` → new: 4 tests, all of item 26. Fix the imports. My dose per event is 1.1 % lower than theirs, so check the expected value of `least_dose`.
28. `hawk/voltage_effect.py` → new `hawk/analysis/voltage_effect.py`: the test `task1_voltage_effect.dat`: does the low-LET dose drop where the high voltage drops. All shared names exist in mine. For the step in `hawk/all.py`, move the body of `main()` into a function.
29. `tests/test_voltage_effect.py` → new: 1 test, of item 28. Fix the imports.

## The same fix on both sides: port only the difference

30. `hawk/binary.py` → `hawk/formats/binary.py`: only `records` differs. Add `FLUSH_TEXT`, the `elapsed` time and three stops: a begin of data that repeats, a time that is not later than the time before, an end without `--Flush Tepc Data File`. The checksum and the sequence check are the same as mine.
31. `hawk/decoder.py` → `hawk/analysis/decoder.py`: port only `dose_per_event_allowed_by_single_events` and its helpers `allowed_doses_per_event`, `lineal_energy_of_the_one_event`, `print_step`, `SIGNIFICANT_DIGITS_OF_A_DOSE`. Do not port `counting_uncertainty`: my `squared_counting_error` is its square. Keep my bursts, my `process` and my `DOSE_HEADER`. **Decision:** the dose per event differs. Keep mine.
32. `tests/test_decoder.py` → same: do not copy, mine has other tests. Take the 2 tests of item 31 and the 2 tests of item 30 (`DAMAGES`, 1000 flipped bits). Their numbers hold for their `merge` and their constant, so check them. Skip the tests of `counting_uncertainty`, `disagreement` and `extra_dose_note`.
33. `hawk/dos.py` → `hawk/dos.py` and `hawk/analysis/spectrum.py`: port `process_stored_outputs` and `--stored` (the figures from the stored `.hw2` and `.sp2` when DOSBox-X is missing): split my `process` after `run_dos_programs`. Keep my `first_row_after_the_hv_fault`, their `first_hv_fault` splits one row earlier. **Decision:** their `merge` and `join` are another method (`OVERFLOW_EDGE`, `events_above_the_hi_gain`). Keep mine.
34. `tests/test_dos.py` → same: do not copy. Their tests are of their `merge` and their split. Keep my tests.
35. `hawk/checks.py` → new `hawk/analysis/checks.py`: `results/checks.dat`, 9 checks against references that are not our code. Needs items 31 and 33 and the files in `results/`. Change `ROOT` to `parents[2]`. Two checks say `no` on my code: `merged_total` needs their `merge`, `dose_per_event` needs their constant. For the step in `hawk/all.py`, move the body of `main()` into a function.
36. `tests/test_checks.py` → new: 3 tests, all of item 35. `test_every_check_passes_on_the_files_of_the_assignment` fails until the two decisions of items 31 and 33 are made.

## Notes, results, and files to leave

37. `research/notes/solution.md` → same: their spec of every feature above, +377 lines. Take the text of each feature that is ported. The start-up section is ported.
38. `research/notes/learning/term_list.md` → same: +26 lines of new terms. The term `start-up` is ported.
39. `research/notes/feature_map.md` → do not port. Read it as a map of their features by sub-task.
40. `research/notes/fixes.md`, `research/notes/roadmap.md` → do not port. Mine are newer.
41. `hawk/spect2.py`, `hawk/hwk2dat.py`, `hawk/summary.py`, `hawk/spectra.py`, `tests/test_spectra.py`, `tests/test_conventions.py`, `tests/reference/*` → do not port. They are the same as mine but for the imports.
42. `results/**` → do not copy. `hawk.all` makes them again.
