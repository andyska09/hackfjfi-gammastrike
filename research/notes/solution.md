# Solution

Our tools read, check, correct and plot the data of the Hawk TEPC, a detector that measures
cosmic radiation on board aircraft. Each result is checked against the values that the
detector wrote, against the manufacturer's programs, or against a physical limit.

## Text table to time series

The input is a text table of the manufacturer's program. The output has one line per data
row, with six columns:

| column | unit | value |
|:--|:--|:--|
| time | UTC | the date and the time of the data row |
| latitude | deg | the latitude of the GPS fix: + north, − south |
| longitude | deg | the longitude of the GPS fix: + east, − west |
| altitude | m | the altitude of the GPS fix |
| dose rate $\dot D$ | µGy/h | $\dot D = D / t$ |
| dose equivalent rate $\dot H$ | µSv/h | $\dot H = H / t$ |

| symbol | meaning | value |
|:--|:--|:--|
| $D$ | the dose of the data row, in the unit of that row: nGy or µGy | |
| $H$ | the dose equivalent of the data row, in the unit of that row: nSv or µSv | |
| $t$ | the time that one data row covers | 1 min |

- A data row without a GPS fix gets missing values for latitude, longitude and altitude.
- Each output number keeps every digit of the text table.
- Check: in every data row, $\dot H / \dot D$ equals the quality factor $Q$ that the detector
  wrote, within the rounding of the printed numbers.

## Corrections of the GPS fixes

The input is a time series of the section above. The output is the same time series with a
seventh column, which names the correction of each data row: none, zero fix removed, or
longitude flipped.

| correction | sign in the data | change |
|:--|:--|:--|
| zero fix removed | a GPS fix at latitude 0°, longitude 0° and altitude 0 m | the data row loses its GPS fix |
| longitude flipped | no GPS fix has an east longitude, and the fold is neither the first nor the last GPS fix | each GPS fix up to and including the fold gets the opposite sign of its longitude |

- The fold is the GPS fix with the largest longitude.
- The zero fixes go first. The search for the fold comes after them.
- Each output number keeps every digit of the input.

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
| $R$ | the radius of the Earth | 6371 km | |
| $s$ | the stretch of the altitude | 10 | ours |
| $h$ | the altitude of the GPS fix | | |
| $\bar Q_e$ | the mean quality factor above which a data row belongs to the dose event | 2 | ours |

- Each figure shows every data row as the time series gives it. A data row without a GPS fix
  leaves a gap in the route and in the altitude.
- Every axis and every colour scale of a dose rate or a dose equivalent rate is logarithmic.
- A data row belongs to the dose event when $\dot H / \dot D > \bar Q_e$.
- The land and the coastlines come from Natural Earth, at the scale 1:110 million.
- Check: the dose rate follows the altitude. Over all data rows with a GPS fix outside the
  dose event, the rank correlation $\rho$ of the dose rate and the altitude is at least 0.9.
