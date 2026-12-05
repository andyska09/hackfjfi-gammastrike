# 01_high_let_dose

**Question:** Is the high-LET dose of sub-task 5 right (0.298 µGy for `E0001011.200`, 0.320 µGy for `D2103241.243`), how large is its error, and what proves it other than us?
**Setup:** Sub-task 5: read every record of the three binary files, and set each number against the detector's own values, the second detector and the papers.
**Test:** the part of the question, nine choices.
**Runs:** `PYTHONPATH=.:scratch/s45 uv run python scratch/s45/<part>/<script>.py`. The scripts are in `scratch/`, so they are not in git.

## Results

| Part | Claim | Number and error | Source and method | Outside reference | Fails if | Mark |
|:--|:--|:--|:--|:--|:--|:--|
| answer | The two doses are correct sums of the spectra | 0.298 and 0.320 µGy | the rows "dose budget" below | the detector's own written dose | see there | checked |
| answer | The first dose holds the burst, and the burst is not radiation | 0.272 ± 0.025 µGy without the six data rows of the burst | the rows "burst" below | the second detector | see there | checked |
| answer | The gap of the two detectors is inside the counting error | 7 % as given, 18 % on equal terms | the rows "comparison" below | none | a gap above 3 sigma | checked |
| state | An `[ERROR] HV` text stands exactly where the high voltage is 2 V or more from its setpoint | 10 texts, 0 exceptions in 790 data rows | text records and row parts, `a1/state.py` | none | a text at 1 V | checked |
| state | The error codes of a data row speak about the data row before it | `H` 8 of 8, `C+` 1 of 1, `G` (no GPS fix) 388 of 388 | the field of 9 characters in each data row | none | a code with no text one data row before | checked |
| state | The high voltage is within 1 V of its setpoint in both flight files | all data rows but the first | row parts | setpoints −725 V and −706 V in the header | a data row more than 1 V off | checked |
| state | Only the start of the burst has a text of its own | `[ERROR] Main Tepc Chamber` at 17:42:20, code `C+` one data row later | text record of data row 341 of `E0001011.200` | none | the text in another minute of the three files | checked |
| short records | A short record holds the dose of a step of 4 s, X = 10^(W/2048 − 15) Gy | sum of 15 over the written dose: 1.0017 in the lab file, 0.9992 to 0.9994 in busy flight data rows | records AA and 9A, `a1/steps_summary.py` | the formula is in the machine code of `HWK2DAT.EXE` | a window moved by 1 step fits better: it fits worse | checked |
| short records | A step is the detector's dose per event times the lineal energies of its hi-gain events | grid of 0.05 keV/µm, 13.2055 ± 0.0005 pGy per keV/µm | `a1/own_k.py` | Meier 2016: no event below 0.3 keV/µm | a value between two grid points | checked |
| short records | A data row is 15 steps = 60 s | elapsed time mod 4 = 0 in 790 of 790 | time records, `a1/timing.py` | none | a data row with another number of steps | checked |
| short records | W = 0 is a step with no event | 93 seen and 82 ± 9 expected, 526 and 515 ± 23 in the other file | Poisson law on the counts | none | far more or fewer empty steps | checked |
| short records | The type of a short record is a parity bit | 6160 AA with an even count of 1 bits, 5681 9A with an odd count | all short records | `dos_programs.md` | one exception | checked |
| short records | Bytes 327–328 of a spectrum record hold the number of count bytes | 787 of 787 | spectrum records | none | one exception | checked |
| short records | Bytes 18–19 of a time record | 4349 or 3762 | time records | none | — | not decoded |
| burst | The burst is at ground level | 45 minutes after the second of two high-dose parts, each with a top of 53 nGy per minute | both flight files, `a34/profile.py` | Meier 2016: 3.3 to 7.9 µSv/h at cruise, ours 7.0 and 8.2 | a burst inside a high-dose part | checked |
| burst | The counts break the Poisson law | 36 to 990 times the level of 58.1 ± 1.2 counts per minute | counts of the data rows, `a2/poisson.py` | Poisson law | quiet parts give variance / mean 1.03 and 1.11 | checked |
| burst | The spectrum is neither the ground shape nor the cruise shape | chi-square 396 for 71 bins, and 1425 for 164 | hi-gain, `a2/shape.py` | none | below 10 keV/µm the mean lineal energy is like radiation: 1.11 against 1.16 keV/µm | checked |
| burst | The burst holds no heavy particles | 0 events above 75 keV/µm in 81,475. Cruise has 25 in 72,392 | lo-gain | none | the written Q is 1.34, as for low LET | checked |
| burst | The burst ends inside one step of 4 s | 37.7 to 0.055 nGy | short records, `a2/clock.py` | none | a machine that switches off ends this fast too | checked |
| burst | The second detector rises in the same minute, but 50 times less | 549 counts against a level of 27.3. Extra events: 81,114 against 761 ± 31 | paired data rows, `a2/second.py` | the two detectors | a source 7 times nearer to the first detector gives this too | checked |
| burst | The second detector has no rise above 25.6 keV/µm | 2 events. A shared field gives 30.8, p = 2·10⁻¹¹ | lo-gain, `a2/second_high.py` | the two detectors | a rise of the same share | checked |
| burst | Verdict: not radiation, a disturbance of the first detector | cause from outside, handling after a landing | all rows "burst" | none | a photon source in very short flashes is not ruled out | inferred |
| burst | Rule: a data row is a burst if it counts more than 3 times the nearest data row before it, or after it, that is no burst | marks 11 data rows of `E0001011.200`, 2 of `D2103241.243`, 0 of `E1906211.222` | `a2/rule.py` | real climbs change the counts by 1.73 per minute at most | a false alarm in the two other files: none | checked. The factor 3 is inferred |
| burst | The detector's text marks 1 of the 6 data rows of the burst | data row 341, with 1.90 of 26.20 nGy | text record | none | — | checked |
| burst | High-LET dose of `E0001011.200` with and without the burst | 298.3 nGy (334 events), 272.1 nGy without data rows 341–346, 269.2 nGy without the 11 marked data rows | `a2/rule.py` | none | — | checked |
| error | Counting error of `E0001011.200` | 298.3 ± 25.2 nGy = 8.4 %. 1/√N gives 5.5 % | sigma² = k² Σ n y², `a34/error.py` | 20,000 Poisson draws give ± 25.0 nGy | odd against even minutes differ by more than 2 sigma: they differ by 0.01 sigma | checked |
| error | Counting error of `D2103241.243` | 319.8 ± 27.8 nGy = 8.7 % | same | draws give ± 27.6 nGy | same: 1.58 sigma | checked |
| error | The number of events above 25.5 keV/µm is right | 277 against our 274 with the burst out, 306 against 304 in the other file | the overflow channel of the hi-gain, `a34/overflow.py` | the second MCA of the detector | a minute that differs by more than 1 event: none outside the burst | checked |
| comparison | Clock shift of the two detectors | data row shift +1, 41 min 35 s, r = 0.982 | logarithm of the counts, `a34/pairing.py` | none | another shift fits better: the next best gives 0.977 | checked |
| comparison | Gap as we give it | +21.5 ± 37.5 nGy = +7.2 % = 0.57 sigma | `a34/equal_terms.py` | none | — | checked |
| comparison | The channel edges hide a part of the gap | both sums from 27.0 keV/µm: +9.5 % | 27.0 keV/µm is a channel edge of both detectors | none | — | checked |
| comparison | Gap on equal terms: paired minutes, 27.0 to 1023 keV/µm, burst out of both | 265.5 ± 24.9 against 312.9 ± 27.7 nGy = +17.9 % = 1.27 sigma. Events: 257 against 285 | `a34/equal_terms.py` | none | a gap above 3 sigma | checked |
| comparison | Gap per logarithmic bin | 10 bins, largest 1.35 sigma, chi-square 7.2 | same | none | chi-square above 23 | checked |
| comparison | Gap in blocks of 30 minutes | chi-square 14.8 for 13 blocks, largest running gap 2.22 sigma | same | none | — | checked |
| comparison | The ratio of the two detectors differs between the two high-dose parts | 1.47 ± 0.25 and 0.84 ± 0.22, p = 0.005 | `a34/overflow.py`, `a34/phases.py` | none | — | checked. The cause is not explained |
| dose budget | The detector uses its own dose per event | 13.2048 pGy per keV/µm, 1.14 % above our 13.06 pGy | the written doses of 787 data rows, `a5/k_detector.py` | Green 1999 with the sphere of 12.5 cm gives 13.06 pGy: disagrees | 13.06 pGy lies outside the rounding of every data row | checked |
| dose budget | Above the gamma cutoff, the written dose minus the written gamma dose equals the detector's dose per event times our lineal energies | 154 of 154, 147 of 147 and 8 of 8 data rows, inside the rounding of the written digits | `a5/test1.py`, again with `a34/spot_a5.py` | the detector's own arithmetic | a join on the histogram fits 80 of 154 at best | checked |
| dose budget | The detector joins per event: hi-gain up to channel 240 (200 in the format before version 2.0), lo-gain above | −0.0035 and +0.0076 µGy against our join | `a5/per_event.py` | none | another channel fits | checked |
| dose budget | The written dose equivalent follows from the Q tables of the header | same counts of data rows | `a5/k_detector.py` | the Q tables equal Q(L) of ICRP 60 at the middle of each channel | a Q at the channel edge fails 546 values | checked |
| dose budget | Below its peak channel the detector drops the channels and adds a fill: its dose per event times B times the lineal energy and the count of the peak channel, if that count is 3 or more. The peak channel is the one with the most counts of the hi-gain channels 0 to 9. B = 2.00, 3.89, 6.30, 8.90, 9.10, 12.20, 16.80, 18.20 for the peak channels 2 to 9 | 390 of 390, 389 of 389 and 8 of 8 data rows | `a5/low_end.py`, again with `a34/spot_fill.py` | Meier 2016: the Hawk 2 extrapolates the spectrum to zero | the plain sum fits 0 of 390, the sum / 0.7860 fits 1 of 390 | fit checked. The origin of the fill table is inferred |
| dose budget | The gap of `E0001011.200` is explained | written 4.5644, ours 3.6076, detector's k +0.0412, join −0.0035, channels dropped −0.0708, fill +0.9903, rounding −0.0005, not explained 0.0000 µGy | `a5/budget_table.py` | none | a rest above the rounding | checked |
| dose budget | The gap of `D2103241.243` is explained | written 2.9331, ours 2.0007, detector's k +0.0229, join +0.0076, channels dropped −0.0476, fill +0.9495, not explained 0.0000 µGy | same | Meier 2016 says the Hawk 1 adds no dose: disagrees | a rest above the rounding | checked |
| dose budget | No part of the gap lies above 25.6 keV/µm | the fill touches only the hi-gain channels 0 to 9 | `a5/alternatives.py` | none | — | checked |
| physics | Written Q in the high-dose minutes | 2.37 and 2.91 | `a6/means.py` | Green 1999: 2.2 to 3.4. Taylor: 2.23 and 2.70 | below 1.8 or above 4 | checked |
| physics | Dose mean lineal energy | 22.6 ± 8.1 and 31.1 ± 8.6 keV/µm | same | Green 1999: 14 to 23 keV/µm | above 40 keV/µm | checked |
| physics | Frequency mean lineal energy | 1.08 and 1.72 keV/µm | same | Green 1999: 0.33 to 0.54 keV/µm. Disagrees, as expected: our spectra start at 0.2 and 0.4 keV/µm | — | checked |
| physics | Share of the dose above 10 keV/µm | 15 % and 21 % | same | Green 1999: 10 % and 20 % | above 35 % | checked |
| physics | The lab file has no proton edge and no alpha peak | 1 event above 64.5 keV/µm in 1,394,418 | lo-gain of the first three data rows, `a6/lab.py` | none | — | checked |
| physics | Both flight files show the proton edge | 21 against 1 events, and 26 against 2, on the two sides of 150 keV/µm | `a6/edge.py`, again with `a34/spot_a6.py` | none | a power law gives 8.3 and 14.4 events above it | checked |
| physics | Position of the proton edge | 149.5 (147.5 to 154.0) and 151.0 (149.0 to 153.5) keV/µm | fit of a power law times a step | Taylor 2002: the Hawk shows 150 keV/µm | a swapped channel width puts it at 100 or 225 keV/µm | checked |
| physics | The lo-gain scale reads 5 to 10 % too high in both detectors | high-LET dose 0.274 and 0.300 µGy for an edge at 142.5, 0.250 and 0.282 µGy for 136 keV/µm | `a6/scale.py` | Taylor 2002: 136 keV/µm is more appropriate. Green 1999: 142.5 keV/µm | — | inferred |
| lab file | The texts and the 2 V rule name the same data rows but one | the text also names 12:23:51, at −2 V exactly | `b/codes.py` | none | — | checked |
| lab file | The dose rate falls in the first step of 4 s after 12:27:00 | the spectrum of 12:26 has the shape of 12:25: p = 0.47 | short records and hi-gain, `b/steps.py`, `b/shape.py` | none | p below 0.01 | checked |
| lab file | The events above 1000 keV/µm are only in the five fault minutes | 109 against 1 before the fault | lo-gain per data row, `b/top.py` | none | such events before the fault | checked |
| lab file | They are large pulses of the HV fault that drive the lo-gain to its limit | band at 98.6 % of the range. Pile-up gives 0.003 to 0.023 per minute, and 16 to 36 are there | `b/coarse.py` | Taylor: an overflow fills one channel. This band is 31 channels wide | — | timing checked, cause inferred |
| team pieces | Burst flag of the team branch | 15 false alarms of 21 flags, and it needs two detectors | `c/burst_flag.py` | the detector's text backs only the burst | — | leave |
| team pieces | Four rules of the detector | 0 broken data rows in each binary file | `c/checks_probe.py` | header: gamma cutoff 10 keV/µm, Q = 1 below it | 3 planted data rows are found | carry, with our k |
| team pieces | Dead time law | 64.0002 ± 0.00003 µs. It gives 1.065319 for the top of the burst, written 1.06532 | `c/dead_time.py` | no outside value found | 60 µs fails | carry, with a tight band |
| team pieces | One command that rebuilds every result | 30 rebuilt text files equal the committed ones | run of the copy | none | a failing step stops the run | carry, with our paths |
| team pieces | Note on the extra dose | written / spectra: 1.314 below 10 keV/µm, 1.0045 above | `c/extra_note.py` | Meier 2016 disagrees for the Hawk 1 | the fixed sentence cannot fail | carry, with the two ratios and no cause |
| team pieces | Test of gaps and overlaps | true on all three binary files | `c/gaps_probe.py` | task text, join rule of Green 1999 | 5 planted faults turn it red | carry |
| team pieces | Check of the merged total, dead time figure, dose ledger | pass by construction, 103 false alarms, no parts | `c/checks_probe.py`, `c/late_probe.py` | none | — | leave |
