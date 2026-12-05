# Term list

These are the words that we use, each with one meaning. The
[explainer](aviation_microdosimetry.md) explains them in the order that you need them.

| term | meaning | unit |
|:--|:--|:--|
| absorbed dose $D$ | energy that radiation leaves per kg of matter | Gy |
| alpha particle | a helium nucleus, charge +2 | |
| alpha peak | the peak that the Cm-244 source of the Hawk makes in the spectrum | keV/µm |
| ambient dose equivalent $H^*(10)$ | dose equivalent at 10 mm depth in a standard ball of tissue. Instruments and models give it | Sv |
| anode | the thin wire in the centre of the TEPC. It collects the electrons | |
| avalanche | the chain in which each electron near the anode frees more electrons | |
| binary file | the file that the Hawk writes during a run: a list of records | |
| burst | a data row with a jump of the counts that radiation cannot make: more than 3 times the counts of the data row next to it | |
| calibration | the map from channel numbers to lineal energy | |
| channel | one bin of an MCA | |
| checksum | a number in a record: the sum of its other bytes. A reader adds the bytes again to see if the record is whole | |
| clock shift | the time that we add to the clock of one detector, so that it shows the time of another detector | s |
| correction | a change of a data row that undoes a fault | |
| counting error | the uncertainty of a dose that comes from the random number of its events | Gy |
| cumulative dose | the sum of all dose up to a time | Gy |
| cutoff rigidity | the lowest rigidity that a particle needs to reach a place through Earth's magnetic field | GV |
| dead time | the time after a pulse in which the electronics cannot count | s |
| dead time factor | the number that the detector writes into each data row: the real events divided by the counted events. The dose of the data row does not hold it | |
| dose equivalent $H$ | dose weighted by the quality factor: $H = Q \cdot D$ | Sv |
| dose event | the data rows in which the mean quality factor $\bar{Q}$ is above 2 | |
| dose rate | dose per time | Gy/h |
| equivalent dose $H_T$ | dose in an organ, weighted by the kind of particle. A protection quantity, not measured | Sv |
| event | one particle, with the particles that it sets free, that crosses the site | |
| EXPACS, PARMA | the program and the model of JAEA for cosmic-ray doses in the atmosphere | |
| Fano theorem | in the simple form of the task text: what counts is density times path length, so a thin gas can stand in for a speck of tissue | |
| fault | a reason why the values of data rows are wrong or missing, for example a high voltage away from its setpoint | |
| fold | the GPS fix with the largest longitude, where a route with wrong west longitudes turns back | |
| Forbush decrease | a sudden drop of GCR for some days after a cloud of solar wind passes the Earth | |
| galactic cosmic rays (GCR) | nuclei from outside the solar system, mostly protons | |
| gamma cutoff | the value of $y$ below which the Hawk calls counts and dose "gamma": 10 keV/µm | keV/µm |
| gamma dose | the dose of the events below the gamma cutoff | Gy |
| gas gain | the factor by which the avalanche multiplies the electrons | |
| Geiger–Müller counter | a gas counter whose pulses all have the same size. It counts, but does not measure energy | |
| GLE | ground level enhancement: a sudden rise of particles from the Sun that detectors on the ground see | |
| GPS fix | one position that the GPS measured: latitude, longitude and altitude at one time. A data row holds one fix or none | |
| GPS gap | data rows in a row without a GPS fix | |
| gray (Gy) | the unit of absorbed dose: 1 J/kg | |
| high-LET dose | the dose of the events above 25.6 keV/µm, the upper end of the hi-gain | Gy |
| great circle | the shortest path between two points on a sphere | |
| hi-gain, lo-gain | the two MCAs of the Hawk: 256 bins of 0.1 keV/µm, and 1024 bins of 1.5 keV/µm. Before version 2.0, a lo-gain bin is 1.0 keV/µm wide | |
| high voltage (HV) | the voltage on the anode | V |
| ion | an atom or molecule that has lost or gained an electron | |
| ionizing radiation | particles or photons that can make ions | |
| join | the lineal energy where the merged spectrum goes from the hi-gain to the lo-gain | keV/µm |
| LET $L$ | energy that a charged particle leaves per µm of its path | keV/µm |
| lineal energy $y$ | energy of one event in the site, divided by the mean chord length | keV/µm |
| MCA | multichannel analyser: it sorts pulses by height into a histogram | |
| mean chord length $\bar{l}$ | the average length of random straight lines through the site: $2d/3$ for a sphere | µm |
| mean quality factor $\bar{Q}$ | $H / D$ for a mixed field | |
| merged spectrum | one spectrum over the whole range of the Hawk, with each event in it once: the hi-gain channels below the join, then the lo-gain channels from the join up | |
| microdosimetry | the study of energy in tiny volumes, one event at a time | |
| orthographic map | a map that shows the Earth as you see it from far out in space | |
| overflow channel | the last channel of the hi-gain. It collects each event above the range of the hi-gain | |
| Poisson noise | the random spread of a count: about $\sqrt{N}$ for $N$ events | |
| proportional counter | a gas counter whose pulse size is in proportion to the energy | |
| quality factor $Q$ | a weight for harm, as a function of LET (ICRP 60) | |
| record | one piece of a binary file: a type, a length, a checksum and a payload | |
| rank correlation $\rho$ | Spearman's number from −1 to 1 for how well one quantity rises with another. It uses only the order of the values: 1 means that the two orders are the same | |
| section | a run of data rows in a row that share one fault, or that belong to the dose event | |
| setpoint | the high voltage that the detector tries to hold. The text table names it in its header | V |
| shift of the alpha peak | how far the alpha peak moves when the high voltage rises by 1 V, or the temperature by 1 °C | keV/µm per V, keV/µm per °C |
| sievert (Sv) | the unit of dose equivalent | |
| site | the tiny volume of tissue that the detector acts like: 2 µm across for the Hawk | µm |
| solar modulation | the drop of GCR when the Sun is active | |
| spectrum | a histogram of events over lineal energy | |
| start-up | the first data row of a run, alone off the setpoint while the high voltage settles | |
| TEPC | tissue-equivalent proportional counter | |
| text table | the text that the manufacturer's first program prints from a binary file: a header, then one data row per minute | |
| tissue-equivalent | made of nearly the same atoms as tissue, like A-150 plastic and TE gas | |
| UTC | the reference time of the world | |
| version 2.0 | the format of the binary files that the manufacturer's two programs read. The Hawk before it writes another type of spectrum record | |
| west flag | the fault in which the detector wrote east longitudes as west | |
| zero fix | a GPS fix at latitude 0°, longitude 0° and altitude 0 m: a fix that the GPS did not really measure | |
