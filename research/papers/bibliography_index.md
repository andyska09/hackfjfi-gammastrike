# Bibliography Index

Search index for `research/papers/`. Every PDF has a `pdftotext -layout` transcript
(`.md`) next to it — grep the `.md`, open the `.pdf` only for figures.

Regenerate a transcript with:
`pdftotext -layout <file>.pdf <file>.md`

| paper | files | what it is |
|---|---|---|
| Taylor et al., *The evaluation and use of a portable TEPC system for measuring in-flight exposure to cosmic radiation*, Radiat. Prot. Dosim. 99, 435–438 (2002) | `taylor2002.pdf`, `taylor2002.md` | A prototype Hawk on 74 long-haul flights (2000–2001): two MCAs, data every minute, Q(L) of ICRP 60, calibration factor 1.30, CARI 20 % below the measured route doses |
| Taylor et al., [*The measurement and interpretation of microdosimetric spectra recorded on commercial flights from London*](https://www.mssl.ucl.ac.uk/cosrad/Website/Publications/gctpaper3_NRE.pdf), NPL, no date (after April 2002) | `taylor_spectra.pdf`, `taylor_spectra.md` | The prototype Hawk against four commercial Hawks: each commercial unit shows a false peak at 20 keV/µm from non-linearities in the MCA card of the lo-gain, and records about 30 % less dose below 10 keV/µm; the top channel holds the events beyond the 1000 keV/µm cutoff; y·h(y) spectra per route |
| Meier et al., [*CONCORD: comparison of cosmic radiation detectors in the radiation field at aviation altitudes*](https://doi.org/10.1051/swsc/2016017), J. Space Weather Space Clim. 6, A24 (2016) | `meier2016.pdf`, `meier2016.md` | A Hawk 1 and a Hawk 2 on joint flights, with co-authors from FJFI ČVUT and the Nuclear Physics Institute in Prague. Section 2.1: the lo-gain reaches 1024 keV/µm in steps of 1 (Hawk 1) or 1535 keV/µm in steps of 1.5 (Hawk 2), the hi-gain reaches 25.6 keV/µm in steps of 0.1, low and high LET split at 10 keV/µm, no event below 0.3 keV/µm, the Hawk 2 software extrapolates the spectrum to zero |
| Green et al., [*Commercial Aircrew Radiation Dosimetry using a Tissue Equivalent Proportional Counter*](https://proceedings.cns-snc.ca/index.php/pcns/article/download/3386/3385), 20th Annual Conference of the Canadian Nuclear Society, Montreal (1999) | `green1999.pdf`, `green1999.md` | A Battelle TEPC with a Far West detector and two gain regions of 256 channels: the lineal energy of a channel is its mid-point, the two segments are joined so that the integral count up to a given y is equal in both, the first four channels are extrapolated to zero; defines f(y), d(y) and the plot of y·d(y) against log y |
| Badhwar et al., [*A Study of the Radiation Environment On Board the Space Shuttle Flight STS-57*](https://ntrs.nasa.gov/api/citations/19950019494/downloads/19950019494.pdf), NASA N95-25914 (1995) | `badhwar1995.pdf`, `badhwar1995.md` | The TEPC of the Space Shuttle: two amplifiers that differ in gain by a factor of 50, each into a 256-channel ADC; the resolution is 0.1 keV/µm below 20 keV/µm and 5 keV/µm above, over 0.2 to 1250 keV/µm |
