# Aviation microdosimetry: an explainer

For a computer scientist with high-school physics. It explains the ideas and terms that
Task 2 needs, in the order that you need them. Read it once from top to bottom. Later, use
the [term list](#12-term-list).

A number marked *(ours)* is our own calculation, from the formulas in this text and the
inputs in [section 13](#13-sources). The other facts have a source there.

## Contents

1. [Radiation](#1-radiation)
2. [Cosmic radiation](#2-cosmic-radiation)
3. [Dose](#3-dose)
4. [Radiation quality](#4-radiation-quality)
5. [Lineal energy](#5-lineal-energy)
6. [The TEPC](#6-the-tepc)
7. [The Hawk](#7-the-hawk)
8. [From spectrum to dose](#8-from-spectrum-to-dose)
9. [Noise in counts](#9-noise-in-counts)
10. [GPS and time](#10-gps-and-time)
11. [Models](#11-models)
12. [Term list](#12-term-list)
13. [Sources](#13-sources)

## 1. Radiation

**Ionizing radiation** is a particle or a photon with enough energy to knock an electron out
of an atom. The atom that loses the electron becomes an **ion**. In a body, ions break
chemical bonds. A break in the DNA can kill a cell or change it.

Physics measures these energies in **electronvolts**. One electronvolt (eV) is the energy
that an electron gets when it crosses a voltage of 1 V: $1\ \mathrm{eV} = 1.602 \times 10^{-19}\ \mathrm{J}$.

| what | energy |
|:--|:--|
| one ion pair in a gas, on average | about 30 eV |
| one alpha particle from the source in the Hawk | 5.8 MeV = 5 800 000 eV |
| a typical cosmic-ray proton | about 1 GeV = 1 000 000 000 eV |

The particles that matter here:

| particle | charge | what it is | how it makes ions |
|:--|:--|:--|:--|
| photon (gamma ray, X-ray) | 0 | a packet of light energy | it gives its energy to an electron, and that electron makes the ions |
| electron | −1 | the light particle in the shell of an atom | directly, few ions per µm |
| muon | −1 or +1 | a heavier relative of the electron, 207 times its mass | directly, few ions per µm |
| proton | +1 | the nucleus of hydrogen | directly, more ions per µm when it is slow |
| neutron | 0 | a particle of the nucleus with no charge | it hits a nucleus (in tissue mostly hydrogen), and the recoil nucleus makes the ions |
| alpha particle | +2 | the nucleus of helium: 2 protons and 2 neutrons | directly, many ions per µm |
| heavy ion | +3 or more | the nucleus of a heavier atom, for example iron | directly, very many ions per µm |

A charged particle makes ions directly: its electric charge pulls on the electrons that it
passes. A neutral particle first gives its energy to a charged particle.

**One rule explains much of this task.** A charged particle makes more ions per µm when its
charge is larger and when it moves slower. The energy loss per µm grows about as
$z^2 / v^2$, with $z$ the charge number and $v$ the speed (the Bethe formula). So a slow
alpha particle ($z = 2$) makes its ions close together. A fast proton or muon ($z = 1$)
makes them far apart.

## 2. Cosmic radiation

**Cosmic rays** are particles from space that hit the Earth all the time. Two kinds matter
here:

- **Galactic cosmic rays (GCR)** come from outside the solar system. They are atomic nuclei,
  mostly protons. Most of the rest are helium nuclei, and about 1 % are heavier nuclei.
  Their rate is nearly steady.
- **Solar energetic particles (SEP)** come from bursts on the Sun. Most of them have too
  little energy to reach the ground. A **ground level enhancement (GLE)** is a rare burst
  that is strong enough for detectors on the ground to see. GLE 69 began at about
  06:48 UTC on 20 January 2005.

**Air shower.** A cosmic ray hits the nucleus of an air atom high in the atmosphere. The hit
makes new particles: neutrons, protons, pions and others. These hit more nuclei, or decay
into muons, electrons and photons. So one cosmic ray makes a cascade of many particles, like
the first ball that breaks the triangle in a game of pool. In a plane at cruise, the dose
comes from this cascade.

Three things set the dose rate in a plane:

| factor | effect | why |
|:--|:--|:--|
| altitude | at cruise, about 100 times the rate at sea level | air is a shield, and less air is above you. The number of shower particles peaks well above cruise altitude (the Pfotzer maximum) |
| latitude | more dose near the poles | Earth's magnetic field bends charged particles. Near the equator only the stiffest particles get through. Near the poles, soft particles get through too |
| solar activity | less dose when the Sun is active | the solar wind carries a magnetic field that keeps part of the GCR out. The activity of the Sun rises and falls in a cycle of about 11 years |

**Cutoff rigidity** puts a number on "stiff". Rigidity is momentum per charge, in gigavolts
(GV). A particle with a high rigidity bends less. The cutoff rigidity of a place is the
lowest rigidity that a particle needs to reach it. The cutoff is highest near the equator
and close to 0 near the magnetic poles.

A **Forbush decrease** is a sudden drop of GCR for some days. It comes after a cloud of
solar wind from a big burst on the Sun passes the Earth.

## 3. Dose

**Absorbed dose** is the energy that radiation leaves in matter, per kilogram:

$$
D = \frac{E}{m}
$$

Its unit is the **gray**: 1 Gy = 1 J/kg. The doses in this task are tiny, so the files use
prefixes:

| prefix | factor | example |
|:--|:--|:--|
| m (milli) | $10^{-3}$ | a year of aircrew dose, in mSv |
| µ (micro), also written `u` | $10^{-6}$ | dose rate in `example.dat`, in µGy/h |
| n (nano) | $10^{-9}$ | dose of one row of `task1`, in nGy |

**Dose rate** is dose per time, for example µGy/h. **Cumulative dose** is the sum of all
dose up to a time.

Dose works like rain in a rain gauge. The dose rate is how fast it rains. The cumulative
dose is the water in the gauge at the end of the flight.

An example from the first data row of `task1`: 1.539 nGy in about one minute. If the row
covers 56 s, the rate is 0.099 µGy/h. If it covers 60 s, the rate is 0.092 µGy/h *(ours)*.
So the rate depends on how long the measurement of one row lasted.

The dose depends on the material. The same radiation leaves a different energy per kilogram
in water, air or silicon. Radiation protection wants the dose in human tissue, so the
detector is made of materials that act like tissue ([section 6](#6-the-tepc)).

## 4. Radiation quality

The same dose does more harm when it comes from alpha particles than when it comes from
photons. Ions close together along a short track break both strands of the DNA in one place,
and the cell repairs that badly. Ions far apart make single breaks, and the cell repairs
these well.

**Linear energy transfer** (LET, symbol $L$) is the energy that a charged particle leaves
per µm of its path. Its unit is keV/µm.

| particle | LET in water |
|:--|:--|
| fast electron or muon | about 0.2 keV/µm |
| proton of 100 MeV | about 0.7 keV/µm |
| alpha particle of 5.8 MeV | about 80 keV/µm *(ours, Bethe formula)* |

"Low-LET" means below about 10 keV/µm, and "high-LET" means above. Slow protons, alpha
particles, heavier nuclei and the recoil nuclei from neutron hits are high-LET.

The **quality factor** $Q(L)$ turns LET into a weight for harm. ICRP Publication 60 defines
it, with $L$ in keV/µm:

$$
Q(L) = \begin{cases} 1 & L < 10 \\ 0.32\,L - 2.2 & 10 \le L \le 100 \\ 300 / \sqrt{L} & L > 100 \end{cases}
$$

| $L$ [keV/µm] | 1 | 10 | 50 | 100 | 129 | 1000 |
|:--|:--|:--|:--|:--|:--|:--|
| $Q$ | 1 | 1.0 | 13.8 | 29.8 | 26.4 | 9.5 |

$Q$ peaks at about 30 near 100 keV/µm. Above that it falls again: a very dense track spends
more energy than it needs to kill the cells that it hits.

**Dose equivalent** is the dose weighted by $Q$: $H = Q \cdot D$. Its unit is the
**sievert**. 1 Sv is also 1 J/kg, but weighted for harm. In a mixed field, each event gets
the $Q$ of its own LET, and the **mean quality factor** is $\bar{Q} = H / D$.

Three names sound alike. Keep them apart:

| name | formula | what it is |
|:--|:--|:--|
| dose equivalent $H$ | $Q(L) \cdot D$ | a quantity that a TEPC measures. The task and `example.dat` use it |
| ambient dose equivalent $H^*(10)$ | $H$ at 10 mm depth in a standard ball of tissue, 30 cm across | the quantity in which aviation instruments and models give results |
| equivalent dose $H_T$ | $w_R \cdot D$ in one organ, with a fixed weight $w_R$ per kind of particle | a quantity for protection rules. No instrument measures it directly |

**Typical numbers:**

- At cruise, the dose rate is about 100 times the rate at sea level.
- Aircrew on routes below about 9 km get less than 1 mSv per year. On long-haul polar
  routes they get about 6 mSv per year.
- In 2000, a Hawk on flights from London to New York measured about 31–36 µSv per flight.

## 5. Lineal energy

**Microdosimetry** studies how energy lands in tiny volumes, about the size of a part of a
cell. At this size, energy does not arrive as a smooth flow. It arrives in separate hits.
An **event** is one particle, with the particles that it sets free, that crosses the tiny
volume. The tiny volume is the **site**.

**Lineal energy** $y$ describes one event:

$$
y = \frac{\varepsilon}{\bar{l}}
$$

- $\varepsilon$ is the energy that the event leaves in the site, in keV.
- $\bar{l}$ is the **mean chord length** of the site, in µm. A chord is a straight line
  through the site. $\bar{l}$ is the average length of the chords over random lines. For a
  sphere of diameter $d$, $\bar{l} = 2d/3$.

So $y$ has the unit of LET, keV/µm. But the two are different things:

- LET belongs to the particle. It is the average energy loss per µm along its track.
- $y$ belongs to one event in one site. It changes with the length of the chord: a particle
  that only touches the edge of the site leaves little energy. So $y$ is a random number.
- In the simple case, a particle with a constant LET crosses the sphere along a random
  chord. Then the average of $y$ equals the LET. So $y$ can stand in for $L$ in $Q(L)$. The
  Hawk does exactly this: its Q table is $Q(L)$ of ICRP 60 with $y$ in place of $L$. Its
  value at 10.05 keV/µm is $1.016 = 0.32 \times 10.05 - 2.2$.

The **lineal energy spectrum** is a histogram: the number of events $n_i$ in each bin $i$
of $y$. Two views of the same histogram:

- The **frequency view** counts the events in each bin. Most events have a small $y$.
- The **dose view** shows the share of the dose in each bin. An event leaves energy in
  proportion to its $y$, so the share of bin $i$ is $n_i y_i / \sum_j n_j y_j$.

Think of the payments from a bank account. Most payments are small, like a coffee. But most
of the money goes out in a few big payments, like the rent. The frequency view counts the
payments. The dose view shows where the money goes.

The standard plot of a spectrum puts $y \, d(y)$ on the vertical axis and $y$ on a log axis.
Here $d(y)$ is the share of the dose per unit of $y$. On this plot, equal areas under the
curve mean equal shares of the dose.

Two means sum up a spectrum. The frequency mean is $y_F = \sum n_i y_i / \sum n_i$. The dose
mean is $y_D = \sum n_i y_i^2 / \sum n_i y_i$.

## 6. The TEPC

A **tissue-equivalent proportional counter** (TEPC) measures $y$ event by event. From the
spectrum it gets $D$, $H$ and $\bar{Q}$. It has three main parts:

1. **Wall**: a hollow sphere of A-150. A-150 is a plastic that conducts electricity and has
   nearly the same atoms as muscle: hydrogen, carbon, nitrogen and oxygen. The sphere of the
   Hawk is 125.73 mm across ([figure 1](../../../assignments/2/figure1.png)).
2. **Gas**: a tissue-equivalent gas at low pressure, 933.3 Pa = 7.0 torr. That is about
   1/100 of the air pressure at sea level. Propane-based tissue-equivalent gas is a mix of
   propane, CO₂ and N₂, so it has the same elements as tissue.
3. **Anode**: a thin wire through the centre, at a high voltage (HV) against the wall. In
   `task1` the HV is about 735 V, written as `-735`.

**Why the gas is thin.** For energy loss, what counts is the mass that a particle crosses:
the density times the length of its path. The task text gives this as the simple form of
the **Fano theorem**. The gas is about 60 000 times less dense than tissue. So along its
diameter, a 12.6 cm ball of the gas holds as much mass as a ball of tissue 2.08 µm across
*(ours)*. It works like a map at a scale of 1 to 60 000. So the detector acts like a speck
of tissue 2 µm across. That is the site size of the Hawk.

**How one hit becomes a number:**

1. A charged particle crosses the gas and frees electrons. Their number is in proportion to
   the energy $\varepsilon$ that it leaves: about one electron per 30 eV.
2. The electrons drift to the anode.
3. Near the thin wire the electric field is very strong. Between two collisions, each
   electron gets enough energy to free more electrons. This is an **avalanche**: one
   electron becomes hundreds or thousands. This factor is the **gas gain**.
4. The final pulse stays in proportion to $\varepsilon$. That is why the counter is
   "proportional". A Geiger–Müller counter uses a stronger field. All its pulses have the
   same size, so it can count events but cannot measure their energy.
5. An amplifier shapes the pulse. A **multichannel analyser** (MCA) measures the height of
   the pulse and adds 1 to the bin for that height. A bin of an MCA is a **channel**. After
   one minute, the MCA holds a histogram: the spectrum of that minute.
6. **Calibration** maps channel numbers to $y$.

The gas gain changes steeply with the HV and with the gas. So when the HV drifts, the same
event lands in a different channel. [Section 7](#7-the-hawk) shows how the Hawk finds such a
drift.

**Dead time.** While the electronics handle one pulse, they cannot count the next one. A
**dead-time correction** factor of 1 or more scales the counts back up. In `task1` it is
about 1.0001, because the count rate is low.

## 7. The Hawk

The Hawk is a TEPC from Far West Technology (USA), built in cooperation with NASA. It fits
in a case 65 cm long and 20 cm across ([figure 1](../../../assignments/2/figure1.png)), and it
can run for days on batteries. In 2000–2001, UK researchers flew a prototype on 74 flights
of Virgin Atlantic.

**Two MCAs.** Every pulse goes to both:

| MCA | channels | bin width | range |
|:--|:--|:--|:--|
| hi-gain | 256 | 0.1 keV/µm | 0–25.6 keV/µm |
| lo-gain | 1024 | 1.5 keV/µm | 0–1536 keV/µm |

The hi-gain MCA shows the low part in fine detail. Most events are there. The lo-gain MCA
covers the full range, but in coarse bins.

**How to join the two.** Each pulse is counted in both spectra, whatever its size. So you
cannot add the two spectra, and you cannot just put one after the other:

- The lo-gain spectrum holds all the small pulses again, in its first bins.
- If the hi-gain MCA counts a pulse that is too big for its range, its last bin collects
  all the big pulses.

Each of these makes a false peak at the joint. The rule is: take hi-gain for
$y < 25.6$ keV/µm, and lo-gain for $y \ge 25.6$ keV/µm. The spectra that the organizers give
in `spectra_*.dat` have this layout: 0.0 to 25.5 in steps of 0.1, then 27.0 to 1534.5 in
steps of 1.5.

To draw the joined spectrum on one axis, divide each count by the width of its bin. If you
do not, the lo-gain part looks 15 times too high, because its bins are 15 times wider.

**Gamma cutoff.** The header of `task1` sets `Gamma Cutoff Kev 10`. We read it as
10 keV/µm, the value where $Q$ starts to rise. The file calls the counts and the dose below
the cutoff "gamma". In fact this part holds all low-LET events: from photons, electrons,
muons and fast protons.

**The built-in alpha source.** The Hawk holds a small source of curium-244 in a chamber that
it can open. Cm-244 has a half-life of 18.1 years. Its alpha particles have about 5.8 MeV.
When the chamber is open, the alphas cross the gas and make a peak in the spectrum. The
task text says that with correct settings, this peak is at 129 keV/µm.

**Why 129 keV/µm.** Suppose that the alphas fly through the centre. Then each one crosses a
full diameter $d$ and leaves $\varepsilon = L\,d$. So:

$$
y = \frac{\varepsilon}{\bar{l}} = \frac{L\,d}{2d/3} = 1.5\,L
$$

In propane-based tissue-equivalent gas, a 5.8 MeV alpha has $L \approx 86$ keV/µm *(ours,
simple Bethe formula)*. So $y \approx 130$ keV/µm, close to the 129 keV/µm of the task.

The peak works like a ruler of known length. If it shows at 126 keV/µm instead of 129, the
gain has drifted. Then every $y$ in the spectrum is wrong by the same factor.

**What drifts, in the files of the task:**

| cause | what the data shows | file |
|:--|:--|:--|
| high voltage | the alpha peak moves from 123.0 keV/µm at 700 V to 133.5 keV/µm at 800 V. It is at 129.0 at 760 V | `spectra_voltage_dependence.dat` |
| temperature | the low part of the spectrum moves by 0.3 keV/µm per 10 °C. The alpha peak stays at 129.0 | `spectra_tem_dependence.dat` |

The task gives a simple rule: each 1 keV/µm shift of the alpha peak changes the dose by
about 15 %. Compare it with pure scaling *(ours)*. If a drift scales every $y$ by one
factor, the dose changes by the same factor, because the dose is a sum of $y$
([section 8](#8-from-spectrum-to-dose)). A shift of 1 keV/µm at 129 keV/µm is 0.8 %. So the
15 % rule does not come from pure scaling.

## 8. From spectrum to dose

Take one minute of data, with $n_i$ events in bin $i$ at the lineal energy $y_i$. Each
event leaves the energy $\varepsilon_i = y_i \bar{l}$. The dose is the total energy divided
by the mass $m$ of the gas:

$$
D = \frac{\bar{l}}{m} \sum_i n_i y_i = k \sum_i n_i y_i
$$

The site has the diameter $d_t = d \, \rho_g / \rho_t$. Here $d$ is the diameter of the gas
ball, $\rho_g$ the density of the gas, and $\rho_t$ = 1 g/cm³ the density of tissue. So
$\bar{l} = 2 d_t / 3$, and the mass of the gas is $m = \rho_g \pi d^3 / 6$. The density of
the gas cancels:

$$
k = \frac{\bar{l}}{m} = \frac{4}{\pi \rho_t d^2}
$$

So $k$ depends only on the size of the ball. For the Hawk, $k \approx 0.0129$ nGy per
keV/µm *(ours)*. From the same spectrum:

| quantity | formula |
|:--|:--|
| dose equivalent | $H = k \sum_i n_i y_i \, Q(y_i)$ |
| mean quality factor | $\bar{Q} = H / D$ |
| dose of the high-LET events | the sum for $D$, over $y_i > 25.6$ keV/µm only |
| rate | the dose divided by the time that the data covers |
| cumulative dose | the running sum of the dose over time |

The high-LET events are the lo-gain part above the hi-gain range. Sub-task 5 asks for their
cumulative dose.

An example: the first rows of `task1` have about 95 events and 1.5 nGy per row. With
$k = 0.0129$ nGy per keV/µm, the mean $y$ is about 1.2 keV/µm *(ours)*. It is small, because
most events are low-LET.

The Hawk writes its own $D$, $H$ and $\bar{Q}$ for each minute. Real instruments also use
calibration factors. The header of `task1` has an `Adjustment Constant` of 0.7860. For their
Hawk, Taylor et al. used a calibration factor of 1.30.

## 9. Noise in counts

Particles arrive at random times. If on average $N$ events arrive per minute, the number in
one minute varies by about $\sqrt{N}$. This is **Poisson noise**. The relative noise is
$1/\sqrt{N}$.

An example: 90 events per minute vary by about ±9.5, that is ±10.5 % *(ours)*. So a change
of 10 % from one minute to the next is normal noise, not a fault. An average over $k$
minutes divides the relative noise by $\sqrt{k}$.

The dose is noisier than the counts. One alpha at 129 keV/µm leaves as much energy as about
100 events at 1.2 keV/µm. So a few large events can move the dose of one minute a lot.

## 10. GPS and time

- **UTC** (Coordinated Universal Time) is the reference time of the world. It has no summer
  time. GPS receivers give UTC.
- **Latitude** is the angle north (+) or south (−) of the equator. **Longitude** is the
  angle east (+) or west (−) of the Greenwich meridian, 0°. The Hawk writes a number and a
  letter: `N` or `S`, `E` or `W`. Software uses the signed number.
- A **GPS fix** is a computed position. A fix with altitude needs signals from at least 4
  satellites. The status `Only2Sat` means, by its name, that only 2 satellites were in view.
  That gives no fix.
- **Great-circle distance** is the shortest distance between two points on a sphere. The
  haversine formula computes it. Distance divided by time gives the ground speed.
- Rough limits of an airliner: a ground speed of about 250 m/s (900 km/h) at cruise, more
  with a strong tail wind. A climb or descent rate of about 5–15 m/s.

## 11. Models

**EXPACS** is a free program from the Japan Atomic Energy Agency (JAEA). It computes the
cosmic-ray fluxes and doses at any place in the atmosphere, for a given date, position and
altitude. Its outputs include the ambient dose equivalent $H^*(10)$, the effective dose and
the absorbed dose in air. Inside it runs **PARMA**, a model fitted to large computer
simulations of air showers. EXPACS is an Excel file. PARMA also comes as Fortran and C++
code, which computes many points at once.

The main inputs are the altitude, the cutoff rigidity (from latitude and longitude) and the
solar activity on that date.

A model gives a value to compare with the Hawk along a route. PARMA models only the GCR. So
a measured dose far above the model points to a fault, or to a burst from the Sun.

**CARI-7**, from the US Federal Aviation Administration, is another such code. Taylor et al.
found that an older version of CARI gave about 20 % less dose than the Hawk measured.

## 12. Term list

| term | meaning | unit |
|:--|:--|:--|
| absorbed dose $D$ | energy that radiation leaves per kg of matter | Gy |
| alpha particle | a helium nucleus, charge +2 | |
| alpha peak | the peak that the Cm-244 source of the Hawk makes in the spectrum | keV/µm |
| ambient dose equivalent $H^*(10)$ | dose equivalent at 10 mm depth in a standard ball of tissue. Instruments and models give it | Sv |
| anode | the thin wire in the centre of the TEPC. It collects the electrons | |
| avalanche | the chain in which each electron near the anode frees more electrons | |
| calibration | the map from channel numbers to lineal energy | |
| channel | one bin of an MCA | |
| cumulative dose | the sum of all dose up to a time | Gy |
| cutoff rigidity | the lowest rigidity that a particle needs to reach a place through Earth's magnetic field | GV |
| dead time | the time after a pulse in which the electronics cannot count | s |
| dose equivalent $H$ | dose weighted by the quality factor: $H = Q \cdot D$ | Sv |
| dose rate | dose per time | Gy/h |
| equivalent dose $H_T$ | dose in an organ, weighted by the kind of particle. A protection quantity, not measured | Sv |
| event | one particle, with the particles that it sets free, that crosses the site | |
| EXPACS, PARMA | the program and the model of JAEA for cosmic-ray doses in the atmosphere | |
| Fano theorem | in the simple form of the task text: what counts is density times path length, so a thin gas can stand in for a speck of tissue | |
| Forbush decrease | a sudden drop of GCR for some days after a cloud of solar wind passes the Earth | |
| galactic cosmic rays (GCR) | nuclei from outside the solar system, mostly protons | |
| gamma cutoff | the value of $y$ below which the Hawk calls counts and dose "gamma": 10 keV/µm | keV/µm |
| gas gain | the factor by which the avalanche multiplies the electrons | |
| Geiger–Müller counter | a gas counter whose pulses all have the same size. It counts, but does not measure energy | |
| GLE | ground level enhancement: a burst of particles from the Sun that detectors on the ground see | |
| gray (Gy) | the unit of absorbed dose: 1 J/kg | |
| hi-gain, lo-gain | the two MCAs of the Hawk: 256 bins of 0.1 keV/µm, and 1024 bins of 1.5 keV/µm | |
| high voltage (HV) | the voltage on the anode | V |
| ion | an atom or molecule that has lost or gained an electron | |
| ionizing radiation | particles or photons that can make ions | |
| LET $L$ | energy that a charged particle leaves per µm of its path | keV/µm |
| lineal energy $y$ | energy of one event in the site, divided by the mean chord length | keV/µm |
| MCA | multichannel analyser: it sorts pulses by height into a histogram | |
| mean chord length $\bar{l}$ | the average length of random straight lines through the site: $2d/3$ for a sphere | µm |
| mean quality factor $\bar{Q}$ | $H / D$ for a mixed field | |
| microdosimetry | the study of energy in tiny volumes, one event at a time | |
| Poisson noise | the random spread of a count: about $\sqrt{N}$ for $N$ events | |
| proportional counter | a gas counter whose pulse size is in proportion to the energy | |
| quality factor $Q$ | a weight for harm, as a function of LET (ICRP 60) | |
| sievert (Sv) | the unit of dose equivalent | |
| site | the tiny volume of tissue that the detector acts like: 2 µm across for the Hawk | µm |
| solar modulation | the drop of GCR when the Sun is active | |
| spectrum | a histogram of events over lineal energy | |
| TEPC | tissue-equivalent proportional counter | |
| tissue-equivalent | made of nearly the same atoms as tissue, like A-150 plastic and TE gas | |
| UTC | the reference time of the world | |

## 13. Sources

1. ICRP, *1990 Recommendations of the International Commission on Radiological
   Protection*, ICRP Publication 60, Annals of the ICRP 21 (1–3), 1991. $Q(L)$.
2. ICRU Report 36, *Microdosimetry*, 1983. Lineal energy, mean chord length, $d(y)$.
3. ICRU Report 31, *Average Energy Required to Produce an Ion Pair*, 1979. About 30 eV per
   ion pair.
4. ICRU Report 84, *Reference Data for the Validation of Doses from Cosmic-Radiation
   Exposure of Aircraft Crew*, 2010.
   <https://www.icru.org/report/reference-data-for-the-validation-of-doses-from-cosmic-radiation-exposure-of-aircraft-crew-icru-84/>
5. G. C. Taylor et al., *The evaluation and use of a portable TEPC system for measuring
   in-flight exposure to cosmic radiation*, Radiation Protection Dosimetry 99 (1–4),
   435–438, 2002. Hawk flights, 31–36 µSv London–New York, factor 1.30, CARI 20 % low.
   <https://www.mssl.ucl.ac.uk/cosrad/Website/Publications/rpdp2002991_4435.pdf>
6. DTIC report ADA548784: the Hawk acts like a site 2 µm across.
   <https://apps.dtic.mil/sti/pdfs/ADA548784.pdf>
7. T. Sato, *Analytical model for estimating terrestrial cosmic ray fluxes nearly anytime
   and anywhere in the world: extension of PARMA/EXPACS*, PLoS ONE 10(12): e0144679, 2015.
   <https://doi.org/10.1371/journal.pone.0144679>. EXPACS:
   <https://phits.jaea.go.jp/expacs/top-eng.htm>
8. GLE 69: <https://arxiv.org/pdf/1610.04635> and
   <https://heliowiki.smce.nasa.gov/wiki/index.php/Solar_Cosmic_Rays_of_the_GLE_on_20_January_2005>
9. Cm-244, half-life and alpha energy: <https://www.nndc.bnl.gov/ensnds/244/Cm/adopted.pdf>
   and <https://atom.kaeri.re.kr/cgi-bin/nuclide?nuc=Cm244>
10. Propane-based tissue-equivalent gas:
    <https://pdg.lbl.gov/2008/AtomicNuclearProperties/HTML_PAGES/264.html> and
    <https://physics.nist.gov/PhysRefData/XrayMassCoef/ComTab/tepropane.html>
11. Aircrew doses per year:
    <https://www.iaea.org/services/networks/orpnet/workers-and-radiation-at-workplaces/aircrew-and-space-crew>
    and <https://iaea.org/sites/default/files/20/11/rasa-cosmic.pdf>
12. Dose rate at cruise about 100 times sea level: UK Ministry of Defence, JSP 392,
    chapter 33.
    <https://assets.publishing.service.gov.uk/media/67d9559aa87d546feeda014f/Chapter_33_-_radiation_safety_arrangements_for_exposure_to_cosmic_radiation.pdf>
13. Particle Data Group, *Review of Particle Physics*: the sections "Cosmic rays" and
    "Passage of particles through matter". Composition of GCR, the Bethe formula, about
    0.2 keV/µm for fast muons. <https://pdg.lbl.gov>
14. NIST PSTAR and ASTAR, stopping powers of protons and alpha particles.
    <https://physics.nist.gov/PhysRefData/Star/Text/programs.html>
15. For depth: H. H. Rossi and M. Zaider, *Microdosimetry and its Applications*, Springer,
    1996. L. Lindborg and A. Waker, *Microdosimetry: Experimental Methods and
    Applications*, CRC Press, 2017.

**Inputs of the *(ours)* numbers:**

- Sphere 125.73 mm across, gas at 933.3 Pa: [figure 1](../../../assignments/2/figure1.png).
  Gas at 20 °C: our assumption.
- Propane-based tissue-equivalent gas: 55 % propane, 39.6 % CO₂ and 5.4 % N₂ by volume, so
  43.19 g/mol. These shares give the element shares of source 10: H 0.103, C 0.569,
  N 0.035, O 0.293.
- The Bethe formula with no corrections. The mean excitation energy is 59.5 eV for the gas
  (source 10) and 75 eV for water.
- 1 keV = 1.602 × 10⁻¹⁶ J.
