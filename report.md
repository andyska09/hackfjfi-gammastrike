# Report: what we found

![The task1 flight after the corrections, as an animation](results/3_corrections/task1_full_corrected_flight.gif)

The main findings of each sub-task of [Task 2](assignments/2/ASSIGNMENT.md). The method is in
[research/notes/solution.md](research/notes/solution.md).

## 1. Text table to `.dat`

- `task1` holds 660 data rows, one per minute, on 20 Jan 2005.
- Each data row has its own unit: nSv or µSv.
- A data row without a GPS fix gets `nan`.
- Check: the dose equivalent over the dose equals the Q that the detector wrote.

Lines 12 to 16 of [results/1_conversion/task1_simple.dat](results/1_conversion/task1_simple.dat):

```text
2005-01-20T03:10:12, nan, nan, nan, 0.09624, 0.10842
2005-01-20T03:11:15, nan, nan, nan, 0.10296, 0.11382
2005-01-20T03:12:19, 0.000000, 0.000000, 0, 0.10182, 0.11070
2005-01-20T03:13:20, 51.102245, -6.183692, 839, 0.10392, 0.10740
2005-01-20T03:14:24, 51.188580, -5.990759, 908, 0.10734, 0.10614
```

## 2. Map and dose rates

- The flight goes from Europe over Greenland to North America.
- The dose rate follows the altitude.
- Near Greenland, the dose rate rises about 30 times for one hour.
- That hour matches GLE 69, a burst of particles from the Sun.

![Route of the flight, coloured by the dose rate](results/2_plots/task1_simple_map.png)

![Dose rates and altitude over time, and the dose rate against the altitude](results/2_plots/task1_simple_dashboard.png)

## 3. Faulty sections and corrections

- The code finds 17 faulty sections of 10 kinds.
- GPS faults: a fix at 0°, 0°, wrong west longitudes, and gaps.
- The high voltage and the temperature drift during the dose event.
- The calibration spectra give the shift of the alpha peak, which corrects the dose.
- Stuck sensors are marked, not changed.

![Uncorrected and corrected data: route, rates, change in percent, high voltage and temperature](results/3_corrections/task1_full_corrected_comparison.png)

## 4. Calibration file with the DOS programs

- Python runs the DOS programs in DOSBox-X, with no step by hand.
- The high voltage fails after 2 minutes.
- So the code also writes one spectrum before the fault and one after it.
- The dead time factor doubles the dose.

![Cumulative dose, high voltage, merged spectrum and dose distribution of E1906211](results/4_dos_programs/E1906211.png)

## 5. Binary decoder and two detectors

- Our decoder gives the same output as the DOS programs, byte for byte.
- 11 minutes are bursts: jumps of the counts that are not radiation.
- `D2103241.243` is a second detector on the same flight.
- The two high-LET doses agree within their counting error.

![Dose rates, cumulative dose and spectrum of E0001011 from our decoder](results/5_decoder/E0001011.png)

![The two detectors on one flight: dose rates, quality factor, spectra and high-LET dose](results/5_decoder/comparison.png)
