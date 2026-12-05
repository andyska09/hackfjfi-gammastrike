# Solution

Our tools read, check, correct and plot the data of the Hawk TEPC, a detector that measures
cosmic radiation on board aircraft. Each result is checked against the values that the
detector wrote, against the manufacturer's programs, against a physical limit, or against
data that we hide or change on purpose.

## Text table to time series

The input is a text table of the manufacturer's program. The output has one line per data
row. The short form has six columns:

| column | unit | value |
|:--|:--|:--|
| time | UTC | the date and the time of the data row |
| latitude | deg | the latitude of the GPS fix: + north, − south |
| longitude | deg | the longitude of the GPS fix: + east, − west |
| altitude | m | the altitude of the GPS fix |
| dose rate $\dot D$ | µGy/h | $\dot D = D / t$ |
| dose equivalent rate $\dot H$ | µSv/h | $\dot H = H / t$ |

The full form has nine more columns:

| column | unit | value |
|:--|:--|:--|
| high voltage $U$ | V | the high voltage of the data row |
| HV current | µA | the current of the high voltage supply |
| temperature $T$ | °C | the temperature inside the detector |
| GPS status | | the state of the GPS, as the detector wrote it |
| total counts | 1/min | the events of the data row |
| gamma counts | 1/min | the events below the gamma cutoff |
| gamma dose rate $\dot D_\gamma$ | µGy/h | $\dot D_\gamma = D_\gamma / t$ |
| quality factor | | the mean quality factor that the detector wrote |
| dead time correction | | the dead time factor that the detector wrote |

| symbol | meaning | value |
|:--|:--|:--|
| $D$ | the dose of the data row, in the unit of that row: pGy, nGy, µGy or mGy | |
| $D_\gamma$ | the gamma dose of the data row, in the unit of that row: pGy, nGy, µGy or mGy | |
| $H$ | the dose equivalent of the data row, in the unit of that row: pSv, nSv, µSv or mSv | |
| $t$ | the time that one data row covers | 1 min |

- A data row starts with a time, with or without a comma before it, and holds each value up to the
  dead time correction.
- The values from the dose on count without the empty fields between them.
- A data row without a GPS fix gets missing values for latitude, longitude and altitude.
- Each output number keeps every digit of the text table.
- The conversion stops at a data row that has a unit other than V, µA, °C, m and the units
  of the table above.
- Check: in every data row, $\dot H / \dot D$ equals the quality factor $Q$ that the detector
  wrote, within the rounding of the printed numbers.
- Check: $t$ is the same for every data row. The time from one data row to the next is 56 s
  to 64 s, and 42 s for the last data row. For a time that is 10 % longer, $D$ is
  0.6 % ± 0.6 % larger.
- Check: in each data row of the two binary files of version 2.0, the dead time factor equals
  $1 / (1 - N \tau / t)$, with the total counts $N$ of the data row and $\tau$ = 64.0002 µs, within the
  rounding of the printed number.

## Shift of the alpha peak

The input is a set of spectra of the alpha source. Each spectrum belongs to one high voltage,
or each spectrum belongs to one temperature. The output is the shift of the alpha peak: per
volt $g_U$, or per degree $g_T$.

1. The peak channel of a spectrum is the channel with the most counts above $y_p$.
2. A bell curve is fitted to the counts $n$ of the peak channel and of $m$ channels on each
   side of it. Its centre $c$ is the position of the alpha peak.
3. A straight line is fitted to the positions over the high voltages, or over the
   temperatures. Its slope is the shift of the alpha peak.

$$
n(y) = a \exp\left(-\frac{(y - c)^2}{2 w^2}\right)
$$

| symbol | meaning | value | source |
|:--|:--|:--|:--|
| $y_p$ | the lineal energy above which the peak channel lies | 60 keV/µm | ours |
| $m$ | the channels on each side of the peak channel | 20 | ours |
| $a$, $w$ | the height and the width of the bell curve | | |

- Check: every position of the voltage spectra lies within 0.02 keV/µm of the straight line.
- Check: at 760 V the alpha peak lies within 0.05 keV/µm of 129 keV/µm, the position that
  the task text gives.
- Check: $g_U$ = 0.100 keV/µm per V and $g_T$ = −0.030 keV/µm per °C, each to 0.001.

## Corrections

The input is the data rows of a text table, the high voltage setpoint in the header of that
table, and the two shifts of the alpha peak. The output has two parts:

- the time series of the first section, with one more column that names the corrections of
  each data row;
- a list of sections. It gives the kind, the first time, the last time, the number of data
  rows and the correction of each section, in the order of the first time.

| section | sign in the data | correction |
|:--|:--|:--|
| zero fix | a GPS fix at latitude 0°, longitude 0° and altitude 0 m | zero fix removed: the data row loses its GPS fix |
| west flag | no GPS fix has an east longitude, and the fold is neither the first nor the last GPS fix | longitude flipped: each GPS fix up to and including the fold gets the opposite sign of its longitude |
| GPS gap | data rows in a row without a GPS fix | position filled, if a GPS fix stands before the gap and a GPS fix stands after it |
| speed | $v > v_a$ | none |
| dose event | $\dot H / \dot D > \bar Q_e$ | none |
| constant temperature | more than $n_c$ data rows in a row with the same temperature | none |
| constant voltage | more than $n_c$ data rows in a row with the same high voltage | none |
| start-up | the first data row alone has $\lvert \Delta U \rvert > b_U$ | none |
| voltage | $\lvert \Delta U \rvert > b_U$ in a data row outside the start-up section | voltage corrected |
| temperature | $\lvert \Delta T \rvert > b_T$ | temperature corrected |

A filled position lies on the great circle between the GPS fix before the gap and the GPS fix
after it. Its altitude lies on the straight line between their altitudes.

$$
f = \frac{t - t_0}{t_1 - t_0}, \qquad
\mathbf{p} = \frac{\sin((1 - f)\,\theta)\,\mathbf{p}_0 + \sin(f\,\theta)\,\mathbf{p}_1}{\sin\theta}, \qquad
h = h_0 + f\,(h_1 - h_0)
$$

The speed $v$ of a data row is the length of the great circle from the position of the data
row before it, divided by the time between the two data rows:

$$
v = \frac{R\,\theta_v}{\Delta t}
$$

The voltage correction and the temperature correction change the part of the dose rate and
of the dose equivalent rate above the gamma cutoff:

$$
\Delta y = g_U\,\Delta U + g_T\,\Delta T
$$

$$
\dot D' = \dot D_\gamma + \frac{\dot D - \dot D_\gamma}{1 + k\,\Delta y}, \qquad
\dot H' = \dot D_\gamma + \frac{\dot H - \dot D_\gamma}{1 + k\,\Delta y}
$$

| symbol | meaning | value | source |
|:--|:--|:--|:--|
| $\bar Q_e$ | the mean quality factor above which a data row belongs to the dose event | 2 | ours |
| $v_a$ | the highest speed of an airliner over the ground | 1200 km/h | ours |
| $R$ | the radius of the Earth | 6371 km | |
| $\theta_v$ | the angle between the unit vectors of the two positions | | |
| $\Delta t$ | the time between the two data rows | | |
| $n_c$ | the longest run of one temperature, or of one high voltage, without a fault | 60 data rows | ours |
| $\Delta U$ | $\lvert U \rvert - \lvert U_s \rvert$, with the high voltage setpoint $U_s$. It counts as 0 in a data row without a voltage section | | |
| $\Delta T$ | the temperature minus the median temperature of all data rows. It counts as 0 in a data row without a temperature section | | |
| $b_U$ | the largest $\lvert \Delta U \rvert$ without a fault. At $\lvert \Delta U \rvert = b_U$, the factor $1 + k\,g_U\,b_U$ of the voltage correction is 1.03: a change of 3 % in the dose above the gamma cutoff | 2 V | ours |
| $b_T$ | the largest $\lvert \Delta T \rvert$ without a fault | 2 °C | ours |
| $k$ | the change of the dose per shift of the alpha peak | 0.15 per keV/µm | task text |
| $t$, $t_0$, $t_1$ | the time of the data row, of the GPS fix before the gap and of the GPS fix after it | | |
| $\mathbf{p}$, $\mathbf{p}_0$, $\mathbf{p}_1$ | the unit vectors from the centre of the Earth to the three positions | | |
| $\theta$ | the angle between $\mathbf{p}_0$ and $\mathbf{p}_1$ | | |
| $h$, $h_0$, $h_1$ | the three altitudes | | |
| $\dot D'$, $\dot H'$ | the corrected dose rate and the corrected dose equivalent rate | | |

- The order is: zero fixes, west flag, GPS gaps, speed, dose event, constant temperature,
  constant voltage, start-up, voltage and temperature.
- The column of corrections holds the corrections of the data row in that order, with a `+`
  between them. A data row without a correction holds `none`.
- The fold is the GPS fix with the largest longitude.
- Check: 17 GPS fixes in a row are hidden on a straight part of the route and filled again.
  Each filled position lies within 5 km of the hidden GPS fix.
- Check: a voltage section is planted into nine data rows of the dose event, with the
  formulas above. The list of sections names these nine data rows, and their dose rate
  returns to its value.

## Time series to figures

The input is a time series of one of the sections above. The figures use its first six
columns. The output is three figures.

| figure | content |
|:--|:--|
| map | the GPS fixes on an orthographic map, centred on the middle of the fixes. The map spans the fixes and 5° more on each side. The colour of a fix gives its dose rate. The first and the last fix carry their time |
| dashboard | three panels: the dose rate and the dose equivalent rate over time, on one axis; the altitude over time, on the same time axis; the dose rate against the altitude, with their rank correlation outside the dose event. A band marks the dose event in both time panels. A second colour marks its data rows in the third panel |
| globe | an interactive 3D view in the browser. The route floats above a globe with land and coastlines, at the distance $R + s h$ from the centre. A curtain hangs from the ground up to the route. The colour of the route and of the curtain gives the dose rate. A hover on a fix gives its time, position, altitude, dose rate, dose equivalent rate and $\dot H / \dot D$ |

| symbol | meaning | value | source |
|:--|:--|:--|:--|
| $s$ | the stretch of the altitude | 100 | ours |
| $h$ | the altitude of the GPS fix | | |

- Each figure shows every data row as the time series gives it. A data row without a GPS fix
  leaves a gap in the route and in the altitude.
- Every axis and every colour scale of a dose rate or a dose equivalent rate is logarithmic.
- A data row belongs to the dose event by the sign of the corrections:
  $\dot H / \dot D > \bar Q_e$.
- The land and the coastlines come from Natural Earth, at the scale 1:110 million.
- Check: the dose rate follows the altitude. Over all data rows with a GPS fix outside the
  dose event, the rank correlation $\rho$ of the dose rate and the altitude is at least 0.9.

## Uncorrected and corrected time series to a figure

The input is the full time series before the corrections, the full time series after them,
and the list of sections. The output is one figure.

| panel | content |
|:--|:--|
| map | the uncorrected route and, on top of it, the corrected route, on an orthographic map. A mark shows each filled position. A dotted line lies on each speed section. The first and the last GPS fix of the corrected route carry their time. The key names each removed zero fix |
| zoom | the GPS fixes with a flipped longitude, on a larger scale. The first of them carries its longitude before and after the correction |
| rates | the dose rate and the dose equivalent rate over time, uncorrected and corrected, on one logarithmic axis |
| change | the change of the dose rate, $(\dot D' / \dot D - 1) \cdot 100$, and the same change of the dose equivalent rate, in percent over time. The largest and the smallest change carry their value and their time |
| detector | the high voltage and the temperature over time, each with the two edges of its normal range: the median $\pm b_U$, and the median $\pm b_T$ |

- The map spans both routes without the zero fixes, and 5° more on each side. The zoom spans
  its GPS fixes and 3° more on each side.
- The rates, the change and the detector panel share one time axis.
- A band marks a section in these three panels, from 30 s before its first time to 30 s after
  its last time. The rates panel marks the dose event, the voltage, the temperature, the
  constant temperature and the constant voltage sections. The change panel marks the voltage
  and the temperature sections. The detector panel marks the voltage, the temperature, the
  constant temperature and the constant voltage sections.
- A high voltage more than $6\,b_U$ from its median, or a temperature more than $6\,b_T$ from
  its median, lies off the scale. A mark at the edge of the detector panel gives its value
  and its time.

## Spectra to a figure

The input is the set of spectra of the section on the shift of the alpha peak. The output is
one interactive figure in the browser, with a slider over the high voltages or over the
temperatures.

| panel | content |
|:--|:--|
| low end | the counts per channel of the hi-gain MCA, from 0 to 5 keV/µm |
| alpha peak | the counts per channel of the lo-gain MCA, from 60 to 200 keV/µm, with a line at 129 keV/µm and a line at the position of the alpha peak |

- The slider selects one spectrum. Both panels show it, and the figure writes its high voltage
  or temperature and the position of its alpha peak.
- Both panels also show the reference spectrum at all times: the spectrum whose alpha peak
  lies nearest to 129 keV/µm.
- The title gives the shift of the alpha peak.

## Binary file to cumulative dose and merged spectrum

The input is a binary file of the Hawk. The output has four parts:

- the text table and the spectra of the hi-gain and of the lo-gain, as the manufacturer's two programs
  print them;
- the cumulative dose over time;
- the merged spectrum;
- if two data rows in a row have $\lvert \Delta U \rvert > b_U$, two more merged spectra: before and after the fault;
- one figure.

1. The manufacturer's two programs run in a DOS emulator, on a copy of the binary file in the format of
   version 2.0: see the section on the records. The first program
   prints the text table. The second program adds up the spectra of all data rows from 1 January of the
   year 00 to 31 December of the year 99. It prints the number and the counts of each channel of the
   hi-gain and of the lo-gain.
2. The first section reads the data rows of the text table.
3. Each data row adds its dose and its dose equivalent to the cumulative dose: once as the detector wrote
   them, and once times its dead time factor.
4. The merged spectrum takes the hi-gain channels below the join, then the lo-gain channels from the join
   up.
5. The spectrum before the fault adds up the spectra of the binary file of the data rows up to and including
   the first of two data rows in a row with $\lvert \Delta U \rvert > b_U$. The spectrum after the fault adds up those of the
   data rows after it. Each one merges as in step 4.

The cumulative dose has one line per data row:

| column | unit | value |
|:--|:--|:--|
| time | clock of the detector | the date and the time of data row $j$ |
| cumulative dose | µGy | $\sum_{i \le j} D_i$ |
| cumulative dose equivalent | µSv | $\sum_{i \le j} H_i$ |
| cumulative dose with the dead time factor | µGy | $\sum_{i \le j} F_i\,D_i$ |
| cumulative dose equivalent with the dead time factor | µSv | $\sum_{i \le j} F_i\,H_i$ |

The merged spectrum has one line per channel:

| column | unit | value |
|:--|:--|:--|
| lower edge | keV/µm | $\delta\,q$ |
| width | keV/µm | $\delta$ |
| counts | | the counts $n$ of the channel, as the second program prints them |

The figure has four panels:

| panel | content |
|:--|:--|
| cumulative dose | the four sums of the cumulative dose over time, on one axis |
| high voltage | the high voltage over time, with the two edges of its normal range: the setpoint $\pm\,b_U$ |
| spectra | the merged spectrum in counts per keV/µm, $n / \delta$, on two logarithmic axes. The hi-gain and the lo-gain lie behind it, each with all its channels. A line marks the join. A label gives the counts of the last hi-gain channel |
| dose distribution | $y\,d(y)$ of each channel of the merged spectrum, on a logarithmic axis of $y$ |

$$
y\,d(y) = \frac{y^2\,n}{\delta \sum_r y_r\,n_r}, \qquad y = \delta\,q + \frac{\delta}{2}
$$

| symbol | meaning | value | source |
|:--|:--|:--|:--|
| $D_i$, $H_i$ | the dose and the dose equivalent of data row $i$ | | |
| $F_i$ | the dead time factor of data row $i$ | | |
| $q$ | the number of a channel in its MCA, from 0 | | |
| $\delta$ | the width of a channel | 0.1 keV/µm in the hi-gain. The header of the text table gives the width of the lo-gain: 1.5 keV/µm in version 2.0, 1.0 keV/µm in the format before it | [Meier et al. 2016](../papers/bibliography_index.md) |
| $y_J$ | the join | the highest edge of a lo-gain channel that is not above 22.5 keV/µm: 22.5 keV/µm in version 2.0, 22.0 keV/µm in the format before it | ours |
| $y_\gamma$ | the gamma cutoff | 10 keV/µm | the header of the text table |
| $y$ | the lineal energy in the middle of a channel | | |
| $r$ | each channel of the merged spectrum | | |

- The conversion stops if the number of spectra that the second program added up is not the number of data
  rows.
- The two time panels share one time axis. A band marks each run of data rows with
  $\lvert \Delta U \rvert > b_U$, from 30 s before its first time to 30 s after its last time.
- The spectra panel and the dose distribution panel share one axis of lineal energy. It starts at
  0.1 keV/µm.
- The title gives the name of the binary file and the date of its first data row.
- Check: the counts of the merged spectrum sum to the total counts of all data rows, within 0.2 %.
- Check: the counts of the merged spectrum below $y_\gamma$ sum to the gamma counts of all data rows.
- Check: in the binary file of the calibration, a chi-square test of the shapes of two hi-gains gives
  $p > 0.01$ for the last data row before the fault against the data row before it, and $p < 0.01$ for the
  first data row after the fault against the data row before it.
- Check: in the merged spectrum of each of the three binary files of the task, the first channel starts at
  0 keV/µm, each channel starts where the channel before it ends, and the last channel ends at the top of the
  lo-gain.

## Binary file to records

The input is a binary file of the Hawk. The output is the list of its records, in the format of version 2.0.

A record with a length has five parts:

| part | bytes of the record | value |
|:--|:--|:--|
| type | 0 | the kind of the record |
| run id | 1 | the number of the run |
| length | 3 and 4 | the number of bytes of the whole record, low byte first |
| checksum | 5 and 6 | the sum of all other bytes of the record, modulo 65536, low byte first |
| payload | from 7 on | texts, or the spectrum of one data row |

| type | record | content |
|:--|:--|:--|
| 0A | begin of data | the time and the date of the start. Byte 24 holds the version of the format: 2 |
| EA | text | one text |
| 5A | time | the elapsed time, the time and the date of one data row |
| 6A, 6B | part of a data row | one text with some of the values of the data row |
| 1A | spectrum | the hi-gain and the lo-gain of one data row |
| AA, 9A, 4A, 3A | one value | one number of 16 bits. This record is 3 bytes long: the type, then the number |
| FF | end of data | the reading ends here |

- A text is one byte with its length, then its characters.
- A spectrum holds 1280 channels: the 256 channels of the hi-gain, then the 1024 channels of the lo-gain.
  From byte 7 on, 160 words of 16 bits, low byte first, hold one code of 2 bits per channel, from the highest
  bits of a word to its lowest bits. The codes 0, 1, 2 and 3 say that the counts of the channel take 0, 1, 2
  and 4 bytes. The counts follow from byte 329 on, in the order of the channels, low byte first.
- A binary file of the format before version 2.0 has a begin of data of 24 bytes, without the version, and
  spectra of the type BA. The reading adds the version to the begin of data, gives each spectrum the type 1A,
  and writes the checksum of each changed record again.
- The reading stops, and names the byte, at a type outside the table, at a length below 7 bytes, and at a
  record that ends after the end of the file.
- The format comes from the machine code of the manufacturer's two programs and from runs of them: see the
  [study of the two programs](literature/dos_programs.md).

## Records to the text of the manufacturer's programs

The input is the list of records of a binary file. The outputs are the text table of the manufacturer's first
program and the spectra of its second program, byte for byte.

The text table:

| record | text |
|:--|:--|
| begin of data | one line with the time, the date and the run id, and one line that confirms version 2.0 |
| text, before the first time record | one line with the text |
| time | the first one writes the two header lines of the table. Each one ends the data row before it, and starts a data row with the time, the date and the elapsed time |
| part of a data row | its text, at the end of the open data row |
| end of data | one line |

- Five fixed lines stand before the records. One of them names the binary file.
- One fixed line follows the last record. It stands at the end of the last data row.
- A line with a text record holds 255 characters at most.

The spectra need a layout and a window: a first and a last minute.

1. Each time record gives the minute of its data row: year, month, day, hour and minute, with two digits each.
2. A data row is in the window if its minute lies from the first to the last minute of the window, both
   included. The minutes compare as text, in the order year, month, day, hour, minute.
3. The first spectrum after a time record in the window adds its counts to the sums of the hi-gain and of the
   lo-gain.
4. The reading ends at the first time record after the last minute of the window.

| part of the output | content |
|:--|:--|
| first lines | the name of the binary file and the window |
| records | two lines for each begin of data, and one line with the date and the minute of each data row in the window |
| number | the number of data rows whose spectra are in the sums |
| layout "table" | one line per lo-gain channel: its number, its range and its counts. The first 256 lines also hold one hi-gain channel each |
| layout "lines" | the counts of the hi-gain, then the counts of the lo-gain, eight channels per line |

- Check: for the three binary files of the task, the text table and the spectra of all data rows in the layout
  "table" equal the outputs of the manufacturer's programs, byte for byte. The manufacturer's programs read
  the binary file of the format before version 2.0 as the section on the records changes it.
- Check: for the binary file of the calibration, the spectra of all data rows in the layout "lines", and the
  spectra of a window of four minutes in both layouts, equal the outputs of the manufacturer's second
  program, byte for byte.

## Binary file to dose rates, high-LET dose and merged spectrum

The input is a binary file of the Hawk. The output has five parts:

- the text table;
- the spectra of all data rows, in the layout "table";
- the dose rate, the dose equivalent rate, four cumulative doses, two counting errors and the bursts over time;
- the merged spectrum of all data rows;
- one figure.

1. The section before writes the text table and the spectra from the records of the binary file.
2. The first section reads the data rows of the text table.
3. The section on the cumulative dose reads the spectra and merges them.
4. Each data row has its own merged spectrum, from the spectrum record of that data row.
5. The dose of a merged spectrum is the sum of the lineal energies of its events, times $k$.
6. A burst is a data row with more than $c$ times the counts of the nearest data row before it, or after it,
   that is not a burst.
7. The counting error of a dose is the root of the sum of the squared doses of its events.

The doses have one line per data row:

| column | unit | value |
|:--|:--|:--|
| time | clock of the detector | the date and the time of data row $j$ |
| dose rate | µGy/h | $\dot D_j$, as the detector wrote it |
| dose equivalent rate | µSv/h | $\dot H_j$, as the detector wrote it |
| cumulative dose | µGy | $\sum_{i \le j} D_i$, as the detector wrote it |
| cumulative dose of the spectra | µGy | $\sum_{i \le j} k \sum_r n_{ir}\,y_r$ |
| cumulative high-LET dose | µGy | $\sum_{i \le j} k \sum_{y_r > y_L} n_{ir}\,y_r$ |
| counting error of the cumulative high-LET dose | µGy | $k \sqrt{\sum_{i \le j} \sum_{y_r > y_L} n_{ir}\,y_r^2}$ |
| cumulative high-LET dose without the bursts | µGy | the same sum over the data rows $i \le j$ that are not a burst |
| counting error without the bursts | µGy | the same root over these data rows |
| burst | | 1 for a burst, 0 for each other data row |

$$
k = \frac{4\,\varepsilon}{\pi\,\rho\,d^2}
$$

| symbol | meaning | value | source |
|:--|:--|:--|:--|
| $n_{ir}$ | the counts of channel $r$ of the merged spectrum of data row $i$ | | |
| $y_r$ | the lineal energy in the middle of channel $r$ | | |
| $y_L$ | the lower border of the high-LET dose | 25.6 keV/µm | the task text |
| $k$ | the dose of one event of 1 keV/µm | 13.06 pGy | [Green et al. 1999](../papers/bibliography_index.md) |
| $\varepsilon$ | the energy per path length of 1 keV/µm | $1.602 \cdot 10^{-10}$ J/m | |
| $\rho$ | the density of tissue | 1000 kg/m³ | |
| $d$ | the diameter of the sphere of the Hawk | 0.125 m | [data sheet of the manufacturer](https://www.fwt.com/detector/fw-ad1ds.htm) |
| $c$ | the largest change of the counts from one data row to the next without a burst | 3 | ours |
| $k_d$ | the dose of one event of 1 keV/µm in the detector's own sums | 13.2048 pGy | ours |
| $q_d$ | the last hi-gain channel that the detector's own sums take | 240 in version 2.0, 200 in the format before it | ours |

The figure has three panels:

| panel | content |
|:--|:--|
| rates | the dose rate and the dose equivalent rate over time, on a logarithmic axis |
| cumulative dose | the three cumulative doses and the cumulative high-LET dose without the bursts over time. The key gives the last value of both high-LET doses with its counting error. It also gives the dose that the detector wrote over the dose of the spectra, once below $y_\gamma$ and once above it |
| spectra | the merged spectrum in counts per keV/µm, on two logarithmic axes. The hi-gain and the lo-gain lie behind it. A line marks the join, and a band marks the lineal energies above $y_L$ |

- The conversion stops if the number of spectrum records is not the number of data rows.
- The two time panels share one time axis. A band marks each run of bursts in both, from 30 s before its first
  time to 30 s after its last time.
- The title gives the name of the binary file and the date of its first data row.
- Check: for the binary file of the calibration, the merged spectrum and the cumulative dose equal those of
  the section on the cumulative dose.
- Check: in each data row of the binary file of the format before version 2.0, the counts of the hi-gain sum
  to the total counts that the detector wrote, and so do the counts of the lo-gain.
- Check: for a spectrum with three events in the lo-gain, the high-LET dose is $k$ times the lineal energies
  of the two events above $y_L$.
- Check: the binary file of the flight in the format of version 2.0 has 11 bursts, 6 of them in one run of
  data rows. The binary file of the format before version 2.0 has 2 bursts, and the binary file of the
  calibration has 0.
- Check: for a spectrum with one event in one channel and four events in another channel above $y_L$, the
  counting error is $k$ times the root of the sum of the squared lineal energies of the five events.
- Check: in each data row of the three binary files of the task, the dose minus the gamma dose that the
  detector wrote equals $k_d$ times the sum of the lineal energies of its events above $y_\gamma$, within the
  rounding of the written numbers. There the lineal energy of an event is the middle of its hi-gain channel
  up to channel $q_d$, and the middle of its lo-gain channel above it.
- Check: for the binary file of the flight in the format of version 2.0, the dose that the detector wrote is
  1.314 times the dose of the spectra below $y_\gamma$, and 1.0045 times above it.

## Two detectors to a figure

The input is the output of the section before for two binary files of one flight. The output is one figure,
on the clock of the second detector.

1. A row shift $s$ pairs data row $i + s$ of the first detector with data row $i$ of the second detector.
2. The row shift of the figure is the $s$ from −10 to 10 with the largest correlation $r$ between the values
   of $\log \dot D$ of the paired data rows.
3. The clock shift is the median, over the paired data rows, of the time of the second detector minus the
   time of the first detector.
4. Each time of the first detector moves by the clock shift.

| panel | content |
|:--|:--|
| dose rate | $\dot D$ of both detectors over time, on a logarithmic axis |
| dose equivalent rate | $\dot H$ of both detectors over time, on a logarithmic axis |
| quality factor | $\dot H / \dot D$ of each data row of both detectors, as points on a logarithmic axis |
| spectra | the merged spectra of both detectors in counts per keV/µm, on two logarithmic axes |
| cumulative high-LET dose | the cumulative high-LET dose of both detectors over time, with all data rows and without the bursts. The key gives each last value with its counting error. A text gives the high-LET dose of both detectors over the paired data rows that are a burst in neither detector, each with its counting error, and the gap of the second from the first in percent of the first and in units of its counting error, the root of the sum of the two squared counting errors |

- Each detector has one colour in all panels.
- The three panels of the rates and of the quality factor share one time axis.
- The title gives the clock shift and $r$.
