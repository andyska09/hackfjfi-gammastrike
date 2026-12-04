# Which task to choose

4 Dec 2026. One AI scout probed the real data of each task. A fifth read the public record
of the contest. Their scripts and figures are in `scratch/task<N>/` (local, gitignored).
A fact marked ✔ is one I ran again myself. The rest are scout findings.

## Choice

**We chose Task 2 (Hawk TEPC).** Task 1 (XRF) was a close second. Tasks 3 and 4 were
clearly behind.

We want to win one task. So the measure is: the chance to reach the finals, times the
chance to be the best of the four finalists.

## How the contest decides

Not in `INFO.md`. Source: <https://hackfjfi.com/pravidla> and the homepage.

- This is the first HackFJFI. No past winners exist to learn from.
- The technical review picks at most 4 teams per task.
- The winner has the best sum of two scores: technical quality ("correctness, quality,
  completeness") and the talk ("clarity, defense of the chosen methods"). The jury gives
  the weights at the opening.
- The jury is the department KDAIZ plus the main partners: Second Foundation, Equilibre
  Technologies and Qminers (quant and AI firms).

## Comparison

The poll counts people, not teams: 27 votes on Fri evening. The two rows after it are my
estimates. For them I assume 30 teams that split like the votes.

| | 1 XRF | 2 TEPC | 3 sCT | 4 AR |
|:--|:--|:--|:--|:--|
| Poll | 5 votes, 19 % | 6 votes, 22 % | 6 votes, 22 % | 10 votes, 37 % |
| Teams | about 6 | about 7 | about 7 | about 11 |
| Reach the finals | likely | likely | likely | uncertain |
| Outside judge: a check that is not us | partial | strong | partial | hidden |
| Room above what every team does | open-ended | large | small | capped at 100 points |
| Steps only humans can do | none | none | none | film outdoors before sunset (15:59) |
| Main risk | a wrong claim in front of the expert | we read sub-task 3 differently from the guarantor | every team sees the twist | the AR on an iPhone drifts |

Why Task 2 before Task 1:

1. **We can prove that we are right.** The detector writes its own counts, dose and Q into
   each file, each record has a checksum, and the original tools exist. An agent can work
   alone against such a check. Task 1 has no such check for its maps.
2. **The criteria are software criteria.** "Readability and documentation are more
   important than the numerical results." The other teams in this task are likely physics
   students.
3. **We can defend the methods in the Q&A.** Dose is energy divided by mass, Q comes from
   a table, and a byte-for-byte diff needs no physics. In Task 1 we must defend the physics
   of layered samples in front of the professor who publishes on it.

Why not Task 4: about 11 teams want 4 seats. The rubric caps the score. The scout found
every trap in the data in one hour, so other teams find them too. Safari on iPhone has no
WebXR (the browser feature for AR), so the points for "stable while walking" are hard.

Why not Task 3: the twist shows in any difference image. The task demands rigid
registration, and rigid registration makes the numbers worse here.

## What the probes found

Only what the task texts do not say.

### Task 2

- ✔ All bytes of the three binary files parse as records (type, run, sequence, length,
  checksum), and all checksums match. `scratch/task2/probe/records.py` does it.
- The detector stores its own counts, dose, dose equivalent and Q per minute as text. Q
  computed from the decoded spectra matches it (r = 0.996). Dose matches to 0.5 % in the
  calibration file but only to 6–18 % in the flight files. One factor is still unknown.
- `task1` is synthetic. It names `E0001011.200` as its source, but the HV setpoint, the
  row count and the GPS differ.
- Its planted faults: a wrong E/W flag east of Greenwich, a 0,0,0 GPS fix, gaps, altitude
  jumps up to 840 m, a unit switch from nSv to µSv in 23 rows, stuck temperature and HV.
- ✔ Its date is 20 Jan 2005. That is the day of GLE 69, a real burst of particles from the
  Sun that began at 06:50 UT. From 6:45 to 7:50 the dose rises about 30 times and Q goes
  to 22. But the gamma counts stay flat, and all extra events are of the kind that heavy
  particles make. That fits the built-in alpha source better than a burst from the Sun.
- `E0001011.200` and `D2103241.243` are two detectors on the same two flights. The clock
  of the E unit was reset, so its real date is 24 Mar 2021. The D unit writes another
  version of the format.
- Both `.EXE` files are 16-bit DOS programs in Turbo Pascal. They use only DOS calls.
  `SPECT2` lists the two spectra side by side. It does not merge them.
- ✔ `spec1.dat` and `spectra_tem_dependence.dat` are the same file.

### Task 1

- The energy axis follows from the NIST spectrum alone: 26.824 eV per channel, offset
  −33 eV, worst error 15 eV. The tube has a molybdenum target.
- A pixel holds about 48,800 counts. Maps of single pixels work for Ag, Cu, Ca, Fe, Au
  and Ti. Pb, S, Cl, Si and Mn need a fit of the full spectrum.
- ✔ Simple window maps fail: Zn and Hg come out negative. Argon from the air sits on
  Ag Lα, and an escape peak of Cu sits on Fe Kα.
- ✔ The scan shows a regular lattice of slanted silver blobs with gold on their rims, and
  soil-like grains of Ca, Fe, Ti, Mn and Si.
- Best guess, about 75 % sure: a braid of gilded silver thread from an old textile. The
  department published such a find: Trojek et al., Radiation Physics and Chemistry 155
  (2019) 299–303.
- No file gives scoring criteria for this task.

### Task 3

- The pCT is a public whole-body PET/CT scan. The sCT is the same scan with a crop box
  and one smooth local warp of up to 10 mm. Outside the warp, 98–100 % of voxels are
  identical bit for bit.
- The global shift is zero. Rigid registration on the warp region makes the error (MAE)
  worse on all 5 pairs. Deformable registration lowers it to 15–23 HU.
- A threshold on the difference finds the region, but only because the rest is identical.
- Two traps: the sCT spacing is stored as `.976562`, so `sitk.Subtract` fails. And 1811
  junk files `._*.dcm` match a `*.dcm` glob.

### Task 4

- The site is Letná park in Prague (50.09659 N, 14.41527 E), a grid of 101 × 101 points.
- Three sources: one Co-60 point at the centre (49.6 µSv/h) and two Cs-137 spots that
  stay just under 10 µSv/h. No point reaches 100 µSv/h.
- Co-60 does not show in the summed spectrum, only in hot points minus cold points.
- The simple window method reports Ir-192 and Co-57 that are not there. The Compton edge
  of Cs-137 (477 keV) sits on the Ir-192 line (468 keV).
- A line at 379 keV, not on the candidate list, runs along a 35 m streak in the NW corner.
- Every count is a multiple of 6. So the real noise is 2.45 times the √N of the hints.
- The GeoTIFF is a second noisy copy of the dose, stored south-up and shifted by 0.5 m.

## Target for Task 2

The goal behind the five sub-tasks: a checked, modern replacement of the manufacturer's
tools, which the lab can run on its own files.

1. A reader for both versions of the format, with every byte parsed and every checksum
   checked.
2. The original `.EXE` tools run from one command, in DOSBox-X or in our own small DOS
   emulator. Python copies of them match the originals byte for byte.
3. Dose, dose equivalent and one merged spectrum from the two analysers, checked against
   the values that the detector wrote.
4. A fault finder for `task1` with one correction per fault, each with a physical reason,
   and a test of "burst from the Sun or artefact".
5. PARMA (the model inside EXPACS), called by the program, to compare model and
   measurement along the route.
6. The two detectors on the same flights, compared.

## Ask the Task 2 guarantor

- Is the event at 6:45 a burst from the Sun to keep, or an artefact to correct?
- Which HV and temperature are the reference? Do we apply the 15 % rule as written?
- Is our own emulator fine for sub-task 4?
- Is `example.dat` the exact format to write?
- What were the route and the altitude of the flights of 24 Mar 2021?
