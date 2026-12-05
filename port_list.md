# Port list: `origin/4_it_tmp` → `ondrej`

Port by hand. Read their file, then edit my file. Do not use `git merge`.

- Their code is in `scratch/4_it_tmp_export/`, a copy of `origin/4_it_tmp` at commit `7e73d6e`. `git show origin/4_it_tmp:<path>` gives the same content.
- Their layout is flat (`hawk/plots.py`). My layout is `hawk/analysis/`, `hawk/figures/`, `hawk/formats/`. Rewrite each import.
- Work from the top down. The most important file is first. One line is one file: `their file` → `my file`: what to port.
- "The look" is their one format for all figures, from `hawk/style.py`. `frame()` gives a figure its title, one sentence and a source note. `panel()` gives each panel a letter and a title. `time_axis()` and `save()` replace the local axis code and save code. All colours come from one palette.
- Keep what only my code has. The lines name it.
- Do not copy their `results/`. Make the results again with `uv run python -m hawk.all` after the port.

## 1. The look of the figures

1. `pyproject.toml`, `uv.lock` → same: add `seaborn` with `uv add seaborn`. `style.py` needs it.
2. `hawk/style.py` → new `hawk/figures/style.py`: copy whole. Palette, fonts, seaborn theme, `frame`, `panel`, `time_axis`, `save`, and the plotly page (`TEMPLATE`, `CSS`, `page`, `plot_div`, `name_panel`, `write_page`).
3. `tests/test_style.py` → new `tests/test_style.py`: copy, fix the import. Change `glob("*.py")` to `rglob("*.py")`, because my modules are in subfolders. Its first test passes only after item 12: it forbids `savefig`, `write_html`, `to_html` and `matplotlib.figure` outside `style.py`.
4. `hawk/data/parma_task1.csv` → new, same path: copy. `plots.py` draws the line of the PARMA model from it. In my layout the path is `Path(__file__).parents[1] / "data" / "parma_task1.csv"`, not their `Path(__file__).parent / "data"`.
5. `hawk/plots.py` → `hawk/figures/plots.py`: the look for the map, the flight figure and the globe page. The dark globe turns light. My colour constants, `GLOBE_*`, `ROUTE_*` and the `rcParams` block go away. New: `without_zero_fixes`, `map_extent`, `map_shape`, `parma_route` with the PARMA line, `write_route` (the route as GeoJSON). `plot_map`, `plot_dashboard` and `plot_globe` keep their signatures. `AXIS` leaves `plots.py`, so my `comparison.py` and `spectra_plots.py` break until items 7 and 12.
6. `tests/test_plots.py` → same: +46 lines, three tests: `without_zero_fixes`, `parma_route`, `write_route`. Fix the imports. Needs items 4 and 5.
7. `hawk/comparison.py` → `hawk/figures/comparison.py`: the look. My `FAULTS`, `HALO`, `tint` and colours move to `style.py`. `WHITE_BOX` and `FILLED_COLOR` go away, so my `dos_plots.py`, `decoder_plots.py` and `two_detectors.py` break until items 9 to 11. `shade`, `HALF_ROW` and `read_table` stay. New: `SENTENCE`, `fault_patches`, `flight_dose`, `ledger` (the dose of the flight before and after the correction, in the sentence), `linestyle` in `plot_with_normal_band`. `plot_comparison` keeps its signature.
8. `tests/test_comparison.py` → new: copy, fix the import. Two tests of `flight_dose`. Needs item 7.
9. `hawk/dos_plots.py` → `hawk/figures/dos_plots.py`: the look. New arguments: `plot_cumulative_dose(..., has_voltage_fault)` and `plot_spectra(..., panelled=True)`. Item 10 calls it with `panelled=False`. `plot_dose_and_spectrum` keeps its signature, so `hawk/dos.py` is safe. `FAULTS` and `VOLTAGE_COLOR` come from `style.py`, `shade` stays in `comparison.py`. `WHITE_BOX`, `HI_GAIN_COLOR` and `LO_GAIN_COLOR` go away.
10. `hawk/decoder_plots.py` → `hawk/figures/decoder_plots.py`: the look. Keep my signature of `plot_rates_dose_and_spectrum` (with `burst`, `written_over_the_spectra`, `cutoff`), because my `decoder.py` calls it. Keep `shade_bursts`, `BURST_BAND`, my column indexes, the line without the bursts and the `written_over_the_spectra` text. Do not port their `extra_dose_note`, it says the same as that text. Take `POISSON_BAND` (item 11 imports it) and `DOTTED_LINE`. Their high-LET band starts at `join`, mine at `border`: keep mine. My `two_detectors.py` imports `ROOM_FOR_THE_LEGEND` from here.
11. `hawk/two_detectors.py` → `hawk/figures/two_detectors.py`: the look (`LOOKS`, `DOTS`, the detector colours of `style.py`). New, and the dashboard needs it: `DISAGREEMENT_FACTOR`, `DISAGREEMENT_HEADER`, `disagreement`, `disagreement_lines`, `shade_disagreement`, and `high_let_dose_without`, `high_let_comparison` for the file `results/5_decoder/disagreement.dat`. Needs `POISSON_BAND` of item 10. Keep my `high_let_gap` (`tests/test_two_detectors.py` tests it), `BURST`, the lines without the bursts, and my return order of `on_the_clock_of`: `(first, clock_shift, row_shift, agreement)`. `compare` keeps its signature.
12. `hawk/spectra_plots.py` → `hawk/figures/spectra_plots.py`: the look of the page only. Colours come from `style.py`, not from `plots.py`. `name_panel` and `write_page` build the page. The slider readout moves from `title.subtitle.text` to `annotations[0].text`, so add that annotation before the `name_panel` calls. The functions and signatures are the same as mine.

Items 5, 7, 9, 10, 11 and 12 are one block. `hawk/all.py` imports all six modules, so it cannot import from the end of item 5 until item 12 is done. Run the tests after item 12.

## 2. The interactive dashboard

13. `hawk/dashboard.py` → new `hawk/figures/dashboard.py`: copy whole, fix the imports. Writes `results/6_dashboard/index.html`: one page, three views (flight, detector files, two detectors), no network needed. Needs items 2, 5, 9 and 11.
14. `tests/test_dashboard.py` → new: copy, fix the import.
15. `hawk/all.py` → `hawk/all.py`: mine exists and is different. Mine calls functions, theirs starts `python -m`. Do not copy. Add one step for each new output: the dashboard, the route as GeoJSON, and each item of part 3 that is ported.
16. `tests/test_all.py` → same: mine exists. Add only what the new steps need.

## 3. New figures and tests of the physics

17. `hawk/flight_gif.py` → new `hawk/figures/flight_gif.py`: animation of the flight, `task1_full_corrected_flight.gif`. Needs items 2 and 5.
18. `tests/test_flight_gif.py` → new.
19. `hawk/corrections.py` → `hawk/analysis/corrections.py`: 7 more fault finders in `correct`: constant `hv_current`, `altitude_spikes`, `dead_time_off_the_law`, `peak_fields`, `gamma_above_dose`, `quality_factor_below_one`, `unit_switches`. Also `wrong_speed`, `inside_the_lab`, `dead_time_by_the_law` and their constants.
20. `tests/test_corrections.py` → same: +70 lines, tests of the new fault finders.
21. `hawk/table.py` → `hawk/formats/table.py`: new fields `peak` and `dose_equivalent_unit`, for the fault finders of item 19. Two new columns: `dose_rate_dead_time_corrected`, `dose_equivalent_rate_dead_time_corrected`. Keep my `cumulative_dose`.
22. `tests/test_table.py` → same: +23 lines.
23. `hawk/dead_time_plots.py` → new `hawk/figures/dead_time_plots.py`: figure `task1_dead_time.png`, the dead time factor against the law. Needs items 2 and 19. Read my `tests/test_dead_time.py` first, it is the same topic.
24. `tests/test_dead_time_plots.py` → new.
25. `hawk/data/nmdb_gle69.txt` → new, same path: data of the neutron monitors, for item 26.
26. `hawk/dose_event.py` → new `hawk/analysis/dose_event.py`: tests if the dose event can be real radiation. Figure `task1_dose_event.png`, next to the neutron monitors. Needs items 2 and 25.
27. `tests/test_dose_event.py` → new.
28. `hawk/voltage_effect.py` → new `hawk/analysis/voltage_effect.py`: the test `task1_voltage_effect.dat`: does the low-LET dose drop where the high voltage drops.
29. `tests/test_voltage_effect.py` → new.
30. `hawk/checks.py` → new `hawk/analysis/checks.py`: `results/checks.dat`, a table of checks of our results against references that are not our code. Needs item 32. Their `merge` and `read_accumulated` of `dos.py` are in my `hawk/analysis/spectrum.py`.
31. `tests/test_checks.py` → new.

## 4. The same fix on both sides: port only the difference

32. `hawk/decoder.py` → `hawk/analysis/decoder.py`: theirs has `dose_per_event_allowed_by_single_events` (item 30 needs it), `counting_uncertainty`, `print_step`. Mine has the counting error (`squared_counting_error`) and the bursts already. The error column of `*_dose.dat` has a different name on each side. Keep mine.
33. `tests/test_decoder.py` → same: +116 lines. Take only the tests of what item 32 ports.
34. `hawk/dos.py` → `hawk/dos.py` and `hawk/analysis/spectrum.py`: theirs has `process_stored_outputs` and `--stored` (the figures from the stored `.hw2` and `.sp2` when DOSBox-X is missing), `events_above_the_hi_gain`, `OVERFLOW_EDGE`. The spectrum code is in my `spectrum.py` already.
35. `tests/test_dos.py` → same: +35 lines.
36. `hawk/binary.py` → `hawk/formats/binary.py`: theirs stops on a damaged file: a repeated begin of data, a time that does not grow, no `--Flush Tepc Data File` at the end. Mine has the checksum and the sequence check already.

## 5. Notes and results

37. `research/notes/solution.md` → same: their spec of every feature above, +377 lines. Take the text of each feature that is ported.
38. `research/notes/learning/term_list.md` → same: +27 lines of new terms.
39. `research/notes/feature_map.md` → do not port. Read it as a map of their features by sub-task.
40. `research/notes/fixes.md`, `research/notes/roadmap.md` → do not port. Mine are newer.
41. `results/**` → do not copy. `hawk.all` makes them again.
